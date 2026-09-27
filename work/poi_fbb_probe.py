"""v39 bounded FBB framing/trie candidate. Raw bytes, no Unicode collation.

The supported node subset has a four-bit integer or one extra seven-bit byte.
Reserved controls and longer integers remain unsupported, not guessed.
"""
import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'webapp'))
from ntg.pois import PoiDecoder
from ntg.names import NameDecoder


def sha(raw):return hashlib.sha256(raw).hexdigest()
def need(ok,message):
    if not ok:raise ValueError(message)


def trie(raw,base='control_end'):
    nodes=[];used=set();pending=[(0,b'')]
    while pending:
        at,prefix=pending.pop()
        while True:
            start=at
            need(at>=0 and at+2<=len(raw),'Node bounds')
            char,control=raw[at:at+2];at+=2;value=control&15
            need(not control&32,'Unsupported control bit 5')
            if control&16:
                need(at<len(raw),'Truncated extended value')
                need(raw[at]<128,'Unsupported longer integer')
                value=value*128+raw[at];at+=1
            need(not any(i in used for i in range(start,at)),'Revisited/overlapping node')
            used.update(range(start,at));path=prefix+bytes([char]);leaf=bool(control&64)
            target=None
            if not leaf:
                origin={'control_end':start+2,'entry_start':start,'encoded_end':at,'body_start':0}[base]
                target=origin+value
                need(target>=at,'Non-forward child')
                pending.append((target,path))
            nodes.append({'offset':start,'size':at-start,'byte':char,'control':control,'value':value,
                          'prefix_hex':path.hex(),'leaf':leaf,'child_offset':target})
            if control&128:break
    need(len(used)==len(raw),'Unreachable body bytes')
    return sorted(nodes,key=lambda n:n['offset'])


def encode_nodes(nodes):
    out=bytearray()
    for n in nodes:
        need(n['offset']==len(out),'Node reconstruction position')
        value=n['value'];c=n['control']&0xe0
        if n['control']&16:
            need(0<=value<2048,'Extended integer range');out.extend((n['byte'],c|16|(value>>7),value&127))
        else:
            need(0<=value<16,'Small integer range');out.extend((n['byte'],c|value))
    return bytes(out)


def parse(raw):
    entries=[];at=0;category=None;ended=False
    while at<len(raw):
        start=at;magic=raw[at:at+4];at+=4
        if magic==b'FBBT':
            need(at+2<=len(raw),'Category bounds');category=int.from_bytes(raw[at:at+2],'big');at+=2
            entries.append({'kind':'category','offset':start,'category':category})
        elif magic==b'FBB1':
            need(at+4<=len(raw),'Tree header bounds');city=int.from_bytes(raw[at:at+2],'big');size=int.from_bytes(raw[at+2:at+4],'big');at+=4
            need(size>0 and at+size<=len(raw),'Tree body bounds');body=raw[at:at+size]
            nodes=trie(body);need(encode_nodes(nodes)==body,'Tree inverse')
            entries.append({'kind':'tree','offset':start,'category':category,'city_name_id':city,'body_size':size,'nodes':nodes});at+=size
        elif magic==b'FBBx':
            padding=raw[at:];need(len(padding)==(-at)%4 and not any(padding),'Terminator alignment')
            entries.append({'kind':'end','offset':start,'padding_hex':padding.hex()});ended=True;break
        else:raise ValueError('Unknown FBB marker at '+str(start))
    need(ended,'Missing FBBx');return entries


def encode(entries):
    out=bytearray()
    for e in entries:
        need(len(out)==e['offset'],'Envelope reconstruction position')
        if e['kind']=='tree':
            body=encode_nodes(e['nodes']);need(len(body)==e['body_size'],'Body length')
            out.extend(b'FBB1'+e['city_name_id'].to_bytes(2,'big')+len(body).to_bytes(2,'big')+body)
        elif e['kind']=='category':out.extend(b'FBBT'+e['category'].to_bytes(2,'big'))
        else:out.extend(b'FBBx'+bytes.fromhex(e['padding_hex']))
    return bytes(out)


def text_starts(b):
    h=PoiDecoder._header(b);tokens=NameDecoder._tokens(b,h);stream=b[h['text_offset']:h['text_offset']+h['text_size']]
    starts=[];p=0;previous=b''
    def field(prefix):
        nonlocal p
        out=prefix
        while not out.endswith(b'\x02'):
            need(p<len(stream),'Text bounds');code=stream[p];p+=1
            if code>=6:out+=tokens[code-6]
            elif code==2:out+=b'\x02'
            elif code==1:out+=stream[p:p+1];p+=1
            elif code==3:n=stream[p];p+=1;out+=stream[p:p+n];p+=n
            else:raise ValueError('Text control')
        return out
    for i in range(h['count']):
        word=int.from_bytes(b[h['word_offset']+2*i:h['word_offset']+2*i+2],'big');reuse=word&255
        starts.append(p);need(reuse<=len(previous),'Reuse bounds');previous=field(previous[:reuse])
        for bit in range(8):
            if word>>(8+bit)&1:field(b'')
    need(p==len(stream),'Text consumption');return starts


def analyze(b):
    def u(at):return int.from_bytes(b[at:at+4],'big')
    fbb_at=u(36)-20;size=u(40);need(0<=fbb_at<=len(b)-size,'FBB region bounds');raw=b[fbb_at:fbb_at+size]
    entries=parse(raw);need(encode(entries)==raw,'Full region inverse');pois=PoiDecoder.decode(b);starts=text_starts(b)
    ac=u(24);ao=u(28)-20;need(ac==(len(pois)+15)//16 and u(32)==12*ac and 0<=ao<=len(b)-12*ac,'Anchor framing')
    anchors=[]
    for i in range(ac):
        at=ao+12*i;offset=u(at+8);need(offset==starts[16*i],'Exact anchor text start')
        anchors.append({'index':i,'offset':at,'key_hex':b[at:at+8].hex(),'text_offset':offset,'poi_ordinal':16*i})
    failures=[];controls=Counter();totals=Counter(records=len(pois),fbb_bytes=size,anchors=ac)
    seen_groups=[]
    for e in entries:
        if e['kind']!='tree':continue
        totals['trees']+=1;totals['nodes']+=len(e['nodes']);seen_groups.append((e['category'],e['city_name_id']))
        body=raw[e['offset']+8:e['offset']+8+e['body_size']]
        for base in ('entry_start','encoded_end','body_start'):
            try:trie(body,base);controls[base+':structurally_valid']+=1
            except ValueError:controls[base+':rejected']+=1
        # Treating the size as inclusive of the 8-byte header must fail at the next marker.
        short_end=e['offset']+e['body_size'];controls['length_includes_header:next_marker_match' if raw[short_end:short_end+4] in (b'FBB1',b'FBBT',b'FBBx') else 'length_includes_header:rejected']+=1
        expected={i for i,p in enumerate(pois) if p['cityNameID']==e['city_name_id'] and (e['category'] is None or p['category']==e['category'])}
        covered=set()
        for n in e['nodes']:
            totals['extended_nodes']+=bool(n['control']&16)
            if not n['leaf']:totals['branches']+=1;continue
            totals['leaves']+=1;key=bytes.fromhex(n['prefix_hex'])
            hits=[i for i in sorted(expected) if (pois[i]['name'].encode('latin1')+b'\0').startswith(key)];covered.update(hits)
            index=n['value'];valid=bool(hits) and 0<=index<ac and index==hits[0]//16
            n['match_ordinals']=hits;n['anchor_index']=index;n['anchor']=anchors[index] if index<ac else None;n['exact_anchor_link']=valid
            if not valid:failures.append({'tree':e['offset'],'node':n['offset'],'reason':'leaf link','hits':hits,'value':index})
            if valid:
                totals['exact_links']+=1;totals['multi_block_leaves']+=len({i//16 for i in hits})>1
                controls['leaf_as_poi_ordinal:exact' if index==hits[0] else 'leaf_as_poi_ordinal:rejected']+=1
                controls['leaf_as_text_offset:exact' if index==anchors[index]['text_offset'] else 'leaf_as_text_offset:rejected']+=1
        if covered!=expected:failures.append({'tree':e['offset'],'reason':'coverage','missing':sorted(expected-covered)})
        e['matching_pois']=len(expected);e['covered_pois']=len(covered)
    expected_groups={(None,p['cityNameID']) for p in pois}|{(p['category'],p['cityNameID']) for p in pois}
    if set(seen_groups)!=expected_groups or len(seen_groups)!=len(set(seen_groups)):failures.append({'reason':'category/city group set'})
    markers=[e['category'] for e in entries if e['kind']=='category']
    if markers!=sorted({p['category'] for p in pois}):failures.append({'reason':'category markers'})
    totals['categories']=len(markers)
    return {'fbb_offset':fbb_at,'fbb_raw_hex':raw.hex(),'entries':entries,'anchors':anchors,'totals':dict(totals),'controls':dict(controls),'failures':failures}


def run(cohort):
    root=Path('outputs/poi-fbb-fixtures-v39');manifest=json.loads((root/'manifest.json').read_text());cases=[]
    for m in manifest['members']:
        if m['cohort']!=cohort:continue
        raw=(root/(m['member']+'.bin')).read_bytes();need(sha(raw)==m['member_sha256'],'Fixture hash')
        s=next(s for s in m['sections'] if s['name']=='LOCAL POIS');result=analyze(raw[s['offset']+20:s['offset']+s['size']])
        cases.append({'member':m['member'],'member_sha256':sha(raw),'section':s,'fbb_iso_offset':m['member_iso_offset']+s['offset']+20+result['fbb_offset'],**result})
    totals=Counter();controls=Counter()
    for c in cases:totals.update(c['totals']);controls.update(c['controls'])
    return {'analysis':'0.39','cohort':cohort,'algorithm_sha256':sha(Path(__file__).read_bytes()),'selection_sha256':manifest['selection_sha256'],'cases':cases,'totals':dict(totals),'controls':dict(controls),'failure_count':sum(len(c['failures']) for c in cases)}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('cohort',choices=('discovery','reserved'));p.add_argument('output',type=Path);a=p.parse_args()
    need(not a.output.exists(),'Output exists')
    if a.cohort=='reserved':
        for path,h in json.loads(Path('work/poi-fbb-freeze-v39.json').read_text())['hashes'].items():need(sha(Path(path).read_bytes())==h,'Frozen input: '+path)
    result=run(a.cohort)
    with a.output.open('x') as out:json.dump(result,out,sort_keys=True)
    print(json.dumps({k:result[k] for k in ('cohort','totals','controls','failure_count')}))
