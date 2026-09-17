"""Rejected/competing quantity layouts against path cost hypotheses."""
import json, numpy as np
from pathlib import Path

def main():
 d=json.load(open('outputs/local-summary-fixtures-v17.json'));rows=d['records'];table=json.load(open('outputs/cost-tables-v17.json'))['primaryValues']
 original=json.load(open('outputs/cost-tables-v08.json'))
 if d['verified_manifest_files']!=9 or original['primaryValues']!=table:raise ValueError('Source verification or cost-table comparison failed')
 codes=np.array([r['prefix'][1] for r in rows],dtype=np.int64)
 predictions=np.array([[sum(e['chord_m']*table[p*64+8*(e['attribute']&7)+((e['attribute']>>5)&7)] for e in r['path']) for p in range(8)] for r in rows])
 results=[]
 for mantissa in range(10,15):
  for shift in (1,2):
   values=(codes&((1<<mantissa)-1)).astype(float)*np.power(2.,shift*(codes>>mantissa))
   for p in range(8):
    residual=abs(values-predictions[:,p]);result={'mantissa_bits':mantissa,'exponent_multiplier':shift,'profile':p,'within_5pct_or_64':int((residual<=np.maximum(64,values*.05)).sum())};results.append(result)
 results.sort(key=lambda r:-r['within_5pct_or_64'])
 Path('outputs/local-quantity-models-v17.json').write_text(json.dumps({'iso':d['iso'],'verified_manifest_files':9,'records':len(rows),'cost_table_equal_to_previous':True,'models':results,'limitations':'All models compare to an unproved profile/index formula over graph chord lengths. A failed comparison does not by itself falsify a numeric packing.'},indent=2)+'\n')
 print(results[:12])
if __name__=='__main__':main()
