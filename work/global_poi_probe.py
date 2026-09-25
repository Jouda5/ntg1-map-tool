"""v35 global POI field widths and explicit global-vector-ID targets.

Reference policies preserve total byte length; source descriptor validation is
what discriminates their field splits. No nearest-road matching is performed.
"""
import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'webapp'))
from ntg.geometry import GeometryDecoder


def sha(raw):return hashlib.sha256(raw).hexdigest()


def records(b):
    def u(at,n=4):
        if at<0 or at+n>len(b):raise ValueError('Header bounds')
        return int.from_bytes(b[at:at+n],'big')
    if len(b)<1160 or u(0,2)!=9:raise ValueError('POI header')
    count,base,size,groups,index,index_size=u(4),u(56)-20,u(60),u(64),u(68)-20,u(72)
    if groups!=(count+15)//16 or index_size!=3*groups or min(base,index)<0 or base+size>len(b) or index+index_size>len(b):raise ValueError('POI regions')
    starts=[u(index+3*i,3) for i in range(groups)]+[size]
    if starts[0]!=0 or any(a>z for a,z in zip(starts,starts[1:])):raise ValueError('Record block order')
    rows=[]
    for group in range(groups):
        n=min(16,count-group*16);p=base+starts[group];end=base+starts[group+1]
        if p+n>end:raise ValueError('Category bounds')
        categories=b[p:p+n];p+=n
        def take(width,signed=False):
            nonlocal p
            if width<0 or p+width>end:raise ValueError('Record bounds')
            raw=b[p:p+width];p+=width
            return int.from_bytes(raw,'big',signed=signed)
        for j in range(n):
            start=p;flags,lf=take(1),take(1)
            dx,dy=take(1+(flags&3),True),take(1+((flags>>2)&3),True)
            z=take(1+((flags>>4)&1));extra=take(1) if flags&128 else None
            city=take(1+(lf&1));city_extra=take(2) if lf&2 else None
            link_at=p;pw=1+((lf>>2)&3);ow=1+((lf>>4)&1)
            prefix,offset=take(pw),take(ow);link=b[link_at:p]
            legacy_pw=((lf>>2)&3)+((lf>>4)&1)
            legacy_prefix=int.from_bytes(link[:legacy_pw],'big') if legacy_pw else None
            legacy_offset=int.from_bytes(link[legacy_pw:],'big')
            extension=b''
            if lf&128:
                ext_at=p;length=take(2)
                if length<4 or ext_at+length>end:raise ValueError('Extension bounds')
                p=ext_at+length;extension=b[ext_at:p]
            ref=76+10*((flags>>5)&3)
            rows.append({'ordinal':len(rows),'start':start,'end':p,'raw_hex':b[start:p].hex(),
                         'category':categories[j],'flags':flags,'link_flags':lf,'city':city,'city_extra':city_extra,
                         'z':z,'extra':extra,'x':int.from_bytes(b[ref:ref+4],'big',signed=True)+dx,
                         'y':int.from_bytes(b[ref+4:ref+8],'big',signed=True)+dy,
                         'link_start':link_at,'link_hex':link.hex(),'prefix_width':pw,'offset_width':ow,
                         'global_block_id':prefix,'offset':offset,'legacy_prefix':legacy_prefix,
                         'legacy_offset':legacy_offset,'extension_hex':extension.hex()})
        if p!=end:raise ValueError('Record remainder')
    return rows


def descriptor_inventory(raw):
    part=GeometryDecoder.block(raw[20:],0)
    descriptors={}
    for record in part.records:
        layout=GeometryDecoder.node_layout(record)
        for link in layout.links:
            if link.word&0xc000!=0xc000:continue
            offset=record.recordOffset+2*link.position
            point=part.points[record.pointIndex] if record.pointIndex is not None else None
            descriptors[str(offset)]={'offset':offset,'word':link.word,'owner_node_index':record.nodeIndex,
                                      'owner_xy':[point.x,point.y] if point else None}
    return descriptors


def run(cohort):
    root=Path('outputs/global-poi-fixtures-v35');manifest=json.loads((root/'manifest.json').read_text())
    catalog_raw=(root/'vectors.json').read_bytes()
    if sha(catalog_raw)!=manifest['vectors_sha256']:raise ValueError('Catalog hash')
    catalog=json.loads(catalog_raw);cache={};used={}
    with Path(manifest['iso']).open('rb') as source:
        def resolve(block,offset):
            if block is None:return {'status':'missing_prefix'}
            if block==offset==0:return {'status':'zero_reference'}
            entry=catalog.get(str(block))
            if entry is None:return {'status':'unknown_global_id'}
            if str(block) not in cache:
                copy=entry['copies'][0];source.seek(copy['iso_offset']);raw=source.read(copy['size'])
                if sha(raw)!=entry['sha256'] or int.from_bytes(raw[52:54],'big')!=block:raise ValueError('Target source changed')
                cache[str(block)]=descriptor_inventory(raw)
            descriptor=cache[str(block)].get(str(offset))
            used[str(block)]=entry
            if descriptor is None:return {'status':'not_forward_descriptor'}
            return {'status':'exact_descriptor','descriptor':descriptor,
                    'copies':[dict(c,target_iso_offset=c['iso_offset']+offset,
                                   target_member_offset=c['section_offset']+offset) for c in entry['copies']]}
        cases=[]
        for member in manifest['members']:
            if member['cohort']!=cohort:continue
            path=root/(member['member']+'.bin');raw=path.read_bytes()
            if sha(raw)!=member['member_sha256']:raise ValueError('POI fixture changed')
            s=next(s for s in member['sections'] if s['name']=='GLOBAL POIS')
            rows=records(raw[s['offset']+20:s['offset']+s['size']])
            for row in rows:
                row['source_iso_offset']=member['member_iso_offset']+s['offset']+20+row['start']
                row['link_iso_offset']=member['member_iso_offset']+s['offset']+20+row['link_start']
                row['candidate']=resolve(row['global_block_id'],row['offset'])
                row['legacy']=resolve(row['legacy_prefix'],row['legacy_offset'])
                # Retain source widths, including leading zero prefix bytes.
                if row['global_block_id'].to_bytes(row['prefix_width'],'big')+row['offset'].to_bytes(row['offset_width'],'big')!=bytes.fromhex(row['link_hex']):raise ValueError('Reference inverse')
            cases.append({'member':member['member'],'fixture_path':str(path),'member_sha256':sha(raw),'records':rows})
    rows=[r for c in cases for r in c['records']]
    return {'analysis':'0.35','cohort':cohort,'algorithm_sha256':sha(Path(__file__).read_bytes()),
            'selection_sha256':manifest['selection_sha256'],'vectors_sha256':manifest['vectors_sha256'],
            'cases':cases,'used_vectors':used,'descriptor_inventories':cache,
            'totals':{'records':len(rows),'reference_bytes':sum(len(bytes.fromhex(r['link_hex'])) for r in rows),
                      'candidate':dict(Counter(r['candidate']['status'] for r in rows)),
                      'legacy':dict(Counter(r['legacy']['status'] for r in rows)),
                      'widths':dict(Counter(f"{r['prefix_width']}+{r['offset_width']}" for r in rows))}}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cohort',choices=('discovery','reserved'));parser.add_argument('output',type=Path);a=parser.parse_args()
    if a.output.exists():parser.error('Output exists')
    if a.cohort=='reserved':
        freeze=json.loads(Path('work/global-poi-freeze-v35.json').read_text())
        for path,digest in freeze['hashes'].items():
            if sha(Path(path).read_bytes())!=digest:raise ValueError('Frozen input changed: '+path)
    result=run(a.cohort)
    with a.output.open('x') as out:json.dump(result,out,sort_keys=True)
    print(json.dumps({'cohort':a.cohort,'totals':result['totals'],'target_blocks':len(result['used_vectors'])}))
