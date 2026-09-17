"""Independent Python verification of the frozen Swift candidate and witnesses."""
import collections
import hashlib
import json
import math
from pathlib import Path


def independent(points):
    lengths=[];bearings=[]
    for p,q in zip(points,points[1:]):
        # Normalise angular X units to the native Y unit, rather than using a
        # circumference/metres constant. Bearing is measured clockwise from N.
        magnitude=abs(q[0]-p[0])*math.cos((p[1]+q[1])*math.pi*9e-6/360)/(72000*9e-6)
        east=math.floor(magnitude+.5)*(1 if q[0]>=p[0] else -1)
        north=math.floor(abs(q[1]-p[1])+.5)*(1 if q[1]>=p[1] else -1)
        if east==north==0:return None
        n=east*east+north*north;root=math.isqrt(n)
        lengths.append(root if 4*n<(2*root+1)**2 else root+1)
        bearings.append(math.floor((math.degrees(math.atan2(east,north)) % 360)+.5) % 360)
    turns=[]
    for a,b in zip(bearings,bearings[1:]):
        delta=abs(a-b);turns.append(min(delta,360-delta))
    return sum(lengths[1:-1]),sum(turns)


def main():
    b=Path('outputs/integer-geometry-validation-v25.json').read_bytes();d=json.loads(b)
    selection=Path('work/integer-geometry-selection-v25.json').read_bytes();choice=json.loads(selection)
    assert hashlib.sha256(selection).hexdigest()==d['selection_sha256'] and d['verified_manifest_files']==9
    for p,h in choice['input_sha256'].items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
    old=Path('work/integer-cost-selection-v24.json').read_bytes();assert hashlib.sha256(old).hexdigest()==choice['previous_selection_sha256']
    catalog=Path('outputs/junction-pair-catalog-v23.json').read_bytes();assert hashlib.sha256(catalog).hexdigest()==choice['catalog_sha256']
    names=sorted(n for n in json.loads(catalog)['members'] if n.endswith('_1.xac'))
    fresh=set(choice['fresh_members'])
    assert [n for i,n in enumerate(names) if i%61==23 and n not in set(choice['excluded_members'])]==choice['fresh_members']
    totals=collections.Counter();fresh_source=collections.Counter()
    for m in d['members']:
        totals.update(m['counts'])
        if m['cohort']=='fresh':fresh_source.update(m['counts'])
    assert dict(totals)==d['counts']
    checked=collections.defaultdict(collections.Counter);errors=collections.defaultdict(collections.Counter)
    rows={};failures=[]
    for r in d['records']:
        key=(r['member'],r['source'],r['target']);assert key not in rows;rows[key]=r
        assert len(r['points'])==r['interior_links']+3 and len(r['descriptors'])+1==len(r['points'])
        assert r['prefix'][2]<4096 and r['prefix'][0]&7==7
        word=r['prefix'][1];step=4**(word>>12);cost=(word&4095)*step;base=r['weight']*r['prefix'][2];factor=r['factor']
        lo=max(0,-((base-cost)//factor));hi=(cost+step-1-base)//factor
        assert [lo,hi]==r['angular_range'] and lo<=hi
        pred=independent(r['points']);cohort='fresh' if r['member'] in fresh else 'regression';c=checked[cohort];c['eligible']+=1
        if pred is None:
            assert 'unsupported' in r;c['zero_heading_unsupported']+=1;continue
        l,a=pred
        assert l==r['predicted_length'] and a==r['predicted_angular']
        lm=l==r['prefix'][2];am=lo<=a<=hi
        assert r['joint_match']==(lm and am)
        c['length_matches']+=lm;c['angle_matches']+=am;c['joint_matches']+=lm and am
        if lm and am:assert ((word>>12)<<12)|((r['weight']*l+factor*a)//step)==word
        else:failures.append(dict(member=r['member'],source=r['source'],target=r['target'],cohort=cohort,
                                  target_length=r['prefix'][2],length=l,target_angular=[lo,hi],angular=a))
        if cohort=='fresh':
            errors['length_delta'][str(l-r['prefix'][2])]+=1
            errors['angular_interval_delta'][str(a-lo if a<lo else a-hi if a>hi else 0)]+=1
    for k in ('eligible','length_matches','angle_matches','joint_matches'):
        assert checked['fresh'][k]==fresh_source[k]
        assert sum(c[k] for c in checked.values())==totals[k]

    # Source-addressed short controls: check the exported chain plus both
    # boundary nodes against raw record bytes and backlinks in the read-only ISO.
    raw_bytes=Path('outputs/geometry-input-fixtures-v24.json').read_bytes();raw=json.loads(raw_bytes)
    native_bytes=Path('outputs/native-precision-v25.json').read_bytes();native=json.loads(native_bytes)
    assert native['iso']==raw['iso']==d['iso']
    short={(r['member'],r['source'],r['target']):r for r in native['cases']}
    byte_nodes=set();found_short=set()
    with open(d['iso'],'rb') as handle:
        for m in raw['members']:
            nodes={n['point_index']:n for n in m['nodes']};edges={e['recordOffset']:e for e in m['edges']}
            for c in m['cases']:
                req=c['request'];key=m['member'],req['source'],req['target']
                if key not in short:continue
                found_short.add(key)
                r=short[key];ids=c['node_indices']
                def other(e,n):
                    assert n in (e['from'],e['to'])
                    return e['to'] if e['from']==n else e['from']
                ids=[other(edges[req['source']],ids[0])]+ids+[other(edges[req['target']],ids[-1])]
                points=[[nodes[i]['point']['x'],nodes[i]['point']['y']] for i in ids]
                assert points==r['points']==rows[key]['points'] and req['prefix']==r['prefix']==rows[key]['prefix']
                for i in ids:
                    node=nodes[i];identity=m['member'],node['record']['recordOffset']
                    if identity in byte_nodes:continue
                    byte_nodes.add(identity);words=node['record']['words']+[node['backlink_word']]
                    handle.seek(node['iso_byte_offset']);assert handle.read(2*len(words))==b''.join(w.to_bytes(2,'big') for w in words)
                trial=r['trial'];assert trial['feasible_on_grid']
                assert [[math.floor(v+.5) for v in p] for p in trial['witness']]==points
                assert all(abs(v-w)<=.49000001 for p,q in zip(points,trial['witness']) for v,w in zip(p,q))
                l,a=independent(trial['witness'])
                assert l==r['prefix'][2] and r['angular_range'][0]<=a<=r['angular_range'][1]
    assert len(byte_nodes)>0 and len(short)==10 and found_short==set(short)
    summary=dict(iso=d['iso'],verified_manifest_files=9,input_sha256=hashlib.sha256(b).hexdigest(),
                 raw_fixture_sha256=hashlib.sha256(raw_bytes).hexdigest(),native_witness_sha256=hashlib.sha256(native_bytes).hexdigest(),
                 source_node_records_rechecked=len(byte_nodes),witnesses_checked=len(short),
                 fresh_source_counts=fresh_source,geometry_counts=checked,fresh_error_histograms=errors,
                 limitations='Independent integer norm, north-bearing arithmetic and packing checks for all exported eligible rows. Ten target-conditioned subcell witnesses resnap to raw-source coordinates; they do not establish vendor pre-storage precision. This partial candidate remains falsified by all retained source mismatches.')
    Path('outputs/integer-geometry-verification-v25.json').write_text(json.dumps(summary,indent=2)+'\n')
    Path('outputs/integer-geometry-failures-v25.json').write_text(json.dumps(dict(input_sha256=summary['input_sha256'],records=failures),separators=(',',':'))+'\n')
    print('PASS:',len(rows),'independent geometry predictions;',len(byte_nodes),'source records; 10 resnapping joint witnesses;',dict(checked['fresh']))


if __name__=='__main__':main()
