"""Exploratory attribute ranking; this sweep does not establish routing semantics."""
import collections
import json
import sys
from reference_command_probe import load_fixture, walk


def main():
    low3_first = '--low3-first' in sys.argv[1:]
    document = json.load(open('outputs/reference-command-fixtures-v10.json'))
    results, total = collections.Counter(), 0
    failures = collections.defaultdict(list)
    for fixture in document['fixtures']:
        low, incident, anchor = load_fixture(fixture)
        commands = fixture['references']['commands']
        pairs = [(a, b) for a, b in zip(commands, commands[1:])
                 if 'absoluteWord' in a and 'absoluteWord' in b and not b['absoluteWord'] & 0x4000]
        total += len(pairs)
        words = [e.get('attributeDecoding', {}).get('expandedDictionaryWord', 0) for e in low['edges']]
        for mask in [1, 3, 7, 15, 31, 127, 255]:
            for shift in [0, 5, 8, 16, 24]:
                for maximum in [False, True]:
                    for a, b in pairs:
                        edge, source, node = anchor(a)
                        complete = True
                        for _ in range(a['opcode']):
                            options = [o for o in incident[node] if o[1] != edge]
                            if not options:
                                complete = False
                                break
                            if low3_first:
                                road = min(words[o[1]] & 7 for o in options)
                                options = [o for o in options if words[o[1]] & 7 == road]
                            value = (max if maximum else min)((words[o[1]] >> shift) & mask for o in options)
                            selected = {node: [o for o in options if (words[o[1]] >> shift) & mask == value]}
                            path, edges, _ = walk(low, selected, (edge, source, node), 1, 'straight_geographic')
                            edge, source, node = edges[-1], node, path[-1]
                        matched = complete and node == anchor(b)[1]
                        results[mask, shift, maximum] += int(matched)
                        if not matched:
                            failures[mask, shift, maximum].append({'member': fixture['member'], 'command': a,
                                                                 'next_command': b, 'complete': complete,
                                                                 'candidate_end_point': node, 'target_point': anchor(b)[1]})
    ranked = [{'mask': mask, 'shift': shift, 'prefer_maximum': maximum, 'matches': count}
              for (mask, shift, maximum), count in results.most_common()]
    report = {'source_iso': document['iso'], 'verified_manifest_files': document['verified_manifest_files'],
              'method': 'Min/max packed field, then geographically straightest chord; exclude incoming edge.',
              'low3_first': low3_first, 'comparisons': total, 'ranked': ranked,
              'best_rule_failures': [{**row, 'failures': failures[row['mask'], row['shift'], row['prefer_maximum']]}
                                     for row in ranked if row['matches'] == ranked[0]['matches']],
              'limitations': 'Exploratory sweep on the existing sample; no holdout proof. Not a decoder.'}
    name = 'secondary' if low3_first else 'sweep'
    with open(f'outputs/reference-rank-{name}-v10.json', 'w') as output:
        json.dump(report, output, indent=2)
    print(ranked[:10])


if __name__ == '__main__':
    main()
