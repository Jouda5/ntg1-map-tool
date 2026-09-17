"""Exploratory comparisons; does not assign engine semantics to block lists."""
import bisect
import collections
import json
import struct


def main():
    document = json.load(open('outputs/reference-context-fixtures-v11.json'))
    paths = json.load(open('outputs/reference-full-paths-v12.json'))['paths']
    grouped = collections.defaultdict(list)
    for path in paths:
        grouped[path['member']].append(path)
    iso = open(document['iso'], 'rb')
    totals = collections.Counter()
    for f in document['fixtures']:
        blocks = f['block_offsets']
        points = f['lower']['points']
        edges = {e['recordOffset']: e for e in f['lower']['edges']}
        incident = collections.defaultdict(list)
        for e in edges.values():
            incident[e['from']].append(e)
            incident[e['to']].append(e)
        bounds = []
        for offset in blocks:
            iso.seek(f['member_offset'] + offset + 24)
            bounds.append(struct.unpack('>4i', iso.read(16)))
        iso.seek(f['member_offset'])
        header = iso.read(192)
        starts = [b-blocks[0] for b in blocks]
        span = struct.unpack_from('>I', header, 120)[0]
        print(f['member'], 'header', [(i, struct.unpack_from('>I', header, i)[0],
              (starts+[span]).index(struct.unpack_from('>I', header, i)[0]) if struct.unpack_from('>I', header, i)[0] in starts+[span] else None)
              for i in range(112, 192, 4)])
        counts = collections.Counter()
        examples = []
        for p in grouped[f['member']]:
            if p['status'] != 'unique':
                continue
            explicit = {r['command']['absoluteWord'] >> 16 for r in p['runs']}
            b01, b10 = set(p['compact01_block_ordinals']), set(p['compact10_block_ordinals'])
            used = {bisect.bisect_right(blocks, d)-1 for d in p['descriptor_bytes']}
            nodes = [points[i] for d in p['descriptor_bytes'] for i in (edges[d]['from'], edges[d]['to'])]
            nodeblocks = {bisect.bisect_right(blocks, n['recordOffset'])-1 for n in nodes}
            pathnodes = {i for d in p['descriptor_bytes'] for i in (edges[d]['from'], edges[d]['to'])}
            neighbor_edges = {e['recordOffset']: e for i in pathnodes for e in incident[i]}
            neighbor_blocks = {bisect.bisect_right(blocks, points[i]['recordOffset'])-1 for e in neighbor_edges.values() for i in (e['from'], e['to'])}
            cutoff = starts.index(struct.unpack_from('>I', header, 124)[0]) if struct.unpack_from('>I', header, 124)[0] in starts else len(blocks)
            box = (min(n['x'] for n in nodes), min(n['y'] for n in nodes), max(n['x'] for n in nodes), max(n['y'] for n in nodes))
            intersects = {i for i, b in enumerate(bounds) if b[0]<=box[2] and b[2]>=box[0] and b[1]<=box[3] and b[3]>=box[1]}
            counts['paths'] += 1
            for label, value in [('used_minus_explicit', used-explicit), ('nodeblocks_minus_explicit', nodeblocks-explicit), ('intersections_minus_explicit', intersects-explicit)]:
                counts[label+'_equals_01'] += value == b01
                counts[label+'_equals_10'] += value == b10
                counts[label+'_equals_union'] += value == b01|b10
            counts['01_intersects'] += len(b01 & intersects)
            counts['01_total'] += len(b01)
            counts['10_intersects'] += len(b10 & intersects)
            counts['10_total'] += len(b10)
            counts['used_subset_explicit01'] += used <= explicit|b01
            counts['used_subset_explicit'] += used <= explicit
            counts['nodes_subset_explicit01'] += nodeblocks <= explicit|b01
            counts['neighbors01_exact'] += {b for b in neighbor_blocks-explicit if b<cutoff} == b01
            counts['neighbors_union_exact'] += neighbor_blocks-explicit == b01|b10
            if {b for b in neighbor_blocks-explicit if b<cutoff} != b01:
                print('NEIGHBOR_MISMATCH', p['higher_descriptor_byte'], 'expected', sorted(b01), 'observed', sorted({b for b in neighbor_blocks-explicit if b<cutoff}), 'runs',[(r['command']['opcode'], r['nodes'][0],r['nodes'][-1]) for r in p['runs']])
            first, last = p['runs'][0]['nodes'][0], p['runs'][-1]['nodes'][-1]
            for label, selected in [('no_first',pathnodes-{first}),('no_last',pathnodes-{last}),('interior',pathnodes-{first,last})]:
                nb={bisect.bisect_right(blocks, points[i]['recordOffset'])-1 for n in selected for e in incident[n] for i in (e['from'],e['to'])}
                counts[label+'_01_exact'] += {b for b in nb-explicit if b<cutoff} == b01
            if len(examples)<2:
                examples.append({'descriptor':p['higher_descriptor_byte'],'explicit':sorted(explicit),'used':sorted(used),'nodeblocks':sorted(nodeblocks),'01':sorted(b01),'10':sorted(b10),'intersects':sorted(intersects)})
        print(dict(counts), examples, flush=True)
        totals.update(counts)
    print('TOTAL', dict(totals))


if __name__ == '__main__':
    main()
