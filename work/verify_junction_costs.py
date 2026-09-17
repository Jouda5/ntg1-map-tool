"""Independent checks of v21 audit arithmetic, selection and retained cases."""
import collections
import json
import math
from pathlib import Path


def factor(base, target, summary, incident, aux):
    order=sorted(incident,key=lambda e:e['localDescriptor'])
    i=next(i for i,e in enumerate(order) if e['descriptor']==target)
    return max(base,min(max([base]+[e['factor'] for e in order[i+1:]]),aux[summary&7]))


def main():
    d=json.load(open('outputs/junction-cost-validation-v21.json'))
    aux=json.load(open('outputs/cost-tables-v17.json'))['auxiliaryValues']
    total=collections.Counter();fresh=collections.Counter()
    for m in d['members']:
        total.update(m['counts'])
        if m['cohort']=='fresh':fresh.update(m['counts'])
    assert dict(total)==d['counts']
    assert d['verified_manifest_files']==9 and not d['errors'] and not d['unsupported']
    assert set(d['selection_inputs']['fresh_members'])=={m['member'] for m in d['members'] if m['cohort']=='fresh'}
    checked=set();missed=[]
    for r in d['examples']+d['failures']:
        base=r['auxiliary_factor'];candidate=factor(base,r['target'],r['prefix'][0],r['incident'],aux)
        assert candidate==r['ordered_factor']
        predicted=r['baseline']+(candidate-base)*r['angles'][-1]
        assert math.isclose(predicted,r['predicted'],abs_tol=1e-7)
        assert math.isclose(r['baseline'],r['linear']+r['baseline_angular'],abs_tol=1e-7)
        assert math.isclose(r['predicted'],r['linear']+r['angular'],abs_tol=1e-7)
        assert math.isclose(r['actual']-predicted,r['error'],abs_tol=1e-7)
        key=(r['member'],r['source'],r['target'])
        if key in checked:continue
        checked.add(key)
        if r['actual']!=r['reverse_cost'] and candidate==base:missed.append(r)
    assert len(d['failures'])==total['evaluated']-total['matches']
    assert len(missed)==total['asymmetric_records']-total['asymmetric_selected']
    report={'source':d['iso'],'fresh_counts':fresh,'total_counts':total,'checked_exported_record_identities':len(checked),'asymmetry_gate_counterexamples':missed,'limitations':'Checks arithmetic and reported scope, not vendor semantics or exact rounding.'}
    Path('outputs/junction-cost-verification-v21.json').write_text(json.dumps(report,indent=2)+'\n')
    print('PASS: counts, independent candidate arithmetic, component sums and retained exceptions;',len(checked),'record identities')
    print('Fresh:',dict(fresh))


if __name__=='__main__':main()
