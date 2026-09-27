"""v38 global city-associated bytes and bounded source-directory controls.

The raw 03ffff observation is not promoted into a resolved name ID or a proven
sentinel. Text is diagnostic only and never chooses a target member or record.
"""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from global_poi_probe import records
from ntg.core import Section
from ntg.names import NameDecoder
from ntg.pois import PoiDecoder


def sha(raw):return hashlib.sha256(raw).hexdigest()


def city_fields(b,row):
    flags,lf=row['flags'],row['link_flags']
    at=row['start']+2+1+(flags&3)+1+((flags>>2)&3)+1+((flags>>4)&1)+bool(flags&128)
    first_width=1+(lf&1);size=first_width+2*bool(lf&2)
    raw=b[at:at+size]
    if len(raw)!=size or at+size!=row['link_start']:raise ValueError('City field bounds')
    return {'offset':at,'raw_hex':raw.hex(),'first_width':first_width,'first':int.from_bytes(raw[:first_width],'big'),
            'following_u16':int.from_bytes(raw[first_width:],'big') if lf&2 else None,
            'combined_value':int.from_bytes(raw,'big'),'matches_03ffff':raw==bytes.fromhex('03ffff')}


def name_bound(member,index):
    if index is None:return 'no_value'
    if not member['name_tables']:return 'no_name_table'
    return 'in_range' if any(0<=index<t['declared_names'] for t in member['name_tables']) else 'out_of_range'


def run(cohort):
    root=Path('outputs/poi-city-fixtures-v38');manifest=json.loads((root/'manifest.json').read_text())
    directory_raw=Path('outputs/poi-city-directory-v38.json').read_bytes();directory=json.loads(directory_raw)
    catalog_raw=Path('outputs/global-poi-fixtures-v35/vectors.json').read_bytes();catalog=json.loads(catalog_raw)
    old_manifest=json.loads(Path('outputs/global-poi-fixtures-v35/manifest.json').read_text())
    if sha(catalog_raw)!=old_manifest['vectors_sha256'] or not manifest['vendor_md5']==directory['vendor_md5']==old_manifest['vendor_md5']:raise ValueError('Source identity')
    members=directory['members'];tile_members={}
    for name,m in members.items():tile_members.setdefault(str(m['tile_id']),[]).append(name)
    def tile_control(tile,index):
        names=tile_members.get(str(tile),[])
        return {'status':'known_tile' if names else 'unknown_tile','members':{name:name_bound(members[name],index) for name in names}}
    def vector_control(gid,index):
        entry=catalog.get(str(gid));names=[] if entry is None else sorted({c['member'] for c in entry['copies']})
        return {'status':'known_vector' if entry else 'unknown_vector','members':{name:name_bound(members[name],index) if name in members else 'not_xac' for name in names}}
    cases=[];witnesses=[]
    with Path(manifest['iso']).open('rb') as source:
        for member in manifest['members']:
            if member['cohort']!=cohort:continue
            raw=(root/(member['member']+'.bin')).read_bytes()
            if sha(raw)!=member['member_sha256']:raise ValueError('Fixture hash')
            section=next(s for s in member['sections'] if s['name']=='GLOBAL POIS')
            b=raw[section['offset']+20:section['offset']+section['size']]
            rows=records(b);texts=PoiDecoder._texts(b,PoiDecoder._header(b));output=[]
            if len(rows)!=len(texts):raise ValueError('Text/record count')
            for row,text in zip(rows,texts):
                f=city_fields(b,row);a,z=f['first'],f['following_u16']
                if a!=row['city'] or z!=row['city_extra']:raise ValueError('Framing disagreement')
                controls={'first_tile_following_name':tile_control(a,z),'following_tile_first_name':tile_control(z,a),
                          'first_vector_following_name':vector_control(a,z),'following_vector_first_name':vector_control(z,a),
                          'combined_is_tile':str(f['combined_value']) in tile_members,'combined_is_vector':str(f['combined_value']) in catalog}
                main=[]
                if row['global_block_id']!=0 or row['offset']!=0:
                    entry=catalog.get(str(row['global_block_id']))
                    if entry:
                        for name in sorted({c['member'] for c in entry['copies']}):
                            if name not in members:continue
                            m=members[name]
                            main.append({'member':name,'first_name':name_bound(m,a),'following_name':name_bound(m,z),'combined_name':name_bound(m,f['combined_value'])})
                            # Fixed first-two-record diagnostic, never a text-selected target.
                            if row['ordinal']<2 and m['name_tables'] and name_bound(m,a)=='in_range':
                                table=m['name_tables'][0];source.seek(table['header_iso_offset']);nb=source.read(table['section_size']-20)
                                s=Section(name='ZE-NAMEN',offset=table['section_offset'],size=table['section_size'],missing=0,versionWord=int.from_bytes(nb[:4],'big'))
                                decoded=NameDecoder.decode_all(nb,s)[a]
                                witnesses.append({'poi_member':member['member'],'poi_ordinal':row['ordinal'],'target_member':name,
                                                  'name_id':a,'table':table,'table_sha256':sha(nb),'decoded':{k:decoded[k] for k in ('nameID','text','byteStart','reuse','area')},
                                                  'poi_city_text':text['fields'].get('city'),'text_equal':decoded['text']==text['fields'].get('city')})
                controls['main_road_tables']=main
                output.append({'ordinal':row['ordinal'],'record_start':row['start'],'record_end':row['end'],'record_hex':row['raw_hex'],
                               'flags':row['flags'],'link_flags':row['link_flags'],'city_fields':f,
                               'city_iso_offset':member['member_iso_offset']+section['offset']+20+f['offset'],
                               'main_global_id':row['global_block_id'],'main_offset':row['offset'],
                               'name':text['name'],'text_city':text['fields'].get('city'),'controls':controls})
            cases.append({'member':member['member'],'member_sha256':sha(raw),'section':section,'records':output})
    rows=[r for c in cases for r in c['records']]
    return {'analysis':'0.38','cohort':cohort,'algorithm_sha256':sha(Path(__file__).read_bytes()),'selection_sha256':manifest['selection_sha256'],
            'directory_sha256':sha(directory_raw),'vectors_sha256':sha(catalog_raw),'cases':cases,'name_witnesses':witnesses,
            'totals':{'records':len(rows),'city_field_bytes':sum(len(bytes.fromhex(r['city_fields']['raw_hex'])) for r in rows),
                      'patterns':dict(Counter(r['city_fields']['raw_hex'] for r in rows)),
                      'distinct_city_texts':len({r['text_city'] for r in rows if r['text_city'] is not None}),
                      'pattern_counterexamples':[{'member':c['member'],'ordinal':r['ordinal']} for c in cases for r in c['records'] if not r['city_fields']['matches_03ffff']],
                      'road_table_controls':dict(Counter(f"{key}:{m[key]}" for r in rows for m in r['controls']['main_road_tables'] for key in ('first_name','following_name','combined_name')))}}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('cohort',choices=('discovery','reserved'));p.add_argument('output',type=Path);a=p.parse_args()
    if a.output.exists():p.error('Output exists')
    if a.cohort=='reserved':
        freeze=json.loads(Path('work/poi-city-freeze-v38.json').read_text())
        for path,h in freeze['hashes'].items():
            if sha(Path(path).read_bytes())!=h:raise ValueError('Frozen input: '+path)
    result=run(a.cohort)
    with a.output.open('x') as out:json.dump(result,out,sort_keys=True)
    print(json.dumps({'cohort':a.cohort,'totals':result['totals'],'name_witnesses':len(result['name_witnesses'])}))
