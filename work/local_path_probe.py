"""Test wide local references against endpoint walks; lengths remain hypotheses."""
import bisect, collections, json, math
from pathlib import Path
from local_tail_probe import parse_tail

def length(a,b):
    lat=(a['y']+b['y'])/2*9e-6*math.pi/180
    return math.hypot((a['x']-b['x'])/72000*111195*math.cos(lat),(a['y']-b['y'])*9e-6*111195)
def main():
    doc=json.load(open('outputs/reference-context-fixtures-v11.json'))
    if doc['verified_manifest_files'] != 9: raise ValueError('Unverified fixtures')
    counts=collections.Counter(); stats=collections.defaultdict(list); examples=collections.defaultdict(list)
    for f in doc['fixtures']:
        edges={e['recordOffset']:e for e in f['lower']['edges']};points=f['lower']['points']; pairs=collections.defaultdict(list);inc=collections.defaultdict(list)
        for d,e in edges.items():
            inc[e['from']].append((d,e['to']));inc[e['to']].append((d,e['from']))
            if not e['attributeContext']['localMode']:continue
            for r in parse_tail(e['attributeContext']['localTail']):
                b=r['block'] if r['block'] is not None else bisect.bisect_right(f['block_offsets'],d)-1
                pairs[d,f['block_offsets'][b]+(r['target']&~1)].append(r)
        for (d,t),rows in pairs.items():
            for r in rows:
                if not r['extra']:continue
                rev=[s for s in pairs[t,d] if s['extra']]
                side=1-(rev[0]['target']&1);targetside=1-(r['target']&1)
                start=edges[d]['to' if side else 'from']; end=edges[t]['to' if targetside else 'from']
                node=start;prev=d;chain=[];seen={start};status='branch';dist=0
                while node!=end:
                    options=[(desc,n) for desc,n in inc[node] if desc!=prev]
                    if len(options)!=1:break
                    desc,n=options[0]
                    if desc==t or n in seen:status='loop_or_target_edge';break
                    dist+=length(points[node],points[n]);chain.append(desc);prev=desc;node=n;seen.add(n)
                if node==end:status='forced'
                counts[status]+=1
                counts['start_degree/'+str(len(inc[start]))]+=1
                code=r['extra'][2];q=(code&4095)<<(2*(code>>12));direct=length(points[start],points[end])
                if status=='forced':
                    if dist:stats['length_to_prefix2'].append(q/dist)
                    stats['prefix2_minus_chord_sum'].append(q-dist)
                    counts['prefix2_ge_chord_sum_tolerance2']+=q+2>=dist
                    counts['prefix2_within_5pct_chord_sum']+=abs(q-dist)<=max(2,.05*dist)
                    attrs=[edges[c]['attributeDecoding']['expandedDictionaryWord'] for c in chain]
                    if attrs:
                        packed=r['extra'][0]
                        for name,actual,values in [('row',(packed>>8)&7,[a&7 for a in attrs]),('column',(packed>>5)&7,[(a>>5)&7 for a in attrs]),('bits11_12',packed&0x1800,[a&0x1800 for a in attrs])]:
                            for reducer,func in [('min',min),('max',max)]:counts[f'packed/{name}/{reducer}']+=actual==func(values)
                        counts['packed/low3_seven']+=(packed&7)==7
                        counts['packed/nonempty_chains']+=1
                if len(examples[status])<12:
                    examples[status].append({'member':f['member'],'source':d,'target':t,'ends':[side,targetside],'prefix':r['extra'],'chain':chain,'start_degree':len(inc[start]),'stop_degree':len(inc[node]),'source_attributes':edges[d]['attributeContext'],'target_attributes':edges[t]['attributeContext'],'chain_attributes':[edges[a]['attributeDecoding'] for a in chain[:8]],'direct_m':direct,'chain_chord_sum_m':dist,'prefix2_candidate':q})
        print(f['member'],dict(counts),flush=True)
    report={'iso':doc['iso'],'verified_manifest_files':9,'selection':'19 existing detailed reference fixtures','tolerance':'max(2 metres, 5% of summed graph chords)','limitations':'Topology-forced candidate walks exclude source/target boundary links and immediate backtracking; branches unresolved. Distance packing and units empirical; exact rounding and route semantics unknown.','counts':counts,'quantiles':{k:[sorted(v)[min(len(v)-1,int((len(v)-1)*p))] for p in (0,.01,.1,.5,.9,.99,1)] for k,v in stats.items()},'examples':examples}
    Path('outputs/local-path-probe-v16.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k!='examples'},indent=2))
if __name__=='__main__':main()
