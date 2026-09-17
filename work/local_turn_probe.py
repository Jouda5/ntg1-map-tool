"""Add independently measured junction angles to fixed local-summary paths."""
import json,math,collections
from pathlib import Path
from local_summary_fields import quantity

def main():
 d=json.load(open('outputs/local-summary-fixtures-v17.json'));f=json.load(open('outputs/reference-context-fixtures-v11.json'))
 if d['iso']!=f['iso'] or d['verified_manifest_files']!=9 or f['verified_manifest_files']!=9:raise ValueError('Source mismatch')
 grouped=collections.defaultdict(list)
 for r in d['records']:grouped[r['member']].append(r)
 table=json.load(open('outputs/cost-tables-v17.json'))['primaryValues'];result=[]
 for fixture in f['fixtures']:
  points=fixture['lower']['points'];edges={e['recordOffset']:e for e in fixture['lower']['edges']}
  def vector(a,b):
   p,q=points[a],points[b];return [(q['x']-p['x'])/72000*111195*math.cos((q['y']+p['y'])*.5*9e-6*math.pi/180),(q['y']-p['y'])*9e-6*111195]
  for r in grouped[fixture['member']]:
   source=edges[r['source']];target=edges[r['target']]
   seq=[(source,r['source_end']==1)]+[(edges[e['descriptor']],e['forward']) for e in r['path']]+[(target,r['target_end']==0)]
   ns=[(e['from'],e['to']) if forward else (e['to'],e['from']) for e,forward in seq]
   if any(a[1]!=b[0] for a,b in zip(ns,ns[1:])):raise ValueError('Disconnected oriented path')
   vectors=[vector(a,b) for a,b in ns]
   angles=[math.atan2(a[0]*b[1]-a[1]*b[0],a[0]*b[0]+a[1]*b[1])*180/math.pi for a,b in zip(vectors,vectors[1:])]
   profiles=[sum(e['chord_m']*table[p*64+8*(e['attribute']&7)+((e['attribute']>>5)&7)] for e in r['path']) for p in range(8)]
   scalar=[(e['payload'][1]&0x7fff) if e['payload'][0]&0x4000 else 0 for e in r['path']]
   result.append({'member':r['member'],'source':r['source'],'target':r['target'],'prefix':r['prefix'],'quantity1':quantity(r['prefix'][1]),'quantity2':quantity(r['prefix'][2]),'profiles':profiles,'angles':angles,'scalar':scalar,'path_lengths':[e['chord_m'] for e in r['path']],'attributes':[e['attribute'] for e in r['path']],'path_descriptors':[e['descriptor'] for e in r['path']],'boundary_attributes':[r['source_fields']['attribute'],r['target_fields']['attribute']]})
  print(fixture['member'],flush=True)
 Path('outputs/local-turn-fixtures-v18.json').write_text(json.dumps({'iso':d['iso'],'verified_manifest_files':9,'records':result},separators=(',',':'))+'\n')
if __name__=='__main__':main()
