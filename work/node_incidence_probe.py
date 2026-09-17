"""Candidate node metadata storage: ordered pairs of incident-link ordinals.

Meaning and direction of the pairs remain unknown. FE escapes are rejected,
not skipped; optional metadata words remain opaque.
"""
import collections
import hashlib
import json
from pathlib import Path


def decode(prefix, words, degree):
    if not 0 <= prefix <= 65535 or prefix & 0xc000 != 0x8000 or not 1 <= degree <= 15:
        raise ValueError('Unsupported prefix or incidence count')
    count = (prefix >> 8) & 15
    optional = ((prefix >> 12) & 1) + ((prefix >> 13) & 1)
    if count == 15 or len(words) != count + optional:
        raise ValueError('Unsupported extended count or word count')
    if any(not 0 <= w <= 65535 for w in words):
        raise ValueError('Metadata word outside u16')
    values = [b for w in words[:count] for b in (w >> 8, w & 255)]
    if values and values[-1] == 255:
        values.pop()
    pairs = []
    for b in values:
        if b == 254:
            raise ValueError('Unresolved FE metadata escape')
        a, c = b >> 4, b & 15
        if a >= degree or c >= degree:
            raise ValueError('Pair ordinal outside node incidences')
        pairs.append((a, c))
    return pairs, words[count:]


def encode(prefix, pairs, optional_words, degree):
    if not 0 <= prefix <= 65535 or prefix & 0xc000 != 0x8000 or not 1 <= degree <= 15:
        raise ValueError('Unsupported prefix or degree')
    if len(optional_words) != ((prefix >> 12) & 1) + ((prefix >> 13) & 1):
        raise ValueError('Optional word count mismatch')
    if any(not 0 <= w <= 65535 for w in optional_words):
        raise ValueError('Optional metadata outside u16')
    values = []
    for a, b in pairs:
        if not 0 <= a < degree or not 0 <= b < degree:
            raise ValueError('Pair ordinal outside node incidences')
        values.append((a << 4) | b)
    if len(values) % 2:
        values.append(255)
    count = len(values) // 2
    if count >= 15:
        raise ValueError('Extended pair count not established')
    return ((prefix & 0xf0ff) | (count << 8),
            [(values[i] << 8) | values[i+1] for i in range(0, len(values), 2)] + list(optional_words))


def audit(path):
    blob = path.read_bytes()
    doc = json.loads(blob)
    if doc['verified_manifest_files'] != 9:
        raise ValueError('Unverified input')
    counts, failures, examples = collections.Counter(), [], []
    for m in doc['members']:
        for r in m['metadata_records']:
            counts['metadata_nodes'] += 1
            try:
                ds = r['ordered_incident_descriptors']
                pairs, optional = decode(r['prefix'], r['metadata_words'], len(ds))
                rebuilt = encode(r['prefix'], pairs, optional, len(ds))
                if rebuilt != (r['prefix'], r['metadata_words']):
                    raise ValueError('Byte reconstruction mismatch')
                counts['exact_nodes'] += 1
                counts['nodes_with_pairs'] += bool(pairs)
                counts['pairs'] += len(pairs)
                counts['optional_words_preserved'] += len(optional)
                counts['self_pairs'] += sum(a == b for a, b in pairs)
                if len(examples) < 12 and pairs:
                    examples.append({'member': m['member'], 'record': r['record_offset'],
                                     'pairs': pairs, 'candidate_descriptor_pairs': [(ds[a], ds[b]) for a, b in pairs]})
            except ValueError as err:
                failures.append({'member': m['member'], 'record': r, 'error': str(err)})
    return {'iso': doc['iso'], 'verified_manifest_files': 9, 'input': str(path),
            'sha256': hashlib.sha256(blob).hexdigest(), 'counts': counts, 'failures': failures,
            'examples': examples}


def main():
    reports = [audit(Path('outputs/geometry-input-fixtures-v20.json'))]
    fresh = Path('outputs/geometry-input-fresh-v20.json')
    if fresh.exists():
        reports.append(audit(fresh))
    out = {'cohorts': reports, 'scope': 'Candidate pair storage only. Optional words opaque; FE/count escapes unsupported. Ordinal mapping to physical descriptor order is a hypothesis, not established vendor ordering. No turn permissions or pair direction assigned.'}
    Path('outputs/node-incidence-validation-v20.json').write_text(json.dumps(out, indent=2)+'\n')
    for r in reports:
        print(r['input'], r['counts'], 'unsupported', len(r['failures']))
        for e in r['failures'][:5]:
            print(e['member'], e['record']['record_offset'], e['error'], e['record']['metadata_words'])


if __name__ == '__main__':
    main()
