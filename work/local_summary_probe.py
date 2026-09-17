"""Build reproducible topology-forced local summary fixtures, retaining raw attributes."""
import bisect, collections, json
from pathlib import Path
from local_tail_probe import parse_tail
from local_path_probe import length

def main():
    doc=json.load(open('outputs/reference-context-fixtures-v11.json'))
    if doc['verified_manifest_files']!=9:raise ValueError('Unverified fixture source')
    records=[];counts=collections.Counter()
    for f in doc['fixtures']:
        edges={e['recordOffset']:e for e in f['lower']['edges']};points=f['lower']['points'];inc=collections.defaultdict(list);pairs=collections.defaultdict(list)
        for d,e in edges.items():
            inc[e['from']].append((d,e['to']));inc[e['to']].append((d,e['from']))
            if e['attributeContext']['localMode']:
                for r in parse_tail(e['attributeContext']['localTail']):
                    b=r['block'] if r['block'] is not None else bisect.bisect_right(f['block_offsets'],d)-1
                    pairs[d,f['block_offsets'][b]+(r['target']&~1)].append(r)
        def edge_fields(d):
            e=edges[d]
            return {'descriptor':d,'attribute':e['attributeDecoding']['expandedDictionaryWord'],'payload':e['payloadWords'],'context':e['attributeContext'],'chord_m':length(points[e['from']],points[e['to']])}
        for (d,t),rows in pairs.items():
            for r in rows:
                if not r['extra']:continue
                reverse=[s for s in pairs[t,d] if s['extra']]
                sourceends={1-(s['target']&1) for s in reverse}
                if len(sourceends)!=1:raise ValueError('Ambiguous source end')
                sourceend=next(iter(sourceends));targetend=1-(r['target']&1)
                reverse=[s for s in reverse if 1-(s['target']&1)==sourceend]
                if len(reverse)!=1:raise ValueError('Ambiguous wide reciprocal')
                start=edges[d]['to' if sourceend else 'from'];end=edges[t]['to' if targetend else 'from'];node=start;prev=d;path=[];seen={start}
                while node!=end:
                    options=[(a,n) for a,n in inc[node] if a!=prev]
                    if len(options)!=1:break
                    a,n=options[0]
                    if a==t or n in seen:break
                    path.append(dict(edge_fields(a),forward=edges[a]['from']==node));seen.add(n);prev=a;node=n
                if node!=end:counts['unresolved']+=1;continue
                counts['forced']+=1
                records.append({'member':f['member'],'source':d,'target':t,'source_end':sourceend,'target_end':targetend,'prefix':r['extra'],'reverse_prefix':reverse[0]['extra'],'source_fields':edge_fields(d),'target_fields':edge_fields(t),'path':path})
        print(f['member'],dict(counts),flush=True)
    result={'iso':doc['iso'],'verified_manifest_files':9,'counts':counts,'records':records}
    Path('outputs/local-summary-fixtures-v17.json').write_text(json.dumps(result,separators=(',',':'))+'\n')
    print(json.dumps(records[:2],indent=2))
if __name__=='__main__':main()
