"""Bounded text-only locality tail generator and frozen membership/order controls."""
from packed_locality_tail import PackedCode
import hashlib

def sha(raw):return hashlib.sha256(raw).hexdigest()

SELECTED='class4_source'
MODELS=(SELECTED,'canonical_any_class','skip_invalid_class4','canonical_class13','reverse_source',
        'text_ascending','text_descending','packed_ascending','packed_descending',
        'drop_first','drop_last','duplicate_first','deduplicate')
FIELDS=['source text, class bytes and text-record order; external/code-class meanings remain unassigned']


def generate_tail(records,model=SELECTED):
    """No source tail, header counts or row-to-record lookup enters this function."""
    if model not in MODELS:raise ValueError('Undeclared tail generation model')
    if [r['index'] for r in records]!=list(range(len(records))):raise ValueError('Noncanonical decoded record order')
    chosen=[]
    for r in records:
        text=bytes.fromhex(r['text_bytes']);code=PackedCode.parse(text);klass=r['record_class']
        if model==SELECTED and klass!=4 and code is not None:raise ValueError('Unsupported canonical code in another class')
        if model=='canonical_any_class':include=code is not None
        elif model=='canonical_class13':include=klass==13 and code is not None
        else:
            if klass==4 and code is None and model!='skip_invalid_class4':raise ValueError('Unsupported noncanonical class4 code')
            include=klass==4 and code is not None
        if include:chosen.append((r,code))
    if model=='reverse_source':chosen.reverse()
    elif model.startswith('text_'):chosen.sort(key=lambda pair:bytes.fromhex(pair[0]['text_bytes']),reverse=model=='text_descending')
    elif model.startswith('packed_'):chosen.sort(key=lambda pair:pair[1].encode(),reverse=model=='packed_descending')
    elif model=='drop_first':chosen=chosen[1:]
    elif model=='drop_last':chosen=chosen[:-1]
    elif model=='duplicate_first' and chosen:chosen=[chosen[0],*chosen]
    elif model=='deduplicate':
        seen=set();unique=[]
        for pair in chosen:
            raw=pair[1].encode()
            if raw not in seen:unique.append(pair);seen.add(raw)
        chosen=unique
    rows=[code.encode() for r,code in chosen]
    if model==SELECTED and len(set(rows))!=len(rows):raise ValueError('Unsupported duplicate class4 code')
    raw=b''.join(rows)
    return dict(record_indices=[r['index'] for r,code in chosen],row_hex=[r.hex() for r in rows],
                generated_count=len(rows),generated_size=len(raw),generated_hex=raw.hex(),generated_sha256=sha(raw))


def analyze_order(b,stats):
    if len(b)<76:raise ValueError('Tail generation header')
    count,at,size=[int.from_bytes(b[p:p+4],'big') for p in (64,68,72)]
    if count!=stats['tail_rows'] or size!=4*count or at<76 or at%4 or at+size!=len(b):raise ValueError('Tail generation extent')
    raw=b[at:];predictions={}
    for model in MODELS:
        try:
            generated=generate_tail(stats['decoded_records'],model)
            predicted=bytes.fromhex(generated['generated_hex'])
            predictions[model]=dict(status='supported',**generated,count_match=generated['generated_count']==count,bytes_match=predicted==raw,
                                    matching_rows=sum(a==b for a,b in zip(generated['row_hex'],[raw[i:i+4].hex() for i in range(0,len(raw),4)])))
        except ValueError as e:predictions[model]=dict(status='unsupported',reason=str(e),count_match=False,bytes_match=False,matching_rows=0)
    selected=predictions[SELECTED]
    return dict(tail_rows=count,tail_offset=at,tail_size=size,source_tail_sha256=sha(raw),predictions=predictions,
                selected_rule_passed=selected['status']=='supported' and selected['count_match'] and selected['bytes_match'],nonempty=count>0,
                class4_records=sum(r['record_class']==4 for r in stats['decoded_records']),
                canonical_other_class_indices=[r['index'] for r in stats['decoded_records'] if r['record_class']!=4 and PackedCode.parse(bytes.fromhex(r['text_bytes'])) is not None])


def integrate_generated_tail(payload,known,stats,Part):
    result=analyze_order(b' '*20+payload,stats)
    if not result['selected_rule_passed']:raise ValueError('Unsupported text-generated locality tail relationship')
    generated=generate_tail(stats['decoded_records']);codes={r['index']:PackedCode.parse(bytes.fromhex(r['text_bytes'])) for r in stats['decoded_records'] if r['record_class']==4}
    # Replace supported count/size fields: their values now come from generated text rows.
    replacements={44:generated['generated_count'],52:generated['generated_size']}
    known=[Part(p.offset,p.label,'uint',replacements[p.offset],4) if p.offset in replacements else p for p in known]
    for i,index in enumerate(generated['record_indices']):
        known.append(Part(result['tail_offset']-20+4*i,'generated locality tail code','generated_locality_tail',codes[index]))
    return known,result
