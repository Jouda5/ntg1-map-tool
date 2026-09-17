"""Exploratory local-tail record framing and address checks on verified fixtures."""
import bisect
import collections
import json


def parse_tail(words):
    if len(words)<2 or any(not 0<=w<=65535 for w in words) or words[-1]&0x8000 or any(not w&0x8000 for w in words[:-1]):
        raise ValueError('Invalid outer local-tail framing')
    out = []
    at = 0
    while at < len(words):
        start = at
        h = words[at] & 0x7fff
        size = 2 + bool(h & 0x2000) + 3*bool(h & 0x100)
        if at+size > len(words):
            raise ValueError(('truncated', at, h, size, len(words)))
        body_size = 4 if h & 0x100 else 1
        out.append({'offset': start, 'header': h, 'target': words[at+body_size] & 0x7fff,
                    'block': words[at+size-1] & 0x7fff if h & 0x2000 else None,
                    'extra': [w & 0x7fff for w in words[at+1:at+body_size]]})
        at += size
        if bool(h & 0x4000) != (at < len(words)):
            raise ValueError(('list flag', start, h, size, len(words)))
    return out


def encode_tail(records):
    words = []
    for i, r in enumerate(records):
        header = (r['header'] & 0x1fff) | (0x4000 if i+1<len(records) else 0) | (0x2000 if r['block'] is not None else 0)
        words.extend([header] + r['extra'] + [r['target']] + ([] if r['block'] is None else [r['block']]))
    return [w | (0x8000 if i+1<len(words) else 0) for i,w in enumerate(words)]


def main():
    doc = json.load(open('outputs/reference-context-fixtures-v11.json'))
    if doc['verified_manifest_files'] != 9:
        raise ValueError('Incomplete source verification')
    counts, heads, failures, bad_targets = collections.Counter(), collections.Counter(), [], []
    members, shapes = [], collections.Counter()
    for f in doc['fixtures']:
        blocks = f['block_offsets']
        forwards = {e['recordOffset']: e for e in f['lower']['edges']}
        reverses = {e['reverseRecordOffset']: e for e in f['lower']['edges'] if 'reverseRecordOffset' in e}
        stats = collections.Counter()
        for edge in f['lower']['edges']:
            a = edge['attributeContext']
            if not a['localMode']:
                continue
            stats['tails'] += 1
            try:
                records = parse_tail(a['localTail'])
                if encode_tail(records) != a['localTail']:
                    raise ValueError('Local tail reconstruction mismatch')
            except ValueError as exc:
                stats['parse_failed'] += 1
                if len(failures)<30:
                    failures.append({'member': f['member'], 'edge': edge['recordOffset'], 'mode': a['localMode'],
                                     'words': [hex(w) for w in a['localTail']], 'error': str(exc)})
                continue
            stats['parse_ok'] += 1
            stats['round_trip_words'] += len(a['localTail'])
            shapes[str((a['localMode'], any(r['header']&0x100 for r in records), tuple(sorted({bool(r['header']&0x20) for r in records if not r['header']&0x100}))))] += 1
            for record in records:
                heads[str(record['header'] & 0xfff)] += 1
                stats['wide_records' if record['header'] & 0x100 else 'compact_records'] += 1
                block = record['block']
                if block is None:
                    block = bisect.bisect_right(blocks, edge['recordOffset'])-1
                target = blocks[block] + (record['target'] & ~1) if block < len(blocks) else -1
                kind = 'forward' if target in forwards else 'reverse' if target in reverses else 'unresolved'
                if target>=0 and bisect.bisect_right(blocks,target)-1 != block:
                    kind = 'unresolved'
                stats[('wide' if record['header'] & 0x100 else 'compact')+'_target_'+kind] += 1
                if kind == 'unresolved' and len(bad_targets)<30:
                    bad_targets.append({'member': f['member'], 'edge': edge['recordOffset'], 'record': record, 'target': target})
        counts.update(stats)
        members.append({'member': f['member'], 'counts': stats})
        print(f['member'], dict(stats), flush=True)
    print('TOTAL', dict(counts))
    print('HEADS', heads.most_common(30))
    print('FAILURES', json.dumps(failures, indent=2))
    print('BAD TARGETS', json.dumps(bad_targets, indent=2))
    print('MODE SHAPES', dict(shapes))
    from pathlib import Path
    Path('outputs/local-link-fixture-validation-v14.json').write_text(json.dumps({'iso': doc['iso'], 'verified_manifest_files': doc['verified_manifest_files'], 'totals': counts, 'members': members, 'mode_shapes': shapes, 'errors': failures, 'unresolved_targets': bad_targets}, indent=2)+'\n')
    if failures or bad_targets or counts['parse_failed'] or counts['wide_target_forward']+counts['compact_target_forward'] != counts['wide_records']+counts['compact_records']:
        raise ValueError('Local-tail framing or address counterexamples require investigation')


if __name__ == '__main__':
    main()
