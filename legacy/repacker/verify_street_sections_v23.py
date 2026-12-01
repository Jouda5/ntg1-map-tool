"""Independent raw street readback; imports neither encoder nor name decoder."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from ntg1.core import Disc
from street_trailing_vector_audit_v23 import vector_context


def check(ok, message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def safe_file(root, name):
    check(type(name) is str and name not in ('', '.', '..') and Path(name).name == name, 'Batch basename')
    target = root / name
    check(target.resolve().parent == root.resolve(), 'Batch path escape')
    return target


def read_raw(b, vectors):
    def n(at, width=4):
        check(0 <= at and at + width <= len(b), 'Raw field bounds')
        return int.from_bytes(b[at:at + width], 'big')
    check(len(b) >= 100 and b[:16] == b'ZE-NAMEN        ' and n(16) + 20 == len(b) and n(20, 2) == 2, 'Raw street framing')
    count, anchor_count = n(36), n(24)
    regions = [dict(label=label, offset=n(at), size=n(at + 4)) for label, at in zip(('anchors', 'words', 'dictionary', 'stream', 'associations'), (28, 40, 52, 64, 80))]
    check(all(r['offset'] >= 100 and r['offset'] <= len(b) and r['size'] <= len(b) - r['offset'] for r in regions), 'Raw region bounds')
    ordered = sorted(regions, key=lambda r:r['offset'])
    check(all(a['offset'] + a['size'] <= z['offset'] for a, z in zip(ordered, ordered[1:])), 'Raw region overlap')
    check(regions[0]['size'] == anchor_count * 12 and regions[1]['size'] == count * 2 and n(48) == 250 and regions[2]['size'] == 2500, 'Raw counts')
    def region(i):
        r = regions[i];return b[r['offset']:r['offset'] + r['size']]
    dictionary, stream = region(2), region(3)
    tokens = []
    for at in range(0, 2500, 10):
        token = bytearray()
        for c in dictionary[at:at + 10]:
            if c == 0:break
            token.append(c)
            if c == 2:break
        tokens.append(bytes(token))
    p, previous, records, models, native_names = 0, b'', [], [], []
    for i in range(count):
        word = n(regions[1]['offset'] + 2 * i, 2);reuse = word & 31;start = p
        check(reuse <= len(previous), 'Raw prefix bounds')
        text = bytearray(previous[:reuse])
        while not text or text[-1] != 2:
            check(p < len(stream), 'Raw text bounds')
            c = stream[p];p += 1
            if c >= 6:text.extend(tokens[c - 6])
            elif c == 2:text.append(c)
            elif c == 1:
                check(p < len(stream), 'Raw literal bounds');text.append(stream[p]);p += 1
            elif c == 3:
                check(p < len(stream), 'Raw run length');length = stream[p];p += 1
                check(length <= len(stream) - p, 'Raw run bounds');text.extend(stream[p:p + length]);p += length
            else:raise ValueError('Raw unsupported text control')
        check(2 not in text[:-1], 'Raw embedded terminator')
        tag = None
        if word & 64:
            check(p + 2 <= len(stream), 'Raw tag bounds');tag = int.from_bytes(stream[p:p + 2], 'big');p += 2
        trailer, width, trailer_at = None, 0, p
        if word & 128:
            trailer = 0
            while True:
                check(p < len(stream) and width < 256, 'Raw trailer bounds/width')
                c = stream[p];p += 1;trailer |= (c & 127) << (7 * width);width += 1
                if c < 128:break
        r = dict(text_bytes=bytes(text[:-1]).hex(), area=word >> 8, b5=bool(word & 32), tag=tag,
                 trailer=None if trailer is None else str(trailer), trailer_width=width)
        records.append(r)
        models.append(dict(index=i, stream_offset=start, prefix_length=reuse, trailer_bytes_hex=stream[trailer_at:p].hex(), **r))
        name = dict(nameID=i, text=bytes(text[:-1]).decode('latin1'), byteStart=start, reuse=reuse, area=word >> 8, reliable=True)
        if tag is not None:name['tag'] = tag
        if trailer is not None:
            name['trailer' if trailer < 1 << 63 else 'trailerBytes'] = trailer if trailer < 1 << 63 else list(stream[trailer_at:p])
        native_names.append(name)
        previous = bytes(text)
    check(p == len(stream), 'Raw full text/metadata consumption')
    reset_starts = {r['stream_offset']:r['index'] for r in models if r['prefix_length'] == 0}
    anchors = []
    for i in range(anchor_count):
        at = regions[0]['offset'] + 12 * i;pointer = n(at + 8)
        check(pointer in reset_starts, 'Raw anchor misses prefix reset')
        anchors.append(dict(record_index=reset_starts[pointer], key_hex=b[at:at + 8].hex()))
    p = regions[4]['offset'];end = p + regions[4]['size'];groups, links, markers = [], [], 0
    tail_count, tail_at, tail_size = n(88), n(92), n(96)
    check(tail_count <= 256 and tail_at == end and tail_size == (2 * tail_count + 3) & ~3 and tail_at + tail_size == len(b), 'Raw trailing count/locator/extent')
    check(not any(b[tail_at + 2 * tail_count:]), 'Raw trailing zero padding')
    tail = [n(at,2) for at in range(tail_at,tail_at + 2 * tail_count,2)]
    while True:
        check(p + 8 <= end, 'Raw association terminator')
        if b[p:p + 8] == b'\xff' * 8:
            check(p + 8 == end, 'Raw trailing association bytes');break
        block, unknown, length = n(p, 2), n(p + 2, 2), n(p + 4)
        check(block < len(vectors) and length % 2 == 0 and p + 8 + length <= end, 'Raw association bounds/block')
        entries, active = [], None
        targets = set(vectors[block]['forward_offsets'])
        for at in range(p + 8, p + 8 + length, 2):
            w = n(at, 2)
            if w & 32768:
                active = w & 32767;check(active < count, 'Raw association name ID');markers += 1
                entries.append(dict(name_id=active))
            else:
                check(active is not None and w in targets and w >= 20 and w % 2 == 0 and w < vectors[block]['section_size'], 'Raw exact forward association target')
                entries.append(dict(forward_offset=w))
                links.append(dict(nameID=active, blockOrdinal=block, linkOffset=vectors[block]['section_offset'] + w, sourceOffset=at))
        q = p + 8 + length;p = q + (-q % 4)
        check(p <= end, 'Raw association padding')
        groups.append(dict(block=block, unknown_word=unknown, entries=entries))
    check(n(72) == markers and n(76) == len(links), 'Raw association declared counts')
    inputs = dict(records=records, anchors=anchors, dictionary_bytes=dictionary.hex(), reserved_word=n(22, 2), trailing_rows=tail, stream_record_word=n(60), groups=groups, vectors=vectors)
    return dict(input=inputs, decoded_records=models, names=native_names, regions=regions, associations=dict(links=links, groups=markers, declaredGroups=markers, declaredLinks=len(links), roundTripVerified=True))


def validate_contract(inputs):
    check(type(inputs) is dict and set(inputs) == {'records','anchors','dictionary_bytes','reserved_word','groups','vectors','stream_record_word','trailing_rows'}, 'Raw input schema')
    def number(v, high):return type(v) is int and 0 <= v <= high
    def hexbytes(v, size=None):
        check(type(v) is str, 'Raw hex type')
        b = bytes.fromhex(v)
        check(b.hex() == v and (size is None or len(b) == size), 'Raw canonical hex/width')
        return b
    check(all(type(inputs[k]) is list for k in ('records','anchors','groups','vectors','trailing_rows')), 'Raw input arrays')
    check(number(inputs['reserved_word'],65535) and number(inputs['stream_record_word'],0xffffffff), 'Raw header contract')
    hexbytes(inputs['dictionary_bytes'],2500)
    check(len(inputs['trailing_rows']) <= 256 and all(number(w,65535) for w in inputs['trailing_rows']), 'Raw trailing row contract')
    for r in inputs['records']:
        check(type(r) is dict and set(r) == {'text_bytes','area','b5','tag','trailer','trailer_width'}, 'Raw record schema')
        check(2 not in hexbytes(r['text_bytes']) and number(r['area'],255) and type(r['b5']) is bool and (r['tag'] is None or number(r['tag'],65535)) and number(r['trailer_width'],256), 'Raw record types/ranges')
        if r['trailer'] is None:check(r['trailer_width'] == 0, 'Raw absent trailer width')
        else:
            t = r['trailer']
            check(type(t) is str and t.isascii() and t.isdecimal() and str(int(t)) == t and r['trailer_width'] > 0 and int(t) < 1 << (7*r['trailer_width']), 'Raw trailer contract')
    last = -1
    for a in inputs['anchors']:
        check(type(a) is dict and set(a) == {'record_index','key_hex'} and number(a['record_index'],0xffffffff) and last < a['record_index'] < len(inputs['records']), 'Raw anchor contract')
        hexbytes(a['key_hex'],8);last = a['record_index']
    check(len(inputs['vectors']) <= 65536, 'Raw vector count')
    for v in inputs['vectors']:
        check(type(v) is dict and set(v) == {'section_offset','section_size','forward_offsets'} and number(v['section_offset'],0xffffffff) and number(v['section_size'],0xffffffff) and v['section_size'] >= 20 and type(v['forward_offsets']) is list, 'Raw vector contract')
        last = -1
        for target in v['forward_offsets']:
            check(number(target,32766) and last < target and target >= 20 and target < v['section_size'] and target % 2 == 0, 'Raw forward contract');last = target
    for g in inputs['groups']:
        check(type(g) is dict and set(g) == {'block','unknown_word','entries'} and number(g['block'],65535) and g['block'] < len(inputs['vectors']) and number(g['unknown_word'],65535) and type(g['entries']) is list, 'Raw group contract')
        active = False
        for e in g['entries']:
            check(type(e) is dict and len(e) == 1, 'Raw entry contract')
            if 'name_id' in e:
                check(number(e['name_id'],32767) and e['name_id'] < len(inputs['records']), 'Raw marker contract');active = True
            else:
                check(set(e) == {'forward_offset'} and number(e['forward_offset'],32766) and active and e['forward_offset'] in inputs['vectors'][g['block']]['forward_offsets'], 'Raw target contract')


def audit_generated(b, inputs, native=None):
    validate_contract(inputs)
    raw = read_raw(b, inputs['vectors'])
    check(raw['input'] == inputs, 'Raw generated logical input differs')
    records = raw['decoded_records'];anchor_indices = [a['record_index'] for a in inputs['anchors']]
    words, stream, previous = bytearray(), bytearray(), b''
    for i, r in enumerate(records):
        text = bytes.fromhex(r['text_bytes']) + b'\x02'
        common = next((j for j, pair in enumerate(zip(previous, text)) if pair[0] != pair[1]), min(len(previous), len(text)))
        reuse = 0 if i == 0 or i in anchor_indices else min(31, common)
        check(reuse == r['prefix_length'] and len(stream) == r['stream_offset'], 'Raw generated prefix/position policy')
        word = (r['area'] << 8) | reuse | (32 if r['b5'] else 0) | (64 if r['tag'] is not None else 0) | (128 if r['trailer'] is not None else 0)
        words.extend(word.to_bytes(2, 'big'))
        suffix = text[reuse:]
        if suffix:
            body = suffix[:-1]
            while body:
                chunk, body = body[:255], body[255:];stream.extend(bytes([3, len(chunk)]) + chunk)
            stream.append(2)
        if r['tag'] is not None:stream.extend(r['tag'].to_bytes(2, 'big'))
        if r['trailer'] is not None:
            t = int(r['trailer'])
            for j in range(r['trailer_width']):stream.append(((t >> (7 * j)) & 127) | (128 if j + 1 < r['trailer_width'] else 0))
        previous = text
    r = raw['regions'];nanchors = len(anchor_indices)
    positions = [100, 100 + 12 * nanchors]
    positions.append(positions[-1] + len(words) + (-(positions[-1] + len(words)) % 4))
    positions.append(positions[-1] + 2500)
    positions.append(positions[-1] + len(stream) + (-len(stream) % 4))
    check([z['offset'] for z in r] == positions, 'Raw generated minimal layout')
    check(b[positions[1]:positions[1] + len(words)] == words and b[positions[3]:positions[3] + len(stream)] == stream, 'Raw generated compression/metadata recipe')
    check(not any(b[positions[1] + len(words):positions[2]]) and not any(b[positions[3] + len(stream):positions[4]]), 'Raw generated zero alignment')
    assoc = bytearray()
    for g in inputs['groups']:
        entries = b''.join(((e['name_id'] | 32768) if 'name_id' in e else e['forward_offset']).to_bytes(2, 'big') for e in g['entries'])
        assoc.extend(g['block'].to_bytes(2, 'big') + g['unknown_word'].to_bytes(2, 'big') + len(entries).to_bytes(4, 'big') + entries)
        assoc.extend(b'\0' * (-len(assoc) % 4))
    assoc.extend(b'\xff' * 8)
    tail_at = positions[4] + len(assoc)
    tail = b''.join(w.to_bytes(2,'big') for w in inputs['trailing_rows'])
    check(b[tail_at:tail_at + len(tail)] == tail and not any(b[tail_at + len(tail):]), 'Raw trailing storage recipe')
    check(b[positions[4]:tail_at] == assoc, 'Raw generated association framing/padding')
    result = dict(section_sha256=sha(b), size=len(b), records=len(records), anchors=nanchors, anchor_indices=anchor_indices,
                  anchor_pointers=[records[i]['stream_offset'] for i in anchor_indices], regions=r, decoded_records=records,
                  names=raw['names'], associations=raw['associations'], dictionary_sha256=sha(bytes.fromhex(inputs['dictionary_bytes'])),
                  trailing_sha256=sha(b[tail_at:]), trailing_count=len(inputs['trailing_rows']), trailing_locator=tail_at, trailing_extent=len(b)-tail_at, recipe_words_sha256=sha(words), recipe_stream_sha256=sha(stream), recipe_matched=True)
    # Byte ledger separates directly supplied opaque bytes from generated storage.
    spans = []
    def add(at, size, label, status='generated'):
        if size:spans.append(dict(offset=at, size=size, label=label, status=status, sha256=sha(b[at:at + size])))
    add(0, 22, 'framing/version');add(22, 2, 'reserved word', 'supplied');add(24, 36, 'counts/extents');add(60, 4, 'unresolved stream-record word', 'supplied');add(64, 24, 'counts/extents');add(88, 12, 'trailing count/locator/extent')
    for i in range(nanchors):
        add(100 + 12 * i, 8, 'anchor key', 'supplied');add(108 + 12 * i, 4, 'anchor pointer')
    add(positions[1], len(words), 'name words');add(positions[1] + len(words), positions[2] - positions[1] - len(words), 'word padding')
    add(positions[2], 2500, 'dictionary', 'supplied');add(positions[3], len(stream), 'compressed text/metadata')
    add(positions[3] + len(stream), positions[4] - positions[3] - len(stream), 'stream padding')
    at = positions[4]
    for g in inputs['groups']:
        length = 2 * len(g['entries']);add(at, 2, 'association block');add(at + 2, 2, 'group unknown word', 'supplied')
        add(at + 4, 4, 'group length');add(at + 8, length, 'association entries');add(at + 8 + length, -length % 4, 'group padding')
        at += 8 + length + (-length % 4)
    add(at, 8, 'association sentinel');add(at + 8,len(tail),'trailing row storage');add(at + 8 + len(tail),len(b)-at-8-len(tail),'trailing padding')
    cursor = 0
    for span in spans:
        check(span['offset'] == cursor, 'Raw ledger gap/overlap');cursor += span['size']
    check(cursor == len(b), 'Raw ledger full coverage')
    result.update(spans=spans, supplied_bytes=sum(s['size'] for s in spans if s['status'] == 'supplied'))
    result['generated_bytes'] = len(b) - result['supplied_bytes']
    if native is not None:
        for k in ('section_sha256', 'size', 'records', 'anchors', 'anchor_indices', 'anchor_pointers', 'regions', 'names', 'associations', 'dictionary_sha256', 'recipe_words_sha256', 'recipe_stream_sha256', 'recipe_matched', 'trailing_sha256', 'trailing_count', 'trailing_locator', 'trailing_extent'):
            check(native[k] == result[k], 'Native/raw mismatch: ' + k)
        for ours, theirs in zip(records, native['decoded_records']):
            for k in ('index', 'text_bytes', 'area', 'b5', 'tag', 'trailer_width', 'trailer_bytes_hex', 'stream_offset', 'prefix_length'):
                check(ours[k] == theirs[k], 'Native/raw record mismatch: ' + k)
        check(len(native['decoded_records']) == len(records), 'Native record coverage')
    return result


def audit_edit(cases):
    base, edited = (next(c for c in cases if c['id'] == name) for name in ('edit-baseline', 'edit-expanded'))
    check(base['input']['records'][:1] + base['input']['records'][2:] == edited['input']['records'][:1] + edited['input']['records'][2:], 'Edit changed another record')
    for k in ('anchors', 'dictionary_bytes', 'vectors', 'groups', 'reserved_word', 'stream_record_word', 'trailing_rows'):
        check(base['input'][k] == edited['input'][k], 'Edit changed supplied dependency')
    before, after = base['audit'], edited['audit']
    delta = after['regions'][3]['size'] - before['regions'][3]['size']
    check(delta > 0 and after['anchor_pointers'][0] == before['anchor_pointers'][0] and all(y - x == delta for x, y in zip(before['anchor_pointers'][1:], after['anchor_pointers'][1:])), 'Edit downstream anchor relocation')
    assoc_delta = after['regions'][4]['offset'] - before['regions'][4]['offset']
    for a, b in zip(before['associations']['links'], after['associations']['links']):
        check({k:v for k,v in a.items() if k != 'sourceOffset'} == {k:v for k,v in b.items() if k != 'sourceOffset'} and b['sourceOffset'] - a['sourceOffset'] == assoc_delta, 'Edit association relocation')
    tail_delta = after['trailing_locator'] - before['trailing_locator']
    check(tail_delta == assoc_delta and tail_delta == after['size']-before['size'] and before['trailing_sha256'] == after['trailing_sha256'], 'Edit trailing relocation/storage')
    return dict(index=1, trailing_locator_delta=tail_delta, stream_delta=delta, section_delta=after['size'] - before['size'], association_source_delta=assoc_delta, other_inputs_unchanged=True)


def verify(batch_path, native_path, output, iso=None, contract_path=Path('work/street-section-contract-v23.json'), freeze_path=Path('work/street-section-freeze-v23.json')):
    check(not output.exists(), 'Verification output exists')
    batch = json.loads(batch_path.read_bytes());native = json.loads(native_path.read_bytes());contract = json.loads(contract_path.read_bytes())
    check(batch['stage'] in ('synthetic','source'), 'Batch stage')
    check(batch['contract_sha256'] == sha(contract_path.read_bytes()) and native['batch_sha256'] == sha(batch_path.read_bytes()), 'Batch/native contract binding')
    for p,h in batch['implementation_files'].items():check(sha(Path(p).read_bytes()) == h, 'Implementation changed: ' + p)
    prior_path = Path(contract['prior_evidence']['path']);check(sha(prior_path.read_bytes()) == contract['prior_evidence']['sha256'], 'Prior evidence changed')
    prior = json.loads(prior_path.read_bytes())
    disc = None
    if batch['stage'] == 'source':
        freeze = json.loads(freeze_path.read_bytes());check(freeze['contract_sha256'] == sha(contract_path.read_bytes()), 'Frozen contract')
        check(batch['verified_manifest_files'] == 9 and batch['vendor_md5'] == contract['vendor_md5'], 'Source report manifest')
        check({(c['id'],c['source_section_offset']) for c in batch['cases']} == {(r['member'],off) for r in contract['source_cohort'] for off in r['section_offsets']} and len(batch['cases']) == sum(len(r['section_offsets']) for r in contract['source_cohort']), 'Source cohort inventory')
        check(batch['freeze_sha256'] == sha(freeze_path.read_bytes()), 'Source freeze binding')
        for p,h in freeze['hashes'].items():check(sha(Path(p).read_bytes()) == h, 'Frozen file changed: ' + p)
        check(iso is not None, 'Source ISO required');disc = Disc(str(iso))
        check(disc.verifiedMD5Count == 9 and disc.expectedMD5 == contract['vendor_md5'], 'Raw source manifest')
        check(native['verified_manifest_files'] == 9 and native['vendor_md5'] == contract['vendor_md5'], 'Native manifest binding')
    else:
        check([c['id'] for c in batch['cases']] == contract['synthetic_cases'], 'Synthetic case inventory')
    try:
        check(len(native['cases']) == len(batch['cases']), 'Native case coverage')
        audits = []
        for c, swift in zip(batch['cases'], native['cases']):
            check(c['id'] == swift['id'], 'Native case ID')
            b = safe_file(batch_path.parent, c['section_file']).read_bytes()
            check(sha(b) == c['section_sha256'], 'Candidate digest')
            audit = audit_generated(b, c['input'], swift)
            if disc:
                request = next(r for r in contract['source_cohort'] if r['member'] == c['id'])
                item = next(m for m in disc.members if m.name == c['id']);sections = disc.inspect(item).sections
                check((item.offset,item.size) == (request['iso_offset'],request['member_size']), 'Raw source location')
                sec = next(s for s in sections if s.offset == c['source_section_offset'] and s.name == 'ZE-NAMEN')
                source = disc.read(item.offset + sec.offset, sec.size)
                check(source[:100].hex() == request['headers'][str(sec.offset)], 'Raw source header contract')
                check(sha(source) == c['source_sha256'] and source == safe_file(batch_path.parent,c['source_file']).read_bytes(), 'Raw source body digest')
                vectors = []
                for s in sections:
                    if s.name == 'VEKTORBLOCK':
                        vb = disc.read(item.offset + s.offset + 20, s.size - 20)
                        vectors.append(vector_context(vb,s.offset))
                check(vectors == c['input']['vectors'], 'Raw source forward context differs')
                check(read_raw(source,vectors)['input'] == c['input'], 'Raw source logical inputs differ')
                check(swift['source_sha256'] == sha(source) and swift['source_trailing_locator'] == int.from_bytes(source[92:96],'big'), 'Native source binding')
                audit.update(source_trailing_locator=int.from_bytes(source[92:96],'big'), source_size=len(source), source_sha256=sha(source), generated_byte_equal_source=b == source)
            audits.append(dict(id=c['id'], input=c['input'], audit=audit))
        result = dict(stage=batch['stage'], batch_sha256=sha(batch_path.read_bytes()), native_sha256=sha(native_path.read_bytes()),
                      verified_manifest_files=disc.verifiedMD5Count if disc else None, cases=audits,
                      records=sum(c['audit']['records'] for c in audits), anchors=sum(c['audit']['anchors'] for c in audits),
                      links=sum(len(c['audit']['associations']['links']) for c in audits),
                      bytes=sum(c['audit']['size'] for c in audits), native_raw_agreement=True)
        if not disc:result['synthetic_edit'] = audit_edit(audits)
        output.write_bytes(encode(result))
        print(batch['stage'], 'independent raw/native:', len(audits),'sections;',result['records'],'names;',result['links'],'links')
    finally:
        if disc:disc.close()


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('batch',type=Path);p.add_argument('native',type=Path);p.add_argument('output',type=Path);p.add_argument('--iso',type=Path)
    a=p.parse_args();verify(a.batch,a.native,a.output,a.iso)
