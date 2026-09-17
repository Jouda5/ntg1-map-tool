"""Fixed candidate: attribute-selected linear cost plus table angular penalty."""
import json,collections
from pathlib import Path
import numpy as np

def main():
 d=json.load(open('outputs/local-turn-fixtures-v18.json'));v=json.load(open('outputs/local-summary-validation-v17.json'));table=json.load(open('outputs/cost-tables-v17.json'))
 if d['iso']!=v['iso'] or d['verified_manifest_files']!=9 or v['verified_manifest_files']!=9:raise ValueError('Unverified or mismatched source')
 rows=d['records'];counts=collections.Counter();errors=[];failures=[];members=collections.defaultdict(collections.Counter);examples=[];residuals=[]
 for r in rows:
  attrs=r['attributes'];allattrs=[r['boundary_attributes'][0]]+attrs+[r['boundary_attributes'][1]]
  aux={table['auxiliaryValues'][a&7] for a in allattrs}
  if len(aux)!=1:errors.append({'member':r['member'],'source':r['source'],'aux':sorted(aux)});continue
  factor=next(iter(aux));indices=[64*((a>>10)&7)+8*(a&7)+((a>>5)&7) for a in attrs]
  linear=sum(m*table['primaryValues'][i] for m,i in zip(r['path_lengths'],indices));angular=factor*sum(abs(a) for a in r['angles']);predicted=linear+angular;actual=r['quantity1'];error=actual-predicted;tol=max(64,actual*.05)
  residuals.append(error);passed=abs(error)<=tol;counts['records']+=1;counts['matches']+=passed;members[r['member']]['records']+=1;members[r['member']]['matches']+=passed
  example={'member':r['member'],'source':r['source'],'target':r['target'],'prefix':r['prefix'],'actual':actual,'predicted':predicted,'linear':linear,'angular':angular,'error':error,'tolerance':tol,'indices':indices,'angular_factor':factor,'angles':r['angles'],'attributes':attrs,'path_descriptors':r['path_descriptors']}
  if not passed:failures.append(example)
  if len(examples)<10:examples.append(example)
 out={'iso':d['iso'],'verified_manifest_files':9,'counts':counts,'members':members,'errors':errors,'failures':failures,'examples':examples,'residual_quantiles':np.quantile(residuals,[0,.01,.1,.5,.9,.99,1]).tolist(),'median_absolute_error':float(np.median(np.abs(residuals))),'formula':'sum chord_metres * primary[64*((attribute>>10)&7)+8*(attribute&7)+((attribute>>5)&7)] + sum abs(heading_change_degrees) * auxiliary[attribute&7]. All adjacent auxiliary values must agree; include boundary turns but not boundary lengths.','limitations':'Approximate ground chords and angles. Exact vendor geometry, angle quantization, arithmetic, units and rounding remain unestablished. Branching paths excluded.'}
 Path('outputs/local-cost-formula-v18.json').write_text(json.dumps(out,indent=2)+'\n');print({k:v for k,v in out.items() if k not in ['failures','members','examples']});print('FAILURES',failures[:4])
if __name__=='__main__':main()
