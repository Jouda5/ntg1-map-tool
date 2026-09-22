"""Independent raw-source/whole-stream v31 verifier; no candidate imports.

The frozen search candidate is checked independently, including its failure.
Successful verification means that reported results reproduce, not that every
search key or the whole vendor character set is decoded.
"""
import hashlib
import json
from collections import Counter
from pathlib import Path


def check(condition,message):
    if not condition:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def expand_fields(stream,dictionary):
    fields,cursor,begin,buffer = [],0,0,bytearray()
    while cursor < len(stream):
        code = stream[cursor]
        cursor += 1
        if code >= 6:
            slot = dictionary[(code-6)*10:(code-5)*10]
            check(0 in slot,'Unterminated dictionary')
            value = slot[:slot.index(0)]
        elif code == 2:
            value = b'\x02'
        elif code == 1:
            check(cursor < len(stream),'Truncated literal')
            value = stream[cursor:cursor+1]
            cursor += 1
        elif code == 3:
            check(cursor < len(stream),'Truncated length')
            n = stream[cursor]
            cursor += 1
            check(0 < n <= len(stream)-cursor,'Bad literal length')
            value = stream[cursor:cursor+n]
            cursor += n
        else:
            raise ValueError('Unknown compressed control')
        check(bool(value) and 2 not in value[:-1],'Empty token or interior terminator')
        for c in value:
            if c == 2:
                fields.append((bytes(buffer),begin,cursor))
                buffer.clear()
                begin = cursor
            else:
                check(c >= 32,'Unknown text control')
                buffer.append(c)
    check(not buffer and begin == len(stream),'Incomplete final field')
    return fields


def independent_key(raw):
    result,hits = [],Counter()
    for value in raw:
        if len(result) >= 8:
            break
        if value in (39,44,46):
            continue
        if value == 45:
            result.append(32)
        elif value >= 48 and value <= 57:
            result.append(224+(value-48))
            hits[f'{value:02x}'] += 1
        elif value in (196,197,214,220):
            result.extend({196:[65,69],197:[91],214:[79,69],220:[85,69]}[value])
            hits[f'{value:02x}'] += 1
        else:
            check(32 <= value < 127,'Unknown contributing search byte')
            result.append(value)
    return bytes(result[:8]).ljust(8,b'\0'),hits


def verify_case(case,iso):
    fixture_raw = Path(case['fixture_path']).read_bytes()
    check(sha(fixture_raw) == case['fixture_sha256'],'Fixture hash mismatch')
    fixture = json.loads(fixture_raw)
    with Path(iso).open('rb') as source:
        source.seek(fixture['section_iso_offset'])
        b = source.read(fixture['section_size'])
    check(b.hex() == fixture['section_hex'] and sha(b)==case['section_sha256'],'Source section changed')
    u = lambda p,n=4:int.from_bytes(b[p:p+n],'big')
    check(u(16)+20==len(b) and u(20,2)==9,'Section framing')
    count,stream = u(24),b[u(28):u(28)+u(32)]
    check(u(40)==2*count and u(64,2)==250 and u(70)==2500,'Table size')
    fields = expand_fields(stream,b[u(66):u(66)+2500])
    metadata = b[u(36):u(36)+u(40)]
    check(len(case['records'])==count,'Record count')
    index,cursor,previous,logical,non_ascii = 0,0,b'',0,Counter()
    names,starts = [],[]
    for ordinal in range(count):
        flags,prefix = metadata[2*ordinal:2*ordinal+2]
        check(not flags&32 and prefix <= len(previous)+1,'Unknown metadata')
        check(ordinal%16 != 0 or prefix==0,'Restart prefix')
        start = cursor
        if prefix == len(previous)+1:
            name,name_end = previous,cursor
        else:
            raw,at,name_end = fields[index]
            check(at==cursor,'Name boundary')
            name = previous[:prefix]+raw
            index += 1
            cursor = name_end
        expected = [(name,start,name_end)]
        for bit in range(8):
            if flags & (1<<bit):
                raw,at,end = fields[index]
                check(at==cursor,'Field boundary')
                expected.append((raw,at,end))
                index += 1
                cursor = end
        record = case['records'][ordinal]
        check(record['start']==start and record['end']==cursor,'Record boundary')
        check(record['metadata_hex']==metadata[2*ordinal:2*ordinal+2].hex(),'Metadata bytes')
        check(record['prefix_bytes']==prefix and record['reuses_complete_name']==(prefix==len(previous)+1),'Prefix report')
        check(len(record['fields'])==len(expected),'Logical field count')
        for fld,(raw,p,q) in zip(record['fields'],expected):
            check((fld['raw_hex'],fld['start'],fld['end'])==(raw.hex(),p,q),'Raw field differs')
            unknown = [{'position':i,'byte':v} for i,v in enumerate(raw) if not (32<=v<127 or v in (196,197,214,220))]
            rendered = ''.join(chr(v) if 32<=v<127 or v in (196,197,214,220) else '<%02X>'%v for v in raw)
            check(fld['rendering']=={'text':None if unknown else rendered,'escaped_display':rendered,'unknown_bytes':unknown},'Unicode rendering differs')
            non_ascii.update(v for v in raw if v>=127)
        logical += len(expected)
        names.append(name)
        starts.append(start)
        previous = name
    check(index==len(fields) and cursor==len(stream),'Stream remainder')
    check(case['consumed_bytes']==cursor and case['field_count']==logical,'Reported totals')
    check(u(44)==(count+15)//16 and u(52)==12*u(44),'Anchor count')
    exact,failures,hits = 0,[],Counter()
    for i in range(u(44)):
        at = u(48)+12*i
        key,offset = b[at:at+8],u(at+8)
        check(offset==starts[16*i],'Source anchor boundary')
        candidate,used = independent_key(names[16*i])
        hits.update(used)
        reported = case['anchors'][i]
        check(reported['key_hex']==key.hex() and reported['candidate_key_hex']==candidate.hex(),'Key bytes differ')
        check(reported['source_iso_offset']==fixture['section_iso_offset']+at,'Anchor source address')
        check(reported['status']==('exact' if key==candidate else 'key_mismatch'),'Key status differs')
        if key==candidate:
            exact += 1
        else:
            failures.append({'ordinal':i*16,'source_key_hex':key.hex(),'candidate_key_hex':candidate.hex(),'name_hex':names[i*16].hex()})
    check(exact==case['exact_keys'],'Exact-key count')
    return {'member':case['member'],'source_section_sha256':sha(b),'source_reread':True,
            'records':count,'fields':logical,'compressed_bytes':cursor,'anchors':u(44),'exact_keys':exact,
            'failures':failures,'weighted_input_counts':dict(hits),
            'non_ascii_byte_counts':{f'{k:02x}':v for k,v in sorted(non_ascii.items())}}


def verify():
    freeze = json.loads(Path('work/poi-text-freeze-v31.json').read_text())
    for path,expected in freeze['hashes'].items():
        check(sha(Path(path).read_bytes())==expected,'Frozen file changed: '+path)
    iso = json.loads(Path('outputs/name-key-fixtures-v31/manifest.json').read_text())['iso']
    cohorts = []
    for cohort in ['discovery','reserved','regression']:
        path = Path(f'outputs/poi-text-{cohort}-v31.json')
        raw = path.read_bytes()
        report = json.loads(raw)
        check(report['algorithm_sha256']==freeze['hashes']['work/poi_text_probe.py'],'Algorithm provenance')
        cases = [verify_case(case,iso) for case in report['cases']]
        totals = {k:sum(c[k] for c in cases) for k in ['records','fields','compressed_bytes','anchors','exact_keys']}
        cohorts.append({'cohort':cohort,'report_sha256':sha(raw),'cases':cases,'totals':totals})
    return {'status':'pass','cohorts':cohorts,'totals':{k:sum(c['totals'][k] for c in cohorts) for k in ['records','fields','compressed_bytes','anchors','exact_keys']},
            'limitations':'Checks raw bytes and reports independently, including the retained parenthesis failure. Four display-byte identifications do not prove a full code page; POI IDs remain unverified.'}


if __name__ == '__main__':
    result = verify()
    with Path('outputs/poi-text-verification-v31.json').open('x') as output:
        json.dump(result,output,indent=2,sort_keys=True)
    print(json.dumps({'status':result['status'],'totals':result['totals']}))
