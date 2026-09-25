"""v37 paired-width POI extensions and exact source descriptor targets.

Count is the number of references. Each control byte gives two width nibbles,
low first. Unknown controls/layouts stay explicit; no sorting or road inference.
"""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from poi_road_probe import records as local_records
from global_poi_probe import records as global_records, descriptor_inventory


def sha(raw):return hashlib.sha256(raw).hexdigest()


def parse(raw, *, fixed_widths=None, high_first=False):
    if len(raw)<4 or int.from_bytes(raw[:2],'big')!=len(raw):raise ValueError('Extension size')
    count=int.from_bytes(raw[2:4],'big');p=4;refs=[];controls=[]
    for i in range(0,count,2):
        if p>=len(raw):raise ValueError('Missing control')
        control_at=p;control=raw[p];p+=1
        controls.append({'offset':control_at,'value':control})
        if i+1==count and control&0xf0:raise ValueError('Unsupported unused nibble')
        for j in range(min(2,count-i)):
            nibble=(control>>(4*(1-j if high_first else j)))&15
            if nibble&8:raise ValueError('Unsupported control bit')
            pw,ow=fixed_widths or (1+(nibble&3),1+((nibble>>2)&1))
            if p+pw+ow>len(raw):raise ValueError('Reference overrun')
            refs.append({'ordinal':len(refs),'offset_in_extension':p,'control_offset':control_at,
                         'prefix':int.from_bytes(raw[p:p+pw],'big'),'prefix_width':pw,
                         'offset':int.from_bytes(raw[p+pw:p+pw+ow],'big'),'offset_width':ow,
                         'raw_hex':raw[p:p+pw+ow].hex()})
            p+=pw+ow
    if p!=len(raw):raise ValueError('Extension remainder')
    return {'count':count,'controls':controls,'references':refs}


def rebuild(parsed):
    refs=parsed['references'];out=bytearray(b'\0\0'+len(refs).to_bytes(2,'big'))
    if len(refs)!=parsed['count'] or len(parsed['controls'])!=(len(refs)+1)//2:raise ValueError('Inverse counts')
    for group,control in enumerate(parsed['controls']):
        if len(out)!=control['offset']:raise ValueError('Control address')
        out.append(control['value'])
        for r in refs[2*group:2*group+2]:
            if len(out)!=r['offset_in_extension']:raise ValueError('Reference address')
            out+=r['prefix'].to_bytes(r['prefix_width'],'big')+r['offset'].to_bytes(r['offset_width'],'big')
    out[:2]=len(out).to_bytes(2,'big')
    return bytes(out)


def run(cohort):
    root=Path('outputs/poi-extension-fixtures-v37');manifest=json.loads((root/'manifest.json').read_text())
    catalog_root=Path('outputs/global-poi-fixtures-v35');catalog_manifest=json.loads((catalog_root/'manifest.json').read_text())
    catalog_raw=(catalog_root/'vectors.json').read_bytes()
    if sha(catalog_raw)!=catalog_manifest['vectors_sha256'] or manifest['vendor_md5']!=catalog_manifest['vendor_md5']:raise ValueError('Catalogue/source identity')
    catalog=json.loads(catalog_raw);cache={};used={};cases=[]
    with Path(manifest['iso']).open('rb') as source:
        def target(gid,offset,copies=None):
            if gid==offset==0:return {'status':'zero_reference'}
            key=str(gid)
            if key not in catalog:return {'status':'unknown_global_id'}
            entry=catalog[key];used[key]=entry
            if key not in cache:
                copy=entry['copies'][0];source.seek(copy['iso_offset']);raw=source.read(copy['size'])
                if sha(raw)!=entry['sha256'] or int.from_bytes(raw[52:54],'big')!=gid:raise ValueError('Target source')
                cache[key]=descriptor_inventory(raw)
            field=cache[key].get(str(offset))
            if field is None:return {'status':'not_forward_descriptor','global_id':gid}
            physical=copies if copies is not None else entry['copies']
            return {'status':'exact_descriptor','global_id':gid,'descriptor':field,
                    'copies':[dict(c,target_iso_offset=c['iso_offset']+offset,target_member_offset=c['section_offset']+offset) for c in physical]}
        for member in manifest['members']:
            if member['cohort']!=cohort:continue
            raw=(root/(member['member']+'.bin')).read_bytes()
            if sha(raw)!=member['member_sha256']:raise ValueError('Fixture hash')
            global_mode=member['member'].endswith('.poi')
            section=next(s for s in member['sections'] if s['name']==('GLOBAL POIS' if global_mode else 'LOCAL POIS'))
            rows=(global_records if global_mode else local_records)(raw[section['offset']+20:section['offset']+section['size']])
            vectors=[s for s in member['sections'] if s['name']=='VEKTORBLOCK']
            extensions=[]
            for row in rows:
                ext=bytes.fromhex(row['extension_hex'])
                if not ext:continue
                at=row['end']-len(ext)
                entry={'poi_ordinal':row['ordinal'],'extension_offset':at,'extension_iso_offset':member['member_iso_offset']+section['offset']+20+at,
                       'raw_hex':ext.hex(),'main_prefix':row.get('block',row.get('global_block_id')),'main_offset':row['offset']}
                try:parsed=parse(ext)
                except ValueError as error:
                    entry.update(status='unsupported',error=str(error));extensions.append(entry);continue
                if rebuild(parsed)!=ext:raise ValueError('Extension inverse')
                entry.update(status='decoded',parsed=parsed)
                for r in parsed['references']:
                    if global_mode:r['target']=target(r['prefix'],r['offset'])
                    elif r['prefix']>=len(vectors):r['target']={'status':'unknown_local_block'}
                    else:
                        v=vectors[r['prefix']];gid=int.from_bytes(raw[v['offset']+52:v['offset']+54],'big')
                        copy={'member':member['member'],'member_iso_offset':member['member_iso_offset'],'section_offset':v['offset'],
                              'iso_offset':member['member_iso_offset']+v['offset'],'size':v['size']}
                        if copy not in catalog[str(gid)]['copies'] or sha(raw[v['offset']:v['offset']+v['size']])!=catalog[str(gid)]['sha256']:raise ValueError('Local vector identity')
                        r['target']=target(gid,r['offset'],[copy])
                # Counterfactual framing, never used to select the source target.
                controls={}
                for label,kwargs in [('fixed_widths',{'fixed_widths':(3 if global_mode and row.get('prefix_width')==3 else 2 if global_mode else 1,2)}),('high_nibble_first',{'high_first':True})]:
                    try:
                        control=parse(ext,**kwargs)
                        controls[label]='same_fields' if control=={**parsed,'references':[{k:v for k,v in r.items() if k!='target'} for r in parsed['references']]} else 'different_fields'
                    except ValueError as error:controls[label]=str(error)
                controls['count_as_control_items']='same_count' if parsed['count']==len(parsed['controls']) else 'wrong_count'
                entry['negative_controls']=controls
                extensions.append(entry)
            cases.append({'member':member['member'],'member_sha256':sha(raw),'global_references':global_mode,'records':len(rows),'section':section,'extensions':extensions})
    exts=[e for c in cases for e in c['extensions']];refs=[r for e in exts if e['status']=='decoded' for r in e['parsed']['references']]
    totals={'records':sum(c['records'] for c in cases),'extensions':len(exts),'extension_bytes':sum(len(bytes.fromhex(e['raw_hex'])) for e in exts),
            'statuses':dict(Counter(e['status'] for e in exts)),'references':len(refs),'targets':dict(Counter(r['target']['status'] for r in refs)),
            'controls':dict(Counter(f"{c['value']:02x}" for e in exts if e['status']=='decoded' for c in e['parsed']['controls'])),
            'widths':dict(Counter(f"{r['prefix_width']}+{r['offset_width']}" for r in refs)),
            'negative_controls':{key:dict(Counter(e['negative_controls'][key] for e in exts if e['status']=='decoded')) for key in ('fixed_widths','high_nibble_first','count_as_control_items')}}
    return {'analysis':'0.37','cohort':cohort,'algorithm_sha256':sha(Path(__file__).read_bytes()),'selection_sha256':manifest['selection_sha256'],
            'vectors_sha256':sha(catalog_raw),'cases':cases,'used_vectors':used,'descriptor_inventories':cache,'totals':totals}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('cohort',choices=('discovery','reserved'));p.add_argument('output',type=Path);a=p.parse_args()
    if a.output.exists():p.error('Output exists')
    if a.cohort=='reserved':
        freeze=json.loads(Path('work/poi-extension-freeze-v37.json').read_text())
        for path,h in freeze['hashes'].items():
            if sha(Path(path).read_bytes())!=h:raise ValueError('Frozen input: '+path)
    result=run(a.cohort)
    with a.output.open('x') as out:json.dump(result,out,sort_keys=True)
    print(json.dumps({'cohort':a.cohort,'totals':result['totals'],'target_blocks':len(result['used_vectors'])}))
