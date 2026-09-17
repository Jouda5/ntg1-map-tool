"""Local-reference reciprocity and mode/control correlations; no routing semantics."""
import bisect
import collections
import json
from pathlib import Path
from local_tail_probe import parse_tail


def main():
    document = json.load(open('outputs/reference-context-fixtures-v11.json'))
    if document['verified_manifest_files'] != 9:
        raise ValueError('Incomplete source verification')
    counts, patterns, bits = collections.Counter(), collections.Counter(), collections.Counter()
    examples, missing = [], []
    for f in document['fixtures']:
        edges = {e['recordOffset']: e for e in f['lower']['edges']}
        refs, by_pair = [], collections.defaultdict(list)
        for d,e in edges.items():
            mode = e['attributeContext']['localMode']
            if not mode:
                continue
            for r in parse_tail(e['attributeContext']['localTail']):
                b = r['block'] if r['block'] is not None else bisect.bisect_right(f['block_offsets'],d)-1
                target = f['block_offsets'][b] + (r['target'] & ~1)
                assert target in edges
                r.update(source=d, destination=target, mode=mode)
                refs.append(r);by_pair[d,target].append(r)
                if mode in (1,2):
                    kind='wide' if r['extra'] else 'short'
                    bits[kind+'/records'] += 1
                    for field, value in [('header',r['header']&0x1fff)]+[(f'extra{i}',v) for i,v in enumerate(r['extra'])]:
                        for bit in range(15):
                            bits[f'{kind}/{field}/{bit}/same_as_mode2'] += ((value>>bit)&1)==(mode==2)
        for r in refs:
            kind='wide' if r['extra'] else 'short'
            reverse=by_pair[r['destination'],r['source']]
            counts[kind+'/records']+=1
            counts[kind+'/reciprocal_count/'+str(len(reverse))]+=1
            if not reverse and len(missing)<12:
                missing.append({'member':f['member'],'record':r})
            if len(reverse)==1:
                s=reverse[0]
                counts[kind+'/reciprocal_same_width']+=bool(r['extra'])==bool(s['extra'])
                counts[kind+'/reciprocal_same_prefix']+=r['extra']==s['extra']
                patterns[str((kind,hex((r['header']^s['header'])&0x1fff),r['target']&1,s['target']&1))]+=1
                if kind=='short':
                    counts['short/reciprocal_endpoint_bit_relation'] += ((r['header']>>5)&1)==1-(s['target']&1) and ((s['header']>>5)&1)==1-(r['target']&1)
                if len(examples)<12 or (kind=='wide' and sum(bool(x['forward']['extra']) for x in examples)<12):
                    examples.append({'member':f['member'],'forward':r,'reverse':s})
        print(f['member'],len(refs),flush=True)
    correlations=[]
    for key,value in bits.items():
        if not key.endswith('records'):
            total=bits[key.split('/')[0]+'/records']
            if value==total or value==0:
                correlations.append((key,value,total))
    report={'iso':document['iso'],'verified_manifest_files':document['verified_manifest_files'],'counts':counts,'perfect_mode_correlations':correlations,'reciprocal_patterns':patterns,'examples':examples,'missing_examples':missing}
    Path('outputs/local-control-probe-v15.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'counts':counts,'perfect_mode_correlations':correlations,'top_patterns':patterns.most_common(20),'examples':examples[:4]},indent=2))
    if missing:
        raise ValueError('Local references without reciprocals require investigation')


if __name__=='__main__':
    main()
