"""Independently verify a bounded SP3A companion-coordinate source search.

Run with --export to build/run the strict Swift source exporter first. Otherwise
verify its completed output. Never opens the ISO with write access.
"""
import argparse
import hashlib
import json
import struct
import subprocess
from pathlib import Path


def h(data):
    return hashlib.sha256(data).hexdigest()


def independent_nodes(data, section_offset):
    """Walk backlinks; derive coordinates without the production decoder."""
    p = data[20:]
    u16 = lambda off: struct.unpack_from('>H', p, off)[0]
    s32 = lambda off: struct.unpack_from('>i', p, off)[0]
    assert u16(0) == 3
    ox, oy = s32(20), s32(24)
    outer = tuple(s32(off) for off in (4, 8, 12, 16))
    group = 56
    nodes = []
    seen = set()
    while group < len(p):
        assert group not in seen
        seen.add(group)
        marker, next_group = u16(group), u16(group + 2)
        assert marker & 0xc000 == 0xc000
        box = tuple(s32(group + off) for off in (4, 8, 12, 16))
        assert outer[0] <= box[0] <= box[2] <= outer[2]
        assert outer[1] <= box[1] <= box[3] <= outer[3]
        start = group + 20
        end = len(p) if next_group == 0 else next_group - 20
        trailer = end - 2
        if next_group == 0 and u16(trailer) == 0:
            trailer -= 2
        backwards = []
        for _ in range(marker & 0x3fff):
            backlink = u16(trailer)
            pos = 2 * backlink - 20
            assert start <= pos and pos + 4 <= trailer
            words = [u16(off) for off in range(pos, trailer, 2)]
            first = words[0]
            if first & 0x8000:
                assert len(words) >= 3
                x = ox + words[1] + ((first & 15) - 8) * 65536
                y = oy + words[2] + (((first >> 4) & 15) - 8) * 65536
                cw = 3
            else:
                x, y = ox + first - 16384, oy + words[1] - 32768
                cw = 2
            assert box[0] <= x <= box[2] and box[1] <= y <= box[3]
            backwards.append(dict(x=x, y=y, recordOffset=section_offset + pos + 20,
                                  words=words, backlink=backlink, coordinateWords=cw))
            trailer = pos - 2
        assert trailer + 2 == start
        nodes.extend(reversed(backwards))
        group = end
    assert len(nodes) == u16(30)
    return nodes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--export', action='store_true')
    args = ap.parse_args()
    if args.export:
        sources = ['Core.swift', 'Geometry.swift', 'Attributes.swift', 'Names.swift', 'Costs.swift']
        subprocess.run(['swiftc', '-swift-version', '5', '-O', '-module-cache-path', 'work/swift-cache'] +
                       ['explorer/Sources/' + s for s in sources] +
                       ['work/CompanionPrecisionAudit.swift', '-o', 'work/ntg-companion-precision'], check=True)
        subprocess.run(['work/ntg-companion-precision'], check=True)
    raw_bytes = Path('outputs/companion-precision-source-v27.json').read_bytes()
    raw = json.loads(raw_bytes)
    assert raw['verified_manifest_files'] == 9
    assert h(Path('outputs/metric-counterexamples-v26.json').read_bytes()) == raw['input_sha256']
    targets = [p for c in raw['cases'] for p in c['points']]
    radius = raw['radius_native_units']
    wanted = {(b['member'], b['section_offset']): b for b in raw['selected_blocks']}
    selected = set()
    checked = 0
    nearby = []
    total_candidate_nodes = 0
    with open(raw['iso'], 'rb') as f:
        # Recheck every declared vector header against the independent inventory.
        # Non-XAC .b sections come from strict archive/section parsing in Swift.
        inv = json.loads(Path('outputs/vector-header-inventory-v13.json').read_bytes())
        inv_by_name = {m['member']:m for m in inv['members']}
        for member in raw['members']:
            sections = [s for s in member['sections'] if s['name'] == 'VEKTORBLOCK']
            if member['member'].endswith('.xac'):
                other = inv_by_name[member['member']]
                assert member['offset'] == other['member_offset']
                assert [(s['offset'],s['size']) for s in sections] == [(b['offset'],b['size']) for b in other['blocks']]
            for section in sections:
                checked += 1
                absolute = member['offset'] + section['offset']
                f.seek(absolute)
                header = f.read(56)
                assert header[:11] == b'VEKTORBLOCK'
                assert struct.unpack_from('>H',header,20)[0] == 3
                box = struct.unpack_from('>iiii',header,24)
                include = any(x+radius>=box[0] and x-radius<=box[2] and y+radius>=box[1] and y-radius<=box[3] for x,y in targets)
                key = member['member'],section['offset']
                assert include == (key in wanted)
                if not include:
                    continue
                selected.add(key)
                report = wanted[key]
                f.seek(absolute)
                data = f.read(section['size'])
                assert h(data) == report['block_sha256']
                nodes = independent_nodes(data,section['offset'])
                assert len(nodes) == report['decoded_nodes']
                total_candidate_nodes += len(nodes)
                selected_nodes = []
                for node in nodes:
                    near = [i for i,(x,y) in enumerate(targets) if abs(x-node['x'])<=radius and abs(y-node['y'])<=radius]
                    if near:
                        selected_nodes.append((node,near))
                assert len(selected_nodes) == len(report['near_nodes'])
                by_record = {n['record']['recordOffset']:n for n in report['near_nodes']}
                for node,near in selected_nodes:
                    exp = by_record[node['recordOffset']]
                    assert [node['x'],node['y']] == [exp['point']['x'],exp['point']['y']]
                    assert node['words'] == exp['record']['words']
                    assert node['backlink'] == exp['record']['nodeIndex']
                    assert node['coordinateWords'] == exp['record']['coordinateWords']
                    assert near == exp['near_target_indices']
                    exact = [i for i in near if targets[i] == [node['x'],node['y']]]
                    nearby.append(dict(member=member['member'],section_offset=section['offset'],global_id=report['global_id'],
                                       iso_byte_offset=member['offset']+node['recordOffset'],record_offset=node['recordOffset'],
                                       xy=[node['x'],node['y']],coordinate_words=node['coordinateWords'],
                                       raw_words=node['words'],metadata_words=exp['metadata_words'],tail_words=exp['tail_words'],
                                       exact_target_indices=exact,near_target_indices=near))
    assert selected == set(wanted) and checked == raw['vector_sections_scanned']
    node_results=[]
    original_node_ids = {(case['member'], offset) for case in raw['cases'] for offset in case['node_records']}
    for i,xy in enumerate(targets):
        exact=[n for n in nearby if i in n['exact_target_indices']]
        near=[n for n in nearby if i in n['near_target_indices'] and i not in n['exact_target_indices']]
        case = raw['cases'][i//6]
        original=case['member'],case['node_records'][i%6]
        copies=[n for n in exact if (n['member'],n['record_offset']) != original]
        assert any((n['member'],n['record_offset'])==original for n in exact)
        node_results.append(dict(target_index=i,case_source=case['source'],node_in_case=i%6,xy=xy,
                                 exact_nodes=exact,other_exact_nodes=copies,near_nonidentical_nodes=near))
    out=dict(iso=raw['iso'],verified_manifest_files=9,
             input_sha256={'companion-precision-source-v27.json':h(raw_bytes),
                           'vector-header-inventory-v13.json':h(Path('outputs/vector-header-inventory-v13.json').read_bytes())},
             scope=dict(vector_members=raw['vector_members_scanned'],vector_sections=checked,selected_blocks=len(selected),
                        candidate_nodes_independently_decoded=total_candidate_nodes,target_nodes=len(targets),radius_native_units=radius),
             counts=dict(nearby_physical_nodes=len(nearby),targets_with_other_exact_nodes=sum(bool(r['other_exact_nodes']) for r in node_results),
                         targets_with_near_nonidentical_nodes=sum(bool(r['near_nonidentical_nodes']) for r in node_results),
                         nearby_nodes_outside_original_twelve=sum((n['member'],n['record_offset']) not in original_node_ids for n in nearby)),
             selected_blocks=[{k:b[k] for k in ('member','section_offset','global_id','bounds','decoded_nodes','block_sha256')} for b in raw['selected_blocks']],
             nodes=node_results,limitations=raw['limitations'])
    Path('outputs/companion-precision-v27.json').write_text(json.dumps(out,indent=2)+'\n')
    print('PASS: independently rechecked {} vector headers and {} candidate nodes'.format(checked,total_candidate_nodes))
    print(json.dumps(out['counts'],sort_keys=True))


if __name__ == '__main__':
    main()
