"""Test fixed table-weighted angular costs; no fitted coefficients."""
import collections,json
from pathlib import Path
import numpy as np

def main():
 d=json.load(open('outputs/local-turn-fixtures-v18.json'));a=json.load(open('outputs/local-summary-validation-v17.json'));t=json.load(open('outputs/cost-tables-v17.json'))
 if d['iso']!=a['iso'] or d['verified_manifest_files']!=9 or a['verified_manifest_files']!=9:raise ValueError('Mismatched verification')
 rows=d['records'];aux=t['auxiliaryValues'];modes=['min','max','incoming','outgoing','mean'];angleTerms=[]
 for r in rows:
  attrs=[r['boundary_attributes'][0]]+r['attributes']+[r['boundary_attributes'][1]]
  factors=[aux[v&7] for v in attrs];angles=r['angles'];v=[]
  for name in modes:
   weights=[min(x,y) if name=='min' else max(x,y) if name=='max' else x if name=='incoming' else y if name=='outgoing' else (x+y)/2 for x,y in zip(factors,factors[1:])]
   v.append(sum(abs(a)*w for a,w in zip(angles,weights)))
  v.append(sum(abs(a)*min(x,y) for a,x,y in zip(angles[1:-1],factors[1:-2],factors[2:-1])))
  angleTerms.append(v)
 modes.append('min_interior_only');angles=np.array(angleTerms);lengths=np.array([r['profiles'] for r in rows]);actual=np.array([r['quantity1'] for r in rows]);tolerance=np.maximum(64,actual*.05);models=[]
 for p in range(8):
  for j,name in enumerate(modes):
   residual=actual-lengths[:,p]-angles[:,j]
   models.append({'profile':p,'angle_rule':name,'matches':int((abs(residual)<=tolerance).sum()),'median_absolute_error':float(np.median(abs(residual))),'residual_quantiles':np.quantile(residual,[0,.01,.1,.5,.9,.99,1]).tolist()})
 models.sort(key=lambda r:(-r['matches'],r['median_absolute_error']));best=models[0];p=best['profile'];j=modes.index(best['angle_rule']);prediction=lengths[:,p]+angles[:,j]
 failures=[];by_member=collections.defaultdict(collections.Counter)
 for i,r in enumerate(rows):
  passed=abs(actual[i]-prediction[i])<=tolerance[i];by_member[r['member']]['records']+=1;by_member[r['member']]['matches']+=bool(passed)
  if not passed:failures.append({'member':r['member'],'source':r['source'],'target':r['target'],'prefix':r['prefix'],'actual':int(actual[i]),'predicted':float(prediction[i]),'length_cost':float(lengths[i,p]),'angle_cost':float(angles[i,j]),'error':float(actual[i]-prediction[i]),'angles':r['angles'],'attributes':r['attributes'],'boundary_attributes':r['boundary_attributes']})
 report={'iso':d['iso'],'verified_manifest_files':9,'records':len(rows),'tolerance':'max(64 candidate units, 5% of expanded second value), unchanged from analysis 0.17','models':models,'best_model':best,'members':by_member,'failures':failures,'limitations':'No coefficient fitted; table profile/index, physical units and exact rounding remain hypotheses. All hypotheses use the independently forced paths; branches excluded.'}
 Path('outputs/local-turn-models-v18.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(models[:12],indent=2));print('FAILURES',len(failures),failures[:2])
if __name__=='__main__':main()
