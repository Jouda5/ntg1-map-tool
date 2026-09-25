"""v36 zero references/extra bytes: fixed-cohort storage and entity context.

Uses the frozen v34/v35 framing rules. Exact position/name matches are recorded
as controls only: they never supply or replace a POI's stored road reference.
"""
import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from poi_road_probe import records as local_records
from global_poi_probe import records as global_records

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'webapp'))
from ntg.core import Section
from ntg.names import NameDecoder
from ntg.pois import PoiDecoder


def sha(raw):return hashlib.sha256(raw).hexdigest()


def annotate(rows):
    nonzero_positions=defaultdict(list);nonzero_flag_categories=defaultdict(list)
    for r in rows:
        r['zero_pair']=r.get('block',r.get('global_block_id'))==r['offset']==0
        r['extra_offset']=(r['start']+2+(1+(r['flags']&3))+(1+((r['flags']>>2)&3))+
                           (1+((r['flags']>>4)&1))) if r['flags']&128 else None
        if not r['zero_pair']:
            nonzero_positions[(r['x'],r['y'])].append(r)
            nonzero_flag_categories[(r['flags'],r['category'])].append(r['ordinal'])
    for r in rows:
        if not r['zero_pair']:continue
        r['same_flags_category_nonzero']=nonzero_flag_categories[(r['flags'],r['category'])]
        r['same_position_nonzero']=[{'ordinal':other['ordinal'],
                                    'same_name':r['name']==other['name'],
                                    'same_category':r['category']==other['category'],
                                    'same_city':r['city']==other['city'],
                                    'same_z':r['z']==other['z']}
                                   for other in nonzero_positions[(r['x'],r['y'])]]
    return rows


def statistics(rows):
    zeros=[r for r in rows if r['zero_pair']]
    return {'records':len(rows),'zero_pairs':len(zeros),
            'extra_values':dict(Counter('absent' if r['extra'] is None else f'{r["extra"]:02x}' for r in rows)),
            'states':dict(Counter(f"{'zero' if r['zero_pair'] else 'nonzero'}/extra={r['extra']}/extension={bool(r['extension_hex'])}" for r in rows)),
            'marker_mismatches':[r['ordinal'] for r in rows if (r['extra']==6)!=r['zero_pair']],
            'zero_extensions':[r['ordinal'] for r in zeros if r['extension_hex']],
            'zero_shared_flags_category':sum(bool(r['same_flags_category_nonzero']) for r in zeros),
            'zero_same_position_nonzero':sum(bool(r['same_position_nonzero']) for r in zeros),
            'zero_same_entity_nonzero':sum(any(m['same_name'] and m['same_category'] for m in r['same_position_nonzero']) for r in zeros),
            'zero_same_entity_city_nonzero':sum(any(m['same_name'] and m['same_category'] and m['same_city'] for m in r['same_position_nonzero']) for r in zeros),
            'extra_bytes':sum(r['extra'] is not None for r in rows)}


def run(cohort):
    root=Path('outputs/poi-zero-fixtures-v36');manifest=json.loads((root/'manifest.json').read_text())
    cases=[]
    for member in manifest['members']:
        if member['cohort']!=cohort:continue
        raw=(root/(member['member']+'.bin')).read_bytes()
        if sha(raw)!=member['member_sha256']:raise ValueError('Member hash')
        global_mode=member['member'].endswith('.poi')
        s=next(s for s in member['sections'] if s['name']==('GLOBAL POIS' if global_mode else 'LOCAL POIS'))
        b=raw[s['offset']+20:s['offset']+s['size']]
        rows=(global_records if global_mode else local_records)(b)
        text=PoiDecoder._texts(b,PoiDecoder._header(b))
        names=[]
        if not global_mode:
            ns=next(s for s in member['sections'] if s['name']=='ZE-NAMEN')
            names=NameDecoder.decode_all(raw[ns['offset']+20:ns['offset']+ns['size']],Section(**ns))
        for r,t in zip(rows,text):
            r['name']=t['name'];r['fields']=t['fields']
            r['area_name']=names[r['city']]['text'] if r['city']<len(names) else None
        if len(rows)!=len(text):raise ValueError('Entity count')
        annotate(rows)
        for r in rows:
            r['source_iso_offset']=member['member_iso_offset']+s['offset']+20+r['start']
            r['extra_iso_offset']=member['member_iso_offset']+s['offset']+20+r['extra_offset'] if r['extra_offset'] is not None else None
        cases.append({'member':member['member'],'member_sha256':sha(raw),'section':s,'records':rows,'summary':statistics(rows)})
    return {'analysis':'0.36','cohort':cohort,'algorithm_sha256':sha(Path(__file__).read_bytes()),
            'selection_sha256':manifest['selection_sha256'],'cases':cases,
            'records':sum(c['summary']['records'] for c in cases),
            'zero_pairs':sum(c['summary']['zero_pairs'] for c in cases),
            'extra_bytes':sum(c['summary']['extra_bytes'] for c in cases)}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cohort',choices=('discovery','reserved'));p.add_argument('output',type=Path);a=p.parse_args()
    if a.output.exists():p.error('Output exists')
    if a.cohort=='reserved':
        freeze=json.loads(Path('work/poi-zero-freeze-v36.json').read_text())
        for path,digest in freeze['hashes'].items():
            if sha(Path(path).read_bytes())!=digest:raise ValueError('Frozen input: '+path)
    result=run(a.cohort)
    with a.output.open('x') as out:json.dump(result,out,sort_keys=True)
    print(json.dumps({k:result[k] for k in ('cohort','records','zero_pairs','extra_bytes')}))
    for c in result['cases']:print(c['member'],json.dumps(c['summary']))
