"""Test endpoint tags and ordering against reciprocal records and graph nodes."""
import bisect
import collections
import json
from pathlib import Path
from local_tail_probe import parse_tail


def main():
    doc=json.load(open('outputs/reference-context-fixtures-v11.json'))
    if doc['verified_manifest_files'] != 9:
        raise ValueError('Incomplete source verification')
    counts=collections.Counter(); examples=[]; group_shapes=collections.Counter()
    for f in doc['fixtures']:
        edges={e['recordOffset']:e for e in f['lower']['edges']}
        pairs=collections.defaultdict(list); tails={}
        for d,e in edges.items():
            mode=e['attributeContext']['localMode']
            if not mode:continue
            rows=parse_tail(e['attributeContext']['localTail'])
            for r in rows:
                b=r['block'] if r['block'] is not None else bisect.bisect_right(f['block_offsets'],d)-1
                r['destination']=f['block_offsets'][b]+(r['target']&~1)
                pairs[d,r['destination']].append(r)
            tails[d]=rows
        for d,rows in tails.items():
            e=edges[d]; mode=e['attributeContext']['localMode']; choices=[]
            for r in rows:
                t=edges[r['destination']]; kind='wide' if r['extra'] else 'short'
                reverse=pairs[r['destination'],d]
                sides={1-(s['target']&1) for s in reverse if bool(s['extra'])==bool(r['extra'])}
                if not r['extra']:
                    source_side=(r['header']>>5)&1
                    counts['short']+=1
                    counts['short_mode_allows_source']+=bool(mode & (1<<source_side))
                    counts['short_reciprocal_matches_endpoints']+=any(((s['header']>>5)&1)==1-(r['target']&1) and (s['target']&1)==1-source_side for s in reverse if not s['extra'])
                    shared={e['from'],e['to']} & {t['from'],t['to']}
                    if shared:
                        counts['short_pair_shares_node']+=1
                        counts['short_selected_endpoints_equal']+=e['to' if source_side else 'from']==t['from' if r['target']&1 else 'to']
                    choices.append({source_side})
                else:
                    counts['wide']+=1
                    counts['wide_reverse_source_side_unique']+=len(sides)==1
                    counts['wide_reverse_source_side_mode_compatible']+=any(mode&(1<<s) for s in sides)
                    choices.append(sides)
            # Two endpoint groups in a fixed 1->0 ordering; no empty group
            # when its mode bit is present. Test every possible split exactly.
            orderings=[]
            for split in range(len(rows)+1):
                assigned=[1]*split+[0]*(len(rows)-split)
                mask=sum(1<<s for s in set(assigned))
                if mask==mode and all(s in opts for s,opts in zip(assigned,choices)):
                    orderings.append(assigned)
            counts['tails']+=1
            counts['ordered_endpoint_assignments/'+str(len(orderings))]+=1
            if len(orderings)==1:
                sides=orderings[0]
                shape=tuple((s,tuple('w' if r['extra'] else 's' for r,ss in zip(rows,sides) if ss==s)) for s in (1,0) if s in sides)
                group_shapes[str(shape)]+=1
            elif len(examples)<20:
                examples.append({'member':f['member'],'descriptor':d,'mode':mode,'rows':rows,'choices':[sorted(s) for s in choices]})
        print(f['member'],flush=True)
    Path('outputs/local-endpoint-probe-v15.json').write_text(json.dumps({'iso':doc['iso'],'verified_manifest_files':doc['verified_manifest_files'],'counts':counts,'group_shapes':group_shapes,'examples':examples},indent=2)+'\n')
    print(json.dumps(counts,indent=2));print('SHAPES',group_shapes.most_common(15));print('ERRORS',examples[:2])
    checks=[('tails','ordered_endpoint_assignments/1'),('wide','wide_reverse_source_side_unique'),('wide','wide_reverse_source_side_mode_compatible'),('short','short_mode_allows_source'),('short','short_reciprocal_matches_endpoints')]
    if examples or any(counts[total] != counts[passed] for total,passed in checks):
        raise ValueError('Endpoint group counterexamples require investigation')


if __name__=='__main__':main()
