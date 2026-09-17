"""Combine coefficient constraints with verified physical block membership."""
import collections
import hashlib
import json
from fractions import Fraction
from pathlib import Path
from coefficient_constraints import intersect,encode


def main():
    names=['coefficient-constraints-v26.json','header-metric-geometry-v26.json','header-metric-v26.json']
    blobs={name:Path('outputs',name).read_bytes() for name in names};docs={name:json.loads(b) for name,b in blobs.items()}
    c,g,h=[docs[name] for name in names]
    assert c['iso']==g['iso']==h['iso'] and all(d['verified_manifest_files']==9 for d in (c,g,h))
    contexts={(r['member'],r['source'],r['target']):r for r in g['records']}
    headers={(r['member'],r['offset']):r for r in h['blocks']}
    counts=collections.Counter();groups=collections.defaultdict(list);reject=[]
    for r in c['records']:
        raw=contexts[r['member'],r['source'],r['target']];bs=set(raw['block_offsets'])
        if len(bs)!=1:counts['multiple_block_paths']+=1;continue
        offset=next(iter(bs));key=r['member'],offset;groups[key].append(r)
        counts['same_block_paths']+=1
        counts['same_block_length_unreachable']+=r['constraint']['length_interval'] is None
        counts['same_block_joint_unreachable']+=not r['constraint']['joint_intervals']
        coefficient=Fraction(headers[key]['scale_word'],32768)
        ok=any(Fraction(*low)<=coefficient<Fraction(*high) for low,high in r['constraint']['joint_intervals'])
        counts['same_block_stored_coefficient_joint_matches']+=ok
        pred=raw['predictions']['owner/delta/16384']
        assert ok==(pred[0]==raw['target_length'] and pred[1] is not None and raw['target_angular'][0]<=pred[1]<=raw['target_angular'][1])
        if not r['constraint']['joint_intervals']:reject.append(dict(r,block_offset=offset,scale_word=headers[key]['scale_word']))
    summaries=[];pair_conflicts=[]
    for (name,offset),rows in groups.items():
        common=[(Fraction(0),Fraction(2))]
        individually=[]
        for r in rows:
            v=[(Fraction(*a),Fraction(*b)) for a,b in r['constraint']['joint_intervals']]
            common=intersect(common,v)
            if v:individually.append((r,v))
        pair=None
        # A two-path contradiction with individually feasible paths is more
        # informative than a tile intersection already killed by one bad path.
        for i,(r,a) in enumerate(individually):
            for s,b in individually[i+1:]:
                if not intersect(a,b):pair=[r,s];break
            if pair:break
        if pair:pair_conflicts.append(dict(member=name,block_offset=offset,paths=pair))
        summaries.append(dict(member=name,block_offset=offset,paths=len(rows),scale_word=headers[name,offset]['scale_word'],
                              joint_intersection=encode(common),has_disjoint_feasible_pair=pair is not None))
    counts['blocks_with_paths']=len(groups);counts['blocks_with_nonempty_intersection']=sum(bool(r['joint_intersection']) for r in summaries)
    counts['blocks_with_disjoint_feasible_pair']=len(pair_conflicts)
    out=dict(iso=c['iso'],verified_manifest_files=9,input_sha256={n:hashlib.sha256(b).hexdigest() for n,b in blobs.items()},
             counts=counts,blocks=summaries,same_block_impossible_paths=reject,disjoint_feasible_pairs=pair_conflicts,
             limitations='Reused v25 data. Same-block means both boundary and every interior forward descriptor share one physical block. Empty rational intervals reject a uniform coefficient under the specified integer-vector/norm/heading rules; they do not reject other rounding, varying original geometry or unknown cost inputs.')
    Path('outputs/coefficient-context-v26.json').write_text(json.dumps(out,separators=(',',':'))+'\n')
    print('CONTEXT',dict(counts))


if __name__=='__main__':main()
