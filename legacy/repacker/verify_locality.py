"""Raw ZF-NAMEN audit independent of the inverse and Python name decoder."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from ntg1.core import Disc


def check(ok,message):
    if not ok:raise ValueError(message)


def sha(raw):return hashlib.sha256(raw).hexdigest()


def audit_locality(b,dictionary,section_offset=0,spans=None,native=None):
    def get(raw,at,n=4):
        check(0<=at and at+n<=len(raw),'Raw locality bounds')
        return int.from_bytes(raw[at:at+n],'big')
    check(len(dictionary)==2528 and dictionary[:16]==b'ZF-TOKEN        ' and get(dictionary,16)==2508 and
          get(dictionary,20,2)==1 and get(dictionary,22,2)==250,'Raw global token frame')
    identity=get(dictionary,24)
    check(b[:16]==b'ZF-NAMEN        ' and get(b,16)+20==len(b) and len(b)>=76 and get(b,20,2)==3 and get(b,60)==identity,'Raw locality frame/identity')
    ac,wc,n,tc=[get(b,at) for at in (24,36,48,64)]
    regions=[(get(b,at),get(b,at+4)) for at in (28,40,52,68)]
    check(all(start>=76 and start%4==0 and start+size<=len(b) for start,size in regions) and
          all(start+size<=following for (start,size),(following,_) in zip(regions,regions[1:])),'Raw locality region bounds/order')
    (anchors,an),(words,wn),(stream,sn),(tail,tn)=regions
    check(an==12*ac and wn==2*wc and wc==n and tn==4*tc and tail+tn==len(b),'Raw locality counts')
    tokens=[]
    for at in range(28,2528,10):
        token=[]
        for value in dictionary[at:at+10]:
            if value==0:break
            token.append(value)
            if value==2:break
        tokens.append(bytes(token))
    stats=Counter(records=n,anchors=ac,tail_rows=tc,word_bytes=wn,stream_bytes=sn,prefix_records=0,zero_byte_records=0,
                  token_ops=0,literal_ops=0,run_ops=0,end_ops=0)
    p=stream;previous=b'';records=[];resets=set();regenerated_words=bytearray();regenerated_stream=bytearray()
    for i in range(n):
        word=get(b,words+2*i,2);reuse=word%32;start=p
        check(word&0xe0==0 and reuse<=len(previous),'Raw locality flags/prefix')
        text=previous[:reuse]
        if reuse==0:resets.add(start-stream)
        while not text.endswith(b'\x02'):
            check(p<stream+sn,'Raw locality unterminated text')
            code=b[p];p+=1
            if code>=6:
                text+=tokens[code-6];regenerated_stream.append(code);stats['token_ops']+=1
            elif code==1:
                check(p<stream+sn,'Raw locality literal truncation')
                text+=b[p:p+1];regenerated_stream.extend((1,b[p]));p+=1;stats['literal_ops']+=1
            elif code==3:
                check(p<stream+sn,'Raw locality run length')
                length=b[p];p+=1
                check(p+length<=stream+sn,'Raw locality run truncation')
                text+=b[p:p+length];regenerated_stream.extend((3,length));regenerated_stream.extend(b[p:p+length]);p+=length;stats['run_ops']+=1
            else:
                check(code==2,'Raw locality reserved control')
                text+=b'\x02';regenerated_stream.append(2);stats['end_ops']+=1
        records.append(dict(index=i,text_bytes=text[:-1].hex(),display_latin1=text[:-1].decode('latin-1'),
                            stream_offset=start-stream,prefix_length=reuse,record_class=word//256))
        regenerated_words.extend((word//256,reuse))
        previous=text;stats['prefix_records']+=reuse>0;stats['zero_byte_records']+=p==start
    check(p==stream+sn and bytes(regenerated_words)==b[words:words+wn] and bytes(regenerated_stream)==b[stream:stream+sn],'Raw locality inverse/consumption')
    targets=[]
    for at in range(anchors,anchors+an,12):
        value=get(b,at+8);check(value in resets,'Raw locality anchor misses reset')
        targets.append(dict(key_hex=b[at:at+8].hex(),stream_offset=value))
    result=dict(stats,dictionary_identity=identity,dictionary_sha256=sha(dictionary[28:]),
                record_classes=sorted({r['record_class'] for r in records}),decoded_records=records,anchor_targets=targets)
    if native is not None:
        check(native['section_sha256']==sha(b) and all(native[k]==result[k] for k in ('dictionary_identity','dictionary_sha256','decoded_records','anchor_targets')),'Native locality differs')
    if spans is not None:
        known=[(20,2,'locality version')]
        for at,label in [(24,'locality derived anchor count'),(36,'locality derived word count'),(48,'locality derived record count'),
                         (60,'locality global dictionary identity'),(64,'locality derived tail row count')]:known.append((at,4,label))
        for label,at in zip(('anchors','words','stream','tail'),(28,40,52,68)):
            known.extend(((at,4,'locality '+label+' section byte offset'),(at+4,4,'locality '+label+' size')))
        known.extend((at+8,4,'locality anchor stream byte offset') for at in range(anchors,anchors+an,12))
        if wn:known.append((words,wn,'structured locality words'))
        if sn:known.append((stream,sn,'structured locality stream'))
        expected=[];cursor=20
        for at,size,label in sorted(known):
            check(cursor<=at,'Raw locality overlapping spans')
            if cursor<at:expected.append((section_offset+cursor,at-cursor,'ZF-NAMEN: preserved bytes','preserved'))
            expected.append((section_offset+at,size,label,'regenerated'));cursor=at+size
        if cursor<len(b):expected.append((section_offset+cursor,len(b)-cursor,'ZF-NAMEN: preserved bytes','preserved'))
        actual=[(s['offset'],s['size'],s['label'],s['status']) for s in spans if section_offset+20<=s['offset']<section_offset+len(b)]
        check(actual==expected,'Raw locality span map differs')
        for span in spans:
            if section_offset+20<=span['offset']<section_offset+len(b):
                check(not span.get('preserved_subspans'),'Raw locality unexpected nested preservation')
                if span['label'].startswith('structured locality'):
                    check(span.get('source_supplied_fields')==(['prefix reuse length','unassigned record-class byte'] if span['label'].endswith('words') else
                          ['global dictionary/token and literal choices','source text bytes and record order']),'Locality retained-field accounting')
    return result


def verify_study(iso,directory,native_file,output,selection_path,freeze_path):
    check(not output.exists(),'Audit output exists')
    selection=json.loads(selection_path.read_text());freeze=json.loads(freeze_path.read_text());native=json.loads(native_file.read_text())
    check(sha(selection_path.read_bytes())==freeze['selection_sha256'],'Selection changed')
    check(sha(Path(__file__).with_name('locality_repacker.py').read_bytes())==freeze['implementation_sha256'],'Frozen inverse changed')
    check(sha((directory/'discovery.json').read_bytes())==freeze['discovery_sha256'],'Discovery changed')
    discovery=json.loads((directory/'discovery.json').read_text());reserved=json.loads((directory/'reserved.json').read_text())
    check(reserved['freeze_sha256']==sha(freeze_path.read_bytes()),'Reserved grammar freeze differs')
    disc=Disc(str(iso))
    try:
        check(disc.verifiedMD5Count==native['verified_manifest_files']==9 and disc.expectedMD5==selection['vendor_md5'],'Manifest admission')
        item=next(m for m in disc.members if m.name=='ED722.xah');section=next(s for s in disc.inspect(item).sections if s.name=='ZF-TOKEN')
        dictionary=disc.read(item.offset+section.offset,section.size)
        check(dictionary==(directory/'ZF-TOKEN.bin').read_bytes() and sha(dictionary)==freeze['dictionary_sha256']==native['dictionary_section_sha256'],'Dictionary provenance')
        results=[]
        for request in selection['members']:
            item=next(m for m in disc.members if m.name==request['member']);section=next(s for s in disc.inspect(item).sections if s.name=='ZF-NAMEN')
            b=disc.read(item.offset+section.offset,section.size)
            check((item.offset,section.offset,section.size)==(request['iso_offset'],request['section_offset'],request['section_size']) and b[:24].hex()==request['header_hex'],'Selected source differs')
            saved=next(r for r in [*discovery,reserved] if r['member']==item.name)
            check(b==(directory/(item.name+'.zf.bin')).read_bytes() and sha(b)==saved['section_sha256'],'Section snapshot differs')
            rows=[r for r in native['members'] if r['member']==item.name];check(len(rows)==1,'Native member coverage')
            result=audit_locality(b,dictionary,native=rows[0])
            check(all(saved[k]==value for k,value in result.items()),'Locality frozen summary differs')
            results.append(dict(member=item.name,role=request['role'],section_sha256=sha(b),**result))
        output.write_text(json.dumps(dict(verified_manifest_files=9,selection_sha256=sha(selection_path.read_bytes()),members=results),indent=2,sort_keys=True)+'\n')
        print('Independent raw/native locality checks pass:',sum(r['records'] for r in results),'records,',sum(r['anchors'] for r in results),'anchors.')
    finally:disc.close()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('iso',type=Path);p.add_argument('directory',type=Path);p.add_argument('native',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--selection',type=Path,default=Path(__file__).with_name('locality-selection-v10.json'))
    p.add_argument('--freeze',type=Path,default=Path(__file__).with_name('locality-freeze-v10.json'))
    a=p.parse_args();verify_study(a.iso,a.directory,a.native,a.output,a.selection,a.freeze)
