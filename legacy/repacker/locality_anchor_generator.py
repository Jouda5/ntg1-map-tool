"""Positional locality anchors from compressed records; keys stay preserved."""
import hashlib

SELECTED='stride16'
MODELS=('stride8','stride15',SELECTED,'stride17','stride32','phase1','phase15','floor16',
        'terminal16','all_resets','stream_words','section_bytes','payload_bytes','reverse16')
FIELDS=['source text-record order and compression choices; eight-byte keys remain preserved']


def sha(raw):return hashlib.sha256(raw).hexdigest()


def generate_anchors(records,model=SELECTED,stream_base=0):
    """Receives compressed records only, never source anchors/counts/keys."""
    if model not in MODELS:raise ValueError('Undeclared anchor model')
    starts=[];sizes=[];at=0
    for r in records:
        if r.word()&0xe0:raise ValueError('Unsupported locality anchor record flags')
        size=len(r.encode());starts.append(at);sizes.append(size);at+=size
    n=len(records)
    if model.startswith('stride'):indices=list(range(0,n,int(model[6:])))
    elif model in ('phase1','phase15'):indices=list(range(int(model[5:]),n,16))
    elif model=='floor16':indices=list(range(0,(n//16)*16,16))
    elif model=='terminal16':indices=list(range(0,n+1,16)) if n else []
    elif model=='all_resets':indices=[i for i,r in enumerate(records) if r.reuse==0 and sizes[i]>0]
    else:indices=list(range(0,n,16))
    if model=='reverse16':indices.reverse()
    if any(i>=n for i in indices):raise ValueError('Anchor ordinal outside record table')
    resets=[records[i].reuse==0 and sizes[i]>0 for i in indices]
    if model==SELECTED and not all(resets):raise ValueError('Generated anchor misses prefix-reset record bytes')
    pointers=[starts[i] for i in indices]
    if model=='stream_words':
        if any(p%2 for p in pointers):raise ValueError('Unsupported odd stream word address')
        pointers=[p//2 for p in pointers]
    if model=='section_bytes':pointers=[p+stream_base for p in pointers]
    if model=='payload_bytes':pointers=[p+stream_base-20 for p in pointers]
    if any(p<0 or p>0xffffffff for p in pointers):raise ValueError('Anchor pointer range')
    raw=b''.join(p.to_bytes(4,'big') for p in pointers)
    return dict(record_indices=indices,stream_offsets=pointers,prefix_resets=resets,generated_count=len(indices),
                generated_size=12*len(indices),pointer_hex=raw.hex(),pointer_sha256=sha(raw),stream_bytes=at)


def analyze_anchors(b,stats,records):
    if len(b)<76:raise ValueError('Anchor header')
    count,at,size=[int.from_bytes(b[p:p+4],'big') for p in (24,28,32)];stream_base=int.from_bytes(b[52:56],'big')
    if count!=stats['anchors'] or len(records)!=stats['records'] or size!=12*count or at<76 or at%4 or at+size>len(b):raise ValueError('Anchor extent/count')
    actual=b''.join(b[p+8:p+12] for p in range(at,at+size,12));predictions={}
    for model in MODELS:
        try:
            generated=generate_anchors(records,model,stream_base)
            predicted=bytes.fromhex(generated['pointer_hex'])
            predictions[model]=dict(status='supported',**generated,count_match=generated['generated_count']==count,
                                    pointers_match=predicted==actual,resets_match=all(generated['prefix_resets']),matching_pointers=sum(a==b for a,b in zip(generated['stream_offsets'],[int.from_bytes(actual[p:p+4],'big') for p in range(0,len(actual),4)])))
        except ValueError as e:predictions[model]=dict(status='unsupported',reason=str(e),count_match=False,pointers_match=False,resets_match=False,matching_pointers=0)
    selected=predictions[SELECTED]
    return dict(anchors=count,anchor_offset=at,anchor_size=size,pointer_sha256=sha(actual),predictions=predictions,
                selected_rule_passed=selected['status']=='supported' and selected['count_match'] and selected['pointers_match'],
                exact_multiple16=bool(records) and len(records)%16==0,nonempty=count>0)


def integrate_generated_anchors(payload,known,stats,Part):
    streams=[p.value for p in known if p.label=='structured locality stream']
    if len(streams)>1:raise ValueError('Ambiguous locality compressed records')
    records=streams[0].records if streams else ()
    result=analyze_anchors(b' '*20+payload,stats,records)
    if not result['selected_rule_passed']:raise ValueError('Unsupported generated locality anchor relationship')
    generated=generate_anchors(records);replacements={4:generated['generated_count'],12:generated['generated_size']}
    parts=[Part(p.offset,p.label,'uint',replacements[p.offset],4) if p.offset in replacements else p
           for p in known if p.label!='locality anchor stream byte offset']
    for i,target in enumerate(generated['stream_offsets']):
        parts.append(Part(result['anchor_offset']-20+12*i+8,'generated locality anchor stream byte offset','uint',target,4))
    return parts,result
