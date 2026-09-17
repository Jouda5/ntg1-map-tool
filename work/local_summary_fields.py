"""Compare packed path summary bits and quantity models with independent walks."""
import collections, json, math
from pathlib import Path
import numpy as np

def quantity(c):return (c&4095)<<(2*(c>>12))
def main():
    doc=json.load(open('outputs/local-summary-fixtures-v17.json'));rows=doc['records']
    if doc['verified_manifest_files']!=9:raise ValueError('Unverified fixtures')
    table=json.load(open('outputs/cost-tables-v17.json'))['primaryValues']
    vectors=[];values=[];costs=[];examples=[]
    for r in rows:
        path=r['path'];attrs=[e['attribute'] for e in path]
        if not attrs:continue
        o=0;a=0xffffffff
        for w in attrs:o|=w;a&=w
        fields=[a,o,attrs[0],attrs[-1],r['source_fields']['attribute'],r['target_fields']['attribute']]
        # Direction-adjusted attribute word candidate: exchange bits 3 and 4 on reversal.
        oriented=[(w&~24)|((w&8)<<1)|((w&16)>>1) if not e['forward'] else w for w,e in zip(attrs,path)]
        ao=0;aa=0xffffffff
        for w in oriented:ao|=w;aa&=w
        fields.extend([aa,ao])
        vectors.append(fields);values.append(r['prefix'][0])
        length=sum(e['chord_m'] for e in path);q1=quantity(r['prefix'][1]);q2=quantity(r['prefix'][2])
        predictions=[sum(e['chord_m']*table[profile*64+8*(e['attribute']&7)+((e['attribute']>>5)&7)] for e in path) for profile in range(8)]
        costs.append([q1,q2,length,len(path),r['source_fields']['chord_m'],r['target_fields']['chord_m']]+predictions)
    x=np.array(vectors,dtype=np.int64);y=np.array(values,dtype=np.int64);n=len(y)
    names=['and','or','first','last','source_boundary','target_boundary','oriented_and','oriented_or']
    matches={}
    for b in range(13):
        wanted=(y>>b)&1;ones=int(wanted.sum());best=[]
        for j,name in enumerate(names):
            for k in range(31):
                actual=(x[:,j]>>k)&1;equal=int((actual==wanted).sum())
                if equal>=n*.99 or equal<=n*.01:best.append({'field':name,'attribute_bit':k,'equal':equal,'inverse_equal':n-equal})
        matches[b]={'ones':ones,'total':n,'candidates':sorted(best,key=lambda d:-max(d['equal'],d['inverse_equal']))[:20]}
    c=np.array(costs);target=c[:,0];models={}
    for profile in range(8):
        pred=c[:,6+profile];residual=target-pred
        models[profile]={'within_5pct_or_64':int((abs(residual)<=np.maximum(64,target*.05)).sum()),'residual_quantiles':np.quantile(residual,[0,.01,.1,.5,.9,.99,1]).tolist()}
    # Exploratory fit, not a writer formula. Held-out testing required before use.
    factors=np.column_stack([c[:,7],c[:,3],c[:,4],c[:,5],np.ones(n)])
    coef=np.linalg.lstsq(factors,target,rcond=None)[0];residual=target-factors@coef
    report={'iso':doc['iso'],'verified_manifest_files':9,'records':n,'bit_correlations':matches,'cost_profile_models':models,'exploratory_regression':{'features':['profile1_chord_cost','interior_edge_count','source_boundary_chord','target_boundary_chord','constant'],'coefficients':coef.tolist(),'within_5pct_or_64':int((abs(residual)<=np.maximum(64,target*.05)).sum()),'residual_quantiles':np.quantile(residual,[0,.01,.1,.5,.9,.99,1]).tolist()},'limitations':'Cost table is re-extracted through the strict verified-image audit; profile and physical units unassigned. Correlations and fitted coefficients are exploratory, not semantic rules.'}
    Path('outputs/local-summary-fields-v17.json').write_text(json.dumps(report,indent=2)+'\n')
    for b,r in matches.items():print(b,r['ones'],[(d['field'],d['attribute_bit'],d['equal']) for d in r['candidates'][:5]])
    print('MODELS',json.dumps(models,indent=2));print(report['exploratory_regression'])
if __name__=='__main__':main()
