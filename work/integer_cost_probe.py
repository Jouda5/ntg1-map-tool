"""Exact arithmetic residuals; these are not geometry-decoded turn angles."""
import collections
import hashlib
import json
import sys
from pathlib import Path
from junction_pair_probe import quantity


def angular_range(length,word,weight,factor,policy='floor'):
    if not 0<=length<=4095 or not 0<=weight<=0xffffffff or not 1<=factor<=0xffffffff:
        raise ValueError('Invalid arithmetic inputs')
    cost=quantity(word);step=4**(word>>12);base=weight*length
    if policy=='floor':low,high,denom=cost-base,cost+step-1-base,factor
    elif policy=='nearest':low,high,denom=2*(cost-base)-step,2*(cost-base)+step-1,2*factor
    elif policy=='ceil':low,high,denom=cost-step+1-base,cost-base,factor
    else:raise ValueError('Unknown packing policy')
    lo=max(0,-(-low//denom));hi=high//denom
    return [lo,hi] if lo<=hi else None


def count_row(counts,row):
    counts['eligible']+=1
    ranges={p:angular_range(row['prefix'][2],row['prefix'][1],row['weight'],row['factor'],p) for p in ('floor','nearest','ceil')}
    for p,v in ranges.items():
        counts[p+'_compatible']+=v is not None
        counts[p+'_unique']+=v is not None and v[0]==v[1]
    v=ranges['floor']
    if v:counts['range_exceeds_180_per_turn']+=v[1]>180*(row['interior_links']+1)
    return ranges


def discovery():
    b=Path('outputs/local-summary-fixtures-v17.json').read_bytes();d=json.loads(b)
    tb=Path('outputs/cost-tables-v17.json').read_bytes();t=json.loads(tb)
    assert d['verified_manifest_files']==9
    counts=collections.Counter();failures=[];examples=[]
    for r in d['records']:
        attrs=[e['attribute'] for e in r['path']]
        weights={t['primaryValues'][64*((a>>10)&7)+8*(a&7)+((a>>5)&7)] for a in attrs}
        factors={t['auxiliaryValues'][a&7] for a in [r['source_fields']['attribute']]+attrs+[r['target_fields']['attribute']]}
        if r['prefix'][0]&7!=7 or r['prefix'][2]>>12 or len(weights)!=1 or len(factors)!=1:continue
        row={k:r[k] for k in ('member','source','target','prefix')}
        row.update(weight=next(iter(weights)),factor=next(iter(factors)),interior_links=len(attrs))
        ranges=count_row(counts,row);row['ranges']=ranges
        if ranges['floor'] is None:failures.append(row)
        elif len(examples)<12:examples.append(row)
    out={'iso':d['iso'],'verified_manifest_files':9,'input_sha256':hashlib.sha256(b).hexdigest(),
         'table_sha256':hashlib.sha256(tb).hexdigest(),'counts':counts,'failures':failures,'examples':examples,
         'limitations':'Discovery subset: zero length exponent, constant primary/common auxiliary coefficients, side-free field from independently validated v22 rule. Integer angular residual is inferred from cost and length, not generated from coordinates.'}
    Path('outputs/integer-cost-discovery-v24.json').write_text(json.dumps(out,indent=2)+'\n')
    print('DISCOVERY',dict(counts))


def verify():
    data=Path('outputs/integer-cost-validation-v24.json').read_bytes();d=json.loads(data);choice=d['selection']
    assert d['verified_manifest_files']==9
    assert hashlib.sha256(Path('work/integer-cost-selection-v24.json').read_bytes()).hexdigest()==d['selection_sha256']
    assert hashlib.sha256(Path('work/junction-pair-selection-v23.json').read_bytes()).hexdigest()==choice['previous_selection_sha256']
    for name,h in choice['input_sha256'].items():assert hashlib.sha256(Path('outputs',name).read_bytes()).hexdigest()==h
    catalog=json.loads(Path('outputs/junction-pair-catalog-v23.json').read_text());assert catalog['iso']==d['iso'] and catalog['verified_manifest_files']==9
    names=sorted(n for n in catalog['members'] if n.endswith('_1.xac'))
    assert [n for i,n in enumerate(names) if i%61==21 and n not in set(choice['excluded_members'])]==choice['fresh_members']
    totals=collections.Counter();fresh=collections.Counter()
    for m in d['members']:
        totals.update(m['counts'])
        if m['cohort']=='fresh':fresh.update(m['counts'])
    assert dict(totals)==d['counts']
    stats=collections.defaultdict(collections.Counter);examples=[];seen=set()
    for row in d['records']:
        key=row['member'],row['source'],row['target'];assert key not in seen;seen.add(key)
        cohort='fresh' if row['member'] in choice['fresh_members'] else 'regression'
        ranges=count_row(stats[cohort],row);v=ranges['floor']
        assert v==row.get('angular_range')
        if v:
            word=row['prefix'][1];step=4**(word>>12)
            for a in set(v):
                value=row['weight']*row['prefix'][2]+row['factor']*a
                assert ((word>>12)<<12)|((value//step))==word
        if row['member']=='ED722_FR9N_1.xac' and row['source']==356244 or row['member']=='ED722_NL10_1.xac' and row['source']==534978:
            examples.append(row)
    assert len(d['records'])==totals['eligible'] and len(d['failures'])==totals['eligible']-totals['floor_compatible']
    assert stats['fresh']['eligible']==fresh['eligible'] and stats['fresh']['floor_unique']==fresh['unique_angular']
    assert len(examples)==2
    out={'iso':d['iso'],'verified_manifest_files':9,'input_sha256':hashlib.sha256(data).hexdigest(),
         'fresh_counts':fresh,'total_counts':totals,'packing_controls_by_cohort':stats,
         'checked_record_identities':len(seen),'regressions':examples,
         'limitations':'Independent integer inequalities and source-exponent packing checks. Existence or uniqueness of a residual does not independently validate its derivation from geometry. Ambiguous intervals remain ambiguous; mixed coefficients, side links and quantized length are outside scope.'}
    Path('outputs/integer-cost-verification-v24.json').write_text(json.dumps(out,indent=2)+'\n')
    print('PASS: independent integer intervals and packing for',len(seen),'records; FRESH',dict(fresh),'POLICIES',dict(stats['fresh']))


if __name__=='__main__':
    if sys.argv[1:]==['--verify']:verify()
    elif not sys.argv[1:]:discovery()
    else:raise SystemExit('Usage: integer_cost_probe.py [--verify]')
