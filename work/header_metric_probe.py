"""v26 read-only inventory of the newly identified vector-header scale word."""
import bisect
import collections
import hashlib
import json
import math
import struct
from pathlib import Path
from coefficient_constraints import nearest_norm


def predict(points,headers,mode='owner',origin='delta',bias=16384):
    if mode=='source':headers=[headers[0]]*len(headers)
    elif mode=='target':headers=[headers[-1]]*len(headers)
    elif mode=='first_interior':headers=[headers[1]]*len(headers)
    elif mode!='owner':raise ValueError('Unknown block selector')
    vs=[]
    for a,b,h in zip(points,points[1:],headers):
        scale=h['scale_word']
        if origin=='delta':
            dx=b[0]-a[0];x=((abs(dx)*scale+bias)//32768)*(-1 if dx<0 else 1)
        else:
            base={'absolute':0,'reference':h['reference'][0],'minimum':h['bounds'][0],'encoded':h['reference'][0]-16384}[origin]
            x=((b[0]-base)*scale+bias)//32768-((a[0]-base)*scale+bias)//32768
        vs.append((x,b[1]-a[1]))
    length=sum(nearest_norm(x,y) for x,y in vs[1:-1])
    if any(x==y==0 for x,y in vs):return length,None
    hs=[math.floor(math.degrees(math.atan2(y,x)) % 360+.5) % 360 for x,y in vs]
    return length,sum(min((b-a)%360,(a-b)%360) for a,b in zip(hs,hs[1:]))


def main():
    data=Path('outputs/vector-header-inventory-v13.json').read_bytes();inventory=json.loads(data)
    assert inventory['verified_manifest_files']==9 and not inventory['errors']
    rows=[];counts=collections.Counter();errors=collections.defaultdict(collections.Counter);lookup={};ranges={};members=[]
    with open(inventory['iso'],'rb') as f:
        for m in inventory['members']:
            f.seek(m['member_offset']);tile=f.read(m['header_size'])
            assert tile[:10]==b'XAC HEADER'
            members.append(dict(member=m['member'],member_offset=m['member_offset'],header_hex=tile.hex(),header_sha256=hashlib.sha256(tile).hexdigest()))
            records=[]
            for block in m['blocks']:
                at=m['member_offset']+block['offset'];f.seek(at);b=f.read(76)
                assert b[:11]==b'VEKTORBLOCK' and struct.unpack_from('>H',b,20)[0]==3
                assert struct.unpack_from('>I',b,16)[0]+20==block['size']
                bounds=list(struct.unpack_from('>4i',b,24));ref=list(struct.unpack_from('>2i',b,40));word=struct.unpack_from('>H',b,22)[0]
                assert bounds==block['bounds'] and struct.unpack_from('>H',b,52)[0]==block['global_id']
                midpoint=(bounds[1]+bounds[3])/2
                ys={'midpoint':midpoint,'floor_midpoint':math.floor(midpoint),'nearest_midpoint':math.floor(midpoint+.5),'reference_y':ref[1]}
                values={k:32768*(125/81)*math.cos(math.radians(y*9e-6)) for k,y in ys.items()}
                for label,value in values.items():
                    counts[label+'_floor_matches']+=word==math.floor(value)
                    counts[label+'_nearest_matches']+=word==math.floor(value+.5)
                    errors[label][str(word-math.floor(value))]+=1
                counts['blocks']+=1
                row=dict(member=m['member'],offset=block['offset'],size=block['size'],iso_offset=at,global_id=block['global_id'],
                         bounds=bounds,reference=ref,scale_word=word,predictions=values,header_hex=b.hex(),header_sha256=hashlib.sha256(b).hexdigest())
                rows.append(row);records.append(row)
            lookup[m['member']]=records;ranges[m['member']]=[r['offset'] for r in records]
    assert len(rows)==inventory['validated_blocks']
    report=dict(iso=inventory['iso'],verified_manifest_files=9,input_sha256=hashlib.sha256(data).hexdigest(),counts=counts,
                floor_error_histograms=errors,members=members,blocks=rows,
                limitations='Read-only raw-header inventory against the previously verified whole-disc catalog. Candidate u16 at section+22 / payload+2 is Q15 horizontal scale from block latitude midpoint. Formula controls retained; source trigonometric arithmetic and use in link quantities require separate validation.')
    Path('outputs/header-metric-v26.json').write_text(json.dumps(report,separators=(',',':'))+'\n')
    print('HEADER COUNTS',dict(counts),flush=True)
    source=Path('outputs/integer-geometry-validation-v25.json').read_bytes();d=json.loads(source)
    assert d['iso']==inventory['iso'] and d['verified_manifest_files']==9
    models=[(mode,'delta',16384) for mode in ('owner','source','target','first_interior')]
    models += [('owner',origin,bias) for origin in ('delta','absolute','reference','minimum','encoded') for bias in (0,16384) if (origin,bias)!=('delta',16384)]
    statistics=collections.defaultdict(collections.Counter);records=[];same_block=collections.Counter()
    for r in d['records']:
        hs=[]
        for desc in r['descriptors']:
            bl=lookup[r['member']][bisect.bisect_right(ranges[r['member']],desc)-1]
            assert bl['offset']<=desc<bl['offset']+bl['size'];hs.append(bl)
        label='same_block' if len({h['offset'] for h in hs})==1 else 'multiple_blocks'
        same_block[label]+=1;preds={}
        for mode,origin,bias in models:
            name='/'.join(map(str,(mode,origin,bias)));l,a=predict(r['points'],hs,mode,origin,bias)
            lm=l==r['prefix'][2];am=a is not None and r['angular_range'][0]<=a<=r['angular_range'][1]
            c=statistics[name];c['records']+=1;c['length_matches']+=lm;c['angle_matches']+=am;c['joint_matches']+=lm and am;c['unsupported']+=a is None
            c[label+'_joint_matches']+=lm and am
            preds[name]=[l,a]
        records.append(dict(member=r['member'],source=r['source'],target=r['target'],block_offsets=[h['offset'] for h in hs],
                            target_length=r['prefix'][2],target_angular=r['angular_range'],predictions=preds))
    out=dict(iso=d['iso'],verified_manifest_files=9,input_sha256=hashlib.sha256(source).hexdigest(),
             header_report_sha256=hashlib.sha256(Path('outputs/header-metric-v26.json').read_bytes()).hexdigest(),
             statistics=statistics,block_membership=same_block,records=records,
             limitations='Adaptive v26 screen on reused v25 members. Source header words supply scales; owner means the block holding each forward descriptor regardless of walk direction. Alternative block selectors and coordinate origins are controls, not established semantics. All predictions retained.')
    Path('outputs/header-metric-geometry-v26.json').write_text(json.dumps(out,separators=(',',':'))+'\n')
    print('GEOMETRY',dict(statistics),flush=True)


if __name__=='__main__':main()
