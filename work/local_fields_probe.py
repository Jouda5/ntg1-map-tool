"""Compare opaque local fields with reciprocal records; retain counterexamples."""
import bisect, collections, json
from pathlib import Path
from local_tail_probe import parse_tail

def main():
    doc=json.load(open('outputs/reference-context-fixtures-v11.json'))
    if doc['verified_manifest_files'] != 9: raise ValueError('Unverified fixtures')
    counts=collections.Counter(); hist=collections.defaultdict(collections.Counter); examples=collections.defaultdict(list)
    samples=[]
    for f in doc['fixtures']:
        edges={e['recordOffset']:e for e in f['lower']['edges']}; points=f['lower']['points']; pairs=collections.defaultdict(list)
        for d,e in edges.items():
            if not e['attributeContext']['localMode']: continue
            for r in parse_tail(e['attributeContext']['localTail']):
                b=r['block'] if r['block'] is not None else bisect.bisect_right(f['block_offsets'],d)-1
                r['destination']=f['block_offsets'][b]+(r['target']&~1)
                pairs[d,r['destination']].append(r)
        for (d,t),rows in pairs.items():
            for r in rows:
                wide=bool(r['extra']);kind='wide' if wide else 'short';h=r['header']&0x1fff
                rev=[s for s in pairs[t,d] if bool(s['extra'])==wide]
                source=1-(rev[0]['target']&1) if wide else (h>>5)&1
                target=1-(r['target']&1)
                rev=[s for s in rev if (1-(s['target']&1))==source and (wide or ((s['header']>>5)&1)==target)]
                hist[kind+'/header'][hex(h)]+=1
                for shift in range(0,13): hist[kind+f'/bit{shift}'][(h>>shift)&1]+=1
                for i,v in enumerate(r['extra']): hist[f'wide/prefix{i}/exponent'][v>>12]+=1
                if len(rev)!=1: counts[kind+'/multiple']+=1;continue
                s=rev[0];g=s['header']&0x1fff; counts[kind+'/unique']+=1
                def sample():
                    return {'member':f['member'],'source':d,'target':t,'ends':[source,target],'header':h,'reverse_header':g,'prefix':r['extra'],'reverse_prefix':s['extra'],'source_points':[points[edges[d][end]] for end in ('from','to')],'target_points':[points[edges[t][end]] for end in ('from','to')]}
                # Candidate two-bit control field transpose between directions.
                swapped=(h&~0xcc0)|((h&0xc0)<<4)|((h&0xc00)>>4)
                delta=(swapped^g)&~0x20
                hist[kind+'/transpose_residual'][hex(delta)]+=1
                if delta and len(examples[kind+'/transpose_failure'])<20:examples[kind+'/transpose_failure'].append(sample())
                if wide:
                    mask=sum(1<<i for i,(a,b) in enumerate(zip(r['extra'],s['extra'])) if a!=b)
                    hist['wide/prefix_difference_mask'][mask]+=1
                    for i,(a,b) in enumerate(zip(r['extra'],s['extra'])):
                        hist[f'wide/prefix{i}/delta'][b-a]+=1
                    if mask and len(examples['wide/asymmetric'])<30:examples['wide/asymmetric'].append(sample())
                    if len(samples)<3000:samples.append(sample())
        print(f['member'],flush=True)
    report={'iso':doc['iso'],'verified_manifest_files':9,'counts':counts,'histograms':{k:dict(v.most_common()) for k,v in hist.items()},'examples':examples,'wide_samples':samples}
    Path('outputs/local-fields-probe-v16.json').write_text(json.dumps(report,indent=2)+'\n')
    print(dict(counts))
    for k,v in hist.items():
        if '/bit' not in k and '/delta' not in k: print(k,v.most_common(20))
    print('ASYMMETRIC',json.dumps(examples['wide/asymmetric'][:4],indent=2))
if __name__=='__main__':main()
