"""Independent report and source-fixture checks for analysis 0.22."""
import collections
import json
from pathlib import Path


def main():
    d=json.load(open('outputs/side-minimum-validation-v22.json'))
    discovery=json.load(open('outputs/junction-context-discovery-v22.json'))
    cases=json.load(open('outputs/junction-cases-analysis-v22.json'))
    assert d['verified_manifest_files']==9 and d['iso']==discovery['iso']==cases['iso']
    assert not d['failures'] and not d['unsupported']
    assert not discovery['side_field_failures']
    total=collections.Counter();fresh=collections.Counter()
    for member in d['members']:
        total.update(member['counts'])
        if member['cohort']=='fresh':fresh.update(member['counts'])
    assert dict(total)==d['counts']
    for cohort in (total,fresh):
        assert cohort['evaluated']==cohort['field_matches']==cohort['reciprocal_field_matches']==cohort['exact_summary_word_reconstructions']
    assert {m['member'] for m in d['members'] if m['cohort']=='fresh'}==set(d['selection']['fresh_members'])
    for r in d['examples']:
        values=[a&7 for a in r['side_attributes']]
        code=min(values)-1 if values else 7
        assert code==r['stored_code']==r['expected_code']==r['prefix'][0]&7==r['reverse_prefix'][0]&7
    for r in cases['cases']:
        code=min(r['side_values'])-1 if r['side_values'] else 7
        assert code==r['stored_side_code']==r['expected_side_code']
    fr=[r for r in cases['cases'] if r['member']=='ED722_FR9N_1.xac']
    assert len(fr)==2 and all(r['reverse_status']=='forced' for r in fr)
    assert fr[0]['path_descriptors']==fr[1]['path_descriptors'][::-1]
    assert all(r['interior_payload_histogram']=={'[354]':24} and not r['node_metadata_records'] for r in fr)
    report={'iso':d['iso'],'verified_manifest_files':9,'counts':total,'fresh_counts':fresh,
            'discovery_counts':discovery['side_field_counts'],'checked_examples':len(d['examples']),
            'FR9N_reversed_path_confirmed':True,'limitations':'Structural field evidence on known conditional paths, not a new cost or routing formula.'}
    Path('outputs/side-minimum-verification-v22.json').write_text(json.dumps(report,indent=2)+'\n')
    print('PASS: independent minimum/offset calculations, cohort totals and FR9N reciprocal raw-path checks')


if __name__=='__main__':main()
