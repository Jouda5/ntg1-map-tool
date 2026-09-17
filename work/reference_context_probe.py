"""Fixed continuation hypotheses evaluated separately on old and fresh tiles."""
import collections
import json
from reference_command_probe import load_fixture, walk, xy

RULES = {
    'bearing': [],
    'low3_then_bearing': ['low3'],
    'low3_field8_12_then_bearing': ['low3', 'field8_12'],
    'name_then_bearing': ['name'],
    'name_low3_then_bearing': ['name', 'low3'],
    'low3_name_then_bearing': ['low3', 'name'],
    'list_then_bearing': ['list'],
    'shared_record_then_bearing': ['shared'],
    'name_attributes_then_bearing': ['name', 'attributes'],
}


def select(low, options, edge, cue):
    edges = low['edges']
    current = edges[edge]
    word = lambda e: e['attributeDecoding']['expandedDictionaryWord']
    if cue in ('low3', 'field8_12'):
        value = lambda o: word(edges[o[1]]) & 7 if cue == 'low3' else (word(edges[o[1]]) >> 8) & 31
        best = min(value(o) for o in options)
        return [o for o in options if value(o) == best]
    if cue == 'name':
        same = lambda e: bool(set(current['nameIDs']) & set(e['nameIDs']))
    elif cue == 'list':
        current_list = set(w & 0x3fff for w in current['attributeContext']['listWords'])
        same = lambda e: bool(current_list & set(w & 0x3fff for w in e['attributeContext']['listWords']))
    elif cue == 'shared':
        same = lambda e: current['attributeContext']['sharedRecordOffset'] == e['attributeContext']['sharedRecordOffset']
    elif cue == 'attributes':
        same = lambda e: word(current) == word(e)
    else:
        raise ValueError(cue)
    matches = [o for o in options if same(edges[o[1]])]
    return matches or options


def candidate_walk(low, incident, initial, count, cues):
    edge, source, node = initial
    path = [source, node]
    for _ in range(count):
        options = [o for o in incident[node] if o[1] != edge]
        if not options:
            return path, False
        for cue in cues:
            options = select(low, options, edge, cue)
        points, edges, _ = walk(low, {node: options}, (edge, source, node), 1, 'straight_geographic')
        edge, source, node = edges[-1], node, points[-1]
        path.append(node)
    return path, True


def main():
    document = json.load(open('outputs/reference-context-fixtures-v11.json'))
    totals = {cohort: {rule: collections.Counter(total=0, matches=0) for rule in RULES}
              for cohort in ('original', 'held_out')}
    samples, failures = [], []
    for fixture in document['fixtures']:
        low, incident, anchor = load_fixture(fixture)
        commands = fixture['references']['commands']
        cohort = fixture['cohort']
        sample = {rule: collections.Counter(total=0, matches=0) for rule in RULES}
        for a, b in zip(commands, commands[1:]):
            if 'absoluteWord' not in a or 'absoluteWord' not in b or b['absoluteWord'] & 0x4000:
                continue
            expected = low['points'][anchor(b)[1]]
            for rule, cues in RULES.items():
                path, complete = candidate_walk(low, incident, anchor(a), a['opcode'], cues)
                matched = complete and xy(low['points'][path[-1]]) == xy(expected)
                sample[rule]['total'] += 1
                sample[rule]['matches'] += int(matched)
                totals[cohort][rule]['total'] += 1
                totals[cohort][rule]['matches'] += int(matched)
                if not matched:
                    failures.append({'member': fixture['member'], 'cohort': cohort, 'rule': rule,
                                     'command': a, 'next_command': b, 'candidate_nodes': path,
                                     'target_node': anchor(b)[1], 'complete': complete})
        samples.append({'member': fixture['member'], 'cohort': cohort, 'rules': sample})
    report = {'source_iso': document['iso'], 'verified_manifest_files': document['verified_manifest_files'],
              'rules': RULES, 'totals': totals, 'samples': samples, 'failures': failures,
              'skipped_requested_members': document['skipped_requested_members'],
              'limitations': 'The rules were fixed before reading held-out results. Endpoint agreement is not proof of intermediate paths or legal routing.'}
    with open('outputs/reference-context-validation-v11.json', 'w') as output:
        json.dump(report, output, indent=2)
    print(json.dumps(totals, indent=2))


if __name__ == '__main__':
    main()
