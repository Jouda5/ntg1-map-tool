"""Retain byte-address evidence for the v0.4 link-count counterexamples."""
from topology_probe import analyze, framed, members
import json
from pathlib import Path

root=Path(__file__).resolve().parents[1]
baseline=json.loads((root/'outputs/full-disc/summary.json').read_text())
results=[]
for row in baseline['mismatches_without_omitted_blocks']:
    name=row['name']
    blocks,words,records,candidates,reverses,old,declared=analyze(name,False)
    supported=set(candidates)|{v for values in reverses.values() for v in values}
    starts,payloads=framed(records,supported)
    new={a:{words[v][0] for v in reverses[a] if starts.get(v)=='r'} for a in candidates if starts.get(a)=='f'}
    new={a:next(iter(owners)) for a,owners in new.items() if len(owners)==1}
    changed=[]
    for address in sorted(set(old)^set(new)):
        relevant={words[address][0]}|candidates[address]
        changed.append({'forward_block':address[0],'forward_word':address[1],
                        'forward_file_offset':blocks[address[0]][0]+address[1]*2,
                        'action':'added' if address in new else 'removed',
                        'reverse_addresses':reverses[address],
                        'records':[{'block':owner[0],'node_word':owner[1],
                                    'file_offset':blocks[owner[0]][0]+owner[1]*2,
                                    'words':['%04X'%w for w in records[owner]]} for owner in sorted(relevant)]})
    results.append({'name':name,'iso_member_offset':members[name][0],
                    'old_count':len(old),'new_count':len(new),'declared':sum(declared.values()),'changes':changed})
assert all(r['new_count']==r['declared'] for r in results)
(root/'outputs/link-counterexample-evidence-v05.json').write_text(json.dumps(results,indent=2)+'\n')
print('Saved evidence for',len(results),'tiles')
