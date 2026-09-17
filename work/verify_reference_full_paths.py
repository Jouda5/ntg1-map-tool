"""Independently reconnect every exported complete candidate from descriptor addresses."""
import json
from reference_command_probe import load_fixture, geographic, xy
from reference_full_paths import compact_values

fixtures = json.load(open('outputs/reference-context-fixtures-v11.json'))
report = json.load(open('outputs/reference-full-paths-v12.json'))
by_name = {f['member']: f for f in fixtures['fixtures']}
cache = {name: load_fixture(f) for name, f in by_name.items()}
lookups = {name: {e['recordOffset']: i for i, e in enumerate(f['lower']['edges'])} for name, f in by_name.items()}
checked = 0
for path in report['paths']:
    f = by_name[path['member']]
    for kind in ('01', '10'):
        indices = compact_values(path['compact'+kind])
        assert indices == path['compact'+kind+'_block_ordinals']
        assert [f['block_offsets'][i] for i in indices] == path['compact'+kind+'_member_offsets']
    if path['status'] != 'unique':
        continue
    low, incident, anchor = cache[path['member']]
    edge, source, node = anchor(path['runs'][0]['command'])
    indices = [lookups[path['member']][offset] for offset in path['descriptor_bytes']]
    assert indices[0] == edge
    assert len(indices) == sum(r['command']['opcode']+1 for r in path['runs'])
    nodes = [source, node]
    for i in indices[1:]:
        e = low['edges'][i]
        assert node in (e['from'], e['to'])
        node = e['to'] if node == e['from'] else e['from']
        nodes.append(node)
    high = next(e for e in f['higher']['edges'] if e['recordOffset'] == path['higher_descriptor_byte'])
    assert xy(low['points'][source]) == xy(f['higher']['points'][high['from']])
    assert xy(low['points'][node]) == xy(f['higher']['points'][high['to']])
    assert [geographic(low['points'][n]) for n in nodes] == path['coordinates']
    checked += 1
assert checked == report['totals']['unique']
geo = json.load(open('outputs/reference-full-paths-v12.geojson'))
assert len(geo['features']) == checked
print(f'PASS: {checked} complete exported candidates reconnect their exact endpoints; all compact block addresses agree')
