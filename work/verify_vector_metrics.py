"""Independent header-byte and exhaustive coefficient-interval checks, v26."""
import collections
import hashlib
import json
import math
import struct
from fractions import Fraction as F
from pathlib import Path


def measure(points,scale,headings=True):
    lens=[];hs=[]
    for p,q in zip(points,points[1:]):
        v=abs(q[0]-p[0])*scale+F(1,2)
        x=(v.numerator//v.denominator)*(-1 if q[0]<p[0] else 1);y=q[1]-p[1]
        n=x*x+y*y;root=math.isqrt(n)
        lens.append(root+(n-root*root>root))
        if headings:hs.append(None if x==y==0 else math.floor(math.degrees(math.atan2(x,y))%360+.5)%360)
    length=sum(lens[1:-1])
    if not headings or None in hs:return length,None
    return length,sum(min(abs(a-b),360-abs(a-b)) for a,b in zip(hs,hs[1:]))


def intervals(points,low,high):
    events={low,high}
    for dx in {abs(b[0]-a[0]) for a,b in zip(points,points[1:])}-{0}:
        # Independent direct range enumeration, not the searcher's threshold solver.
        first=max(0,math.floor(dx*low-F(1,2)))
        last=math.ceil(dx*high-F(1,2))
        for k in range(first,last+1):
            event=F(2*k+1,2*dx)
            if low<event<high:events.add(event)
    es=sorted(events)
    return list(zip(es,es[1:]))


def main():
    paths=['header-metric-v26.json','vector-metric-validation-v26.json','coefficient-constraints-v26.json',
           'coefficient-context-v26.json','integer-geometry-validation-v25.json']
    blobs={p:Path('outputs',p).read_bytes() for p in paths};h,s,c,context,source=[json.loads(blobs[p]) for p in paths]
    assert all(d['iso']==h['iso'] and d['verified_manifest_files']==9 for d in (s,c,context,source))
    for p,d in [('integer-geometry-validation-v25.json',c),('vector-header-inventory-v13.json',h)]:
        assert hashlib.sha256(Path('outputs',p).read_bytes()).hexdigest()==d['input_sha256']
    for p,digest in context['input_sha256'].items():assert hashlib.sha256(Path('outputs',p).read_bytes()).hexdigest()==digest
    checks={(r['member'],r['section_offset']):r for r in s['checks']};minimum_margin=1.;odd_midpoint_failures=0
    assert len(checks)==len(h['blocks'])==s['blocks']==59886
    with open(h['iso'],'rb') as handle:
        for r in h['blocks']:
            handle.seek(r['iso_offset']);b=handle.read(76)
            assert b==bytes.fromhex(r['header_hex'])
            assert hashlib.sha256(b).hexdigest()==r['header_sha256']==checks[r['member'],r['offset']]['header_sha256']
            low,high=struct.unpack_from('>i',b,28)[0],struct.unpack_from('>i',b,36)[0]
            middle=(low+high)//2
            value=(32768/(72000*9e-6))*math.cos(math.pi*middle*9e-6/180)
            expected=math.floor(value)
            assert expected==struct.unpack_from('>H',b,22)[0]==r['scale_word']==checks[r['member'],r['offset']]['scale_word']
            assert middle==checks[r['member'],r['offset']]['midpoint_y']
            assert expected.to_bytes(2,'big')==b[22:24]
            minimum_margin=min(minimum_margin,value-expected,expected+1-value)
            odd_midpoint_failures+=math.floor((32768/(72000*9e-6))*math.cos(math.pi*(low+high)/2*9e-6/180))!=expected
    assert odd_midpoint_failures==76
    raw={(r['member'],r['source'],r['target']):r for r in source['records']}
    counts=collections.Counter();computed={}
    for row in c['records']:
        key=row['member'],row['source'],row['target'];r=raw[key];p=r['points'];l=r['prefix'][2];ar=r['angular_range'];claim=row['constraint']
        assert row['source_length']==l and row['source_angular']==ar
        counts['physical_paths']+=1
        if claim['length_interval'] is None:
            # Explicitly visit every component event for all 554 empty-length claims.
            for a,b in intervals(p,F(0),F(2)):
                assert measure(p,(a+b)/2,False)[0]!=l
            counts['empty_lengths_checked']+=1;computed[key]=[];continue
        low,high=[F(*v) for v in claim['length_interval']]
        assert F(0)<=low<high<=F(2)
        assert measure(p,low,False)[0]==l
        dmax=max(abs(b[0]-a[0]) for a,b in zip(p,p[1:]))
        epsilon=F(1,8*max(1,dmax)**2)
        if low>0:assert measure(p,low-epsilon,False)[0]<l
        if high<2:assert measure(p,high,False)[0]>l
        assert measure(p,high-epsilon,False)[0]==l
        valid=[];segments=intervals(p,low,high)
        assert len(segments)==claim['states']
        for a,b in segments:
            length,angular=measure(p,(a+b)/2)
            assert length==l
            if angular is not None and ar[0]<=angular<=ar[1]:
                if valid and valid[-1][1]==a:valid[-1]=(valid[-1][0],b)
                else:valid.append((a,b))
        asserted=[(F(*a),F(*b)) for a,b in claim['joint_intervals']]
        assert valid==asserted
        counts['length_feasible']+=1;counts['joint_feasible']+=bool(valid);counts['tested_integer_states']+=len(segments)
        computed[key]=valid
        if counts['physical_paths']%8000==0:print('Verified coefficient intervals',counts['physical_paths'],flush=True)
    for k in ('physical_paths','length_feasible','joint_feasible','tested_integer_states'):assert counts[k]==c['counts'][k]
    assert len(computed)==67974 and counts['empty_lengths_checked']==554
    for pair in context['disjoint_feasible_pairs']:
        a,b=pair['paths'];first=computed[a['member'],a['source'],a['target']];second=computed[b['member'],b['source'],b['target']]
        assert first and second and all(max(x,u)>=min(y,v) for x,y in first for u,v in second)
    assert len(context['disjoint_feasible_pairs'])==890
    out=dict(iso=h['iso'],verified_manifest_files=9,input_sha256={p:hashlib.sha256(b).hexdigest() for p,b in blobs.items()},
             raw_headers_checked=59886,reconstructed_bytes=119772,midpoint_order_counterexamples=odd_midpoint_failures,
             smallest_coefficient_distance_to_integer=minimum_margin,coefficient_checks=counts,disjoint_same_block_pairs_checked=890,
             limitations='Independent source byte reads, scale regeneration, integer square-root rounding, north bearings and full event sweeps. Exact rational vector breakpoints; host floating atan2/cos are checked away from observed header integer boundaries. Coefficient constraints retain the stated constant-scale pipeline and domain.')
    Path('outputs/vector-metric-verification-v26.json').write_text(json.dumps(out,indent=2)+'\n')
    print('PASS: 59886 raw headers, 119772 regenerated bytes,',dict(counts),'and 890 disjoint same-block pairs')


if __name__=='__main__':main()
