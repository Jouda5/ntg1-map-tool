"""Study homogeneous-attribute forced paths; one/two-edge cases are absent."""
import json, collections
from pathlib import Path
import numpy as np
from local_summary_fields import quantity

def main():
 d=json.load(open('outputs/local-summary-fixtures-v17.json'))
 if d['verified_manifest_files']!=9:raise ValueError('Unverified fixture source')
 rows=d['records'];groups=collections.defaultdict(list);counts=collections.Counter();samples=[]
 for r in rows:
  n=len(r['path']);counts[str(n)]+=1
  if len({e['attribute'] for e in r['path']})!=1:continue
  e=r['path'][0];g=(e['attribute'],r['prefix'][0]);x=quantity(r['prefix'][2]);y=quantity(r['prefix'][1]);groups[g].append([x,y,n,sum(t['chord_m'] for t in r['path'])])
  if len(samples)<12:samples.append(r)
 fits=[]
 for (a,p),rs in groups.items():
  if len(rs)<8:continue
  x=np.array(rs,dtype=float);A=np.column_stack([x[:,0],x[:,2],np.ones(len(x))]);coef=np.linalg.lstsq(A,x[:,1],rcond=None)[0]
  fits.append({'attribute':hex(a),'summary':hex(p),'n':len(rs),'slope':coef[0],'per_edge':coef[1],'intercept':coef[2],'residual_median':float(np.median(abs(x[:,1]-A@coef))),'ratio_quantiles':np.quantile(x[:,1]/np.maximum(1,x[:,0]),[0,.1,.5,.9,1]).tolist(),'samples':rs[:8]})
 fits.sort(key=lambda x:-x['n'])
 out={'iso':d['iso'],'verified_manifest_files':9,'hop_counts':counts,'homogeneous_attribute_regressions':fits,'homogeneous_attribute_examples':samples}
 Path('outputs/local-formula-probe-v18.json').write_text(json.dumps(out,indent=2)+'\n')
 print('hops',counts);print(json.dumps(fits[:22],indent=2))
if __name__=='__main__':main()
