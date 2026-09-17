"""Independent v23 arithmetic, provenance and retained-exception checks."""
import collections
import hashlib
import json
import math
from pathlib import Path
from junction_pair_probe import pair_factor, quantity


def main():
    path=Path('outputs/junction-pair-validation-v23.json');data=path.read_bytes();d=json.loads(data)
    choice=d['selection'];table=json.loads(Path('outputs/cost-tables-v17.json').read_text())
    assert d['verified_manifest_files']==9
    assert hashlib.sha256(Path('work/junction-pair-selection-v23.json').read_bytes()).hexdigest()==d['selection_sha256']
    for name,expected in choice['exclusion_report_sha256'].items():
        assert hashlib.sha256(Path('outputs',name).read_bytes()).hexdigest()==expected,name
    cat=Path('outputs/junction-pair-catalog-v23.json').read_bytes()
    assert hashlib.sha256(cat).hexdigest()==choice['catalog_sha256']
    catalog=json.loads(cat);assert catalog['iso']==d['iso'] and catalog['verified_manifest_files']==9
    names=sorted(n for n in catalog['members'] if n.endswith('_1.xac'))
    assert [n for i,n in enumerate(names) if i%61==19 and n not in set(choice['excluded_members'])]==choice['fresh_members']
    total=collections.Counter();fresh=collections.Counter();seen=set()
    for m in d['members']:
        assert m['member'] not in seen;seen.add(m['member']);total.update(m['counts'])
        if m['cohort']=='fresh':fresh.update(m['counts'])
    assert dict(total)==d['counts'] and not d['unsupported']
    assert set(choice['fresh_members'])|set(choice['regression_members'])==seen
    counts=collections.Counter();missed=[];regressions=[];keys=set();order_controls=[]
    for r in d['retained']:
        key=(r['member'],r['source'],r['target'],r['source_end'],r['target_end'])
        assert key not in keys;keys.add(key)
        inc=[dict(descriptor=e['descriptor'],local_descriptor=e['localDescriptor'],attribute=e['attribute']) for e in r['incident']]
        base=r['base_factor'];factor=pair_factor(base,r['path_descriptors'][-1],r['target'],inc,table['auxiliaryValues'])
        assert factor==r['pair_factor']
        baseline=r['linear']+base*sum(r['angles'])
        predicted=baseline+(factor-base)*r['angles'][-1]
        assert math.isclose(baseline,r['baseline'],abs_tol=1e-7)
        assert math.isclose(predicted,r['predicted'],abs_tol=1e-7)
        actual,reverse=quantity(r['prefix'][1]),quantity(r['reverse_prefix'][1]);tol=max(64,.05*actual)
        assert r['tolerance_failure']==(abs(actual-predicted)>tol)
        counts['failures']+=r['tolerance_failure'];counts['changed']+=factor!=base
        counts['asymmetric']+=actual!=reverse
        counts['selected']+=actual!=reverse and factor!=base
        counts['changed_equal_reciprocal']+=actual==reverse and factor!=base
        if actual!=reverse and factor==base:missed.append(r)
        if r['member']=='ED722_DE1W_1.xac' and r['source'] in [110378,223612]:regressions.append(r)
        ordered=sorted(inc,key=lambda e:e['local_descriptor'])
        incoming=next(e for e in ordered if e['descriptor']==r['path_descriptors'][-1])
        at=next(i for i,e in enumerate(ordered) if e['descriptor']==r['target'])
        suffix=ordered[at+1:]
        last=max(base,table['auxiliaryValues'][((incoming['attribute']&7)+(suffix[-1]['attribute']&7))//2]) if suffix else base
        if last!=factor:
            order_controls.append(dict(r,last_descriptor_factor=last))
    assert counts['failures']==total['evaluated']-total['pair_matches']
    assert counts['changed']==total['pair_changed'] and counts['asymmetric']==total['asymmetric']
    assert counts['selected']==total['pair_asymmetry_selected']
    assert counts['changed_equal_reciprocal']==total['pair_changed_equal_reciprocal']
    assert len(regressions)==2 and all(r['pair_factor']==96 and r['v21_factor']==77 for r in regressions)
    for r in d['short_controls']:
        assert len(r['path_descriptors'])>=8 and len(set(r['attributes']))==1 and len(r['incident'])==2
        assert len(r['points'])==len(r['attributes'])+1
        assert len(r['payload_words'])==len(r['path_descriptors'])
    out={'input_sha256':hashlib.sha256(data).hexdigest(),'iso':d['iso'],'verified_manifest_files':9,
         'fresh_counts':fresh,'total_counts':total,'checked_retained_records':len(keys),
         'asymmetry_selection_counterexamples':missed,'de1w_regressions':regressions,
         'post_audit_last_descriptor_controls':order_controls,
         'limitations':'Independent arithmetic and selection checks; not exact vendor semantics or a proven reciprocal route.'}
    Path('outputs/junction-pair-verification-v23.json').write_text(json.dumps(out,indent=2)+'\n')
    print('PASS:',len(keys),'retained records; fresh',dict(fresh),'missed asymmetries',len(missed))


if __name__=='__main__':main()
