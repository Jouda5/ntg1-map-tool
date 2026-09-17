import collections,json
from pathlib import Path
from local_summary_fields import quantity

def main():
 d=json.load(open('outputs/local-summary-fixtures-v17.json'));r=d['records'];hist=collections.defaultdict(collections.Counter);examples=collections.defaultdict(list)
 if d['verified_manifest_files']!=9:raise ValueError('Unverified source fixtures')
 for e in r:
  a=e['source_fields']['attribute'];p=e['prefix'][0];direction=(a>>3)&3
  oriented=direction if e['source_end'] else ((direction&1)<<1)|((direction&2)>>1)
  hist['packed_low3_by_oriented_source'][str((oriented,p&7))]+=1
  hist['bit8_by_oriented_source'][str((oriented,(a>>19)&1,(p>>8)&1))]+=1
  hist['packed_column_source_column'][str(((a>>5)&7,(p>>5)&7))]+=1
  hist['quantity_asymmetry_by_orientation'][str((oriented,e['prefix'][1]==e['reverse_prefix'][1]))]+=1
  attrs=[a['attribute'] for a in e['path']]
  for bit in (3,4,10,11,12):hist['source_bit_match'][str(bit)]+=((a>>bit)&1)==((p>>bit)&1)
  if ((a>>19)&1)!=((p>>8)&1) and len(examples['bit8'])<50:examples['bit8'].append({'member':e['member'],'source':e['source'],'target':e['target'],'source_end':e['source_end'],'source_attribute':a,'prefix':e['prefix'],'reverse_prefix':e['reverse_prefix'],'orientation':oriented})
 out={'iso':d['iso'],'verified_manifest_files':d['verified_manifest_files'],'records':len(r),'histograms':hist,'examples':examples};Path('outputs/local-summary-direction-v17.json').write_text(json.dumps(out,indent=2)+'\n')
 for k,h in hist.items():print(k,h.most_common(35))
if __name__=='__main__':main()
