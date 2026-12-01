"""Bounded in-memory street resize audit, fixed footer/integrity screens.

This diagnostic has no API that exports a member or modifies its ISO/archive.
"""
from copy import deepcopy
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import zlib
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from ntg1.core import Disc
from member_repacker import frame,parse_member,repack,Part
from vector_repacker import parse_vector
from street_section_probe_v19 import input_from_source
from street_section_encoder_v19 import serialize_street
from verify_street_sections_v19 import audit_generated


def require(ok,message):
    if not ok:raise ValueError(message)
def sha(b):return hashlib.sha256(b).hexdigest()
def encode(v):return (json.dumps(v,indent=2,sort_keys=True)+'\n').encode()


def footer_screen(b,section_offset,member_size):
    require(len(b)>=100 and b[:16]==b'ZE-NAMEN        ' and int.from_bytes(b[16:20],'big')+20==len(b),'Footer framing')
    n=lambda at:int.from_bytes(b[at:at+4],'big')
    end=n(80)+n(84);require(100<=end<=len(b) and (len(b)-end)%4==0,'Footer declared extent')
    footer=b[end:]
    scopes={'section':b[:end],'payload':b[20:end],'text':b[n(64):n(64)+n(68)],
            'associations':b[n(80):end],'dictionary':b[n(52):n(52)+n(56)]}
    models=[]
    def add(name,expected,observed):models.append(dict(model=name,expected_hex=expected.hex(),observed_hex=observed.hex(),matches=expected==observed))
    add('SHA256 section / entire footer',hashlib.sha256(scopes['section']).digest(),footer)
    md5=hashlib.md5(scopes['section']).hexdigest()
    add('MD5 section ASCII lowercase / entire footer',md5.encode(),footer)
    add('MD5 section ASCII uppercase / entire footer',md5.upper().encode(),footer)
    for name,data in scopes.items():
        digest=hashlib.md5(data).digest()
        for edge,observed in [('first',footer[:16]),('last',footer[-16:])]:add('MD5 '+name+' / '+edge+'16',digest,observed)
        for endian in ('big','little'):
            expected=zlib.crc32(data).to_bytes(4,endian)
            for edge,observed in [('first',footer[:4]),('last',footer[-4:])]:add('CRC32 '+name+' '+endian+' / '+edge+'4',expected,observed)
    atoms={'section size':len(b),'payload size':len(b)-20,'member size':member_size,'section member offset':section_offset,
           'section member end':section_offset+len(b),'footer section offset':end,'footer member offset':section_offset+end}
    for label,at in [('anchors',28),('words',40),('dictionary',52),('stream',64),('associations',80)]:
        atoms[label+' section offset']=n(at);atoms[label+' member offset']=section_offset+n(at)
        atoms[label+' payload offset control']=n(at)-20;atoms[label+' word address control']=n(at)//2
        atoms[label+' region size']=n(at+4);atoms[label+' section end']=n(at)+n(at+4)
    for label,at in [('anchor count',24),('name count',36),('dictionary count',48),('stream word',60),('association markers',72),('association links',76)]:atoms[label]=n(at)
    words=[]
    for at in range(0,len(footer),4):
        matches=[]
        for endian in ('big','little'):
            value=int.from_bytes(footer[at:at+4],endian)
            matches.extend(dict(atom=label,endian=endian,value=value,informative=value not in (0,0xffffffff)) for label,wanted in atoms.items() if value==wanted)
        matches.sort(key=lambda m:(m['atom'],m['endian']))
        words.append(dict(offset=at,big=int.from_bytes(footer[at:at+4],'big'),little=int.from_bytes(footer[at:at+4],'little'),matches=matches))
    return dict(extent=len(footer),offset=end,hex=footer.hex(),sha256=sha(footer),models=models,words=words,header_region=dict(count=n(88),declared_offset=n(92),declared_size=n(96),locator_matches=n(92)==end,extent_matches=n(96)==len(footer),two_byte_count_extent_matches=((2*n(88)+3)&~3)==len(footer),little_endian_locator_control=int.from_bytes(b[92:96],'little')==end,payload_base_control=n(92)+20==end,word_unit_control=2*n(92)==end))


def directory_screen(member,entry,name):
    require(len(entry)==36,'Directory entry size')
    stored=int.from_bytes(entry[32:36],'little');md5=hashlib.md5(member).digest()
    candidates={'CRC32 member':zlib.crc32(member),'CRC32 filename':zlib.crc32(name.encode('ascii')),
                'CRC32 directory filename field':zlib.crc32(entry[8:32])}
    for endian in ('big','little'):
        candidates['MD5 first4 '+endian]=int.from_bytes(md5[:4],endian)
        candidates['MD5 last4 '+endian]=int.from_bytes(md5[-4:],endian)
    return dict(stored_word=stored,models=[dict(model=k,predicted=v,matches=v==stored) for k,v in candidates.items()])


def relocate(raw,offset,section):
    rows=frame(raw);matched=[(p,name,b) for p,name,b in rows if p==offset]
    require(len(matched)==1 and matched[0][1]=='ZE-NAMEN','Exact street section boundary')
    _,name,payload=matched[0];old_size=len(payload)+20
    require(section[:16]==b'ZE-NAMEN        ' and int.from_bytes(section[16:20],'big')+20==len(section),'Replacement framing')
    require(len(section)%4==0,'Replacement section alignment')
    candidate=raw[:offset]+section+raw[offset+old_size:]
    next_rows=frame(candidate);require(len(next_rows)==len(rows),'Candidate section count')
    delta=len(section)-old_size;inventory=[]
    for (p,name,b),(q,other,c) in zip(rows,next_rows):
        require(name==other and q==p+(delta if p>offset else 0),'Relocation section order/offset')
        if p!=offset:require(b==c,'Unselected section bytes changed')
        inventory.append(dict(name=name,old_offset=p,new_offset=q,old_size=len(b)+20,new_size=len(c)+20,
                              old_sha256=sha(raw[p:p+len(b)+20]),new_sha256=sha(candidate[q:q+len(c)+20]),bytes_unchanged=p!=offset))
    return candidate,inventory


def mmi_facts(raw,count):
    rows=[(p,b) for p,name,b in frame(raw) if name=='ZE-NAMEN-MMI'];require(len(rows)==1,'MMI count')
    offset,b=rows[0];n=lambda at:int.from_bytes(b[at:at+4],'big')
    require(int.from_bytes(b[:2],'big')==2 and n(4)==count and n(12)==3*count,'MMI header/name count')
    start=n(8)-20;require(start>=40 and start+3*count<=len(b),'MMI parent table bounds')
    parents=[int.from_bytes(b[start+3*i:start+3*i+3],'big')&0x3ffff for i in range(count)]
    require(all(v==0x3ffff or v<count for v in parents),'MMI parent name IDs')
    return dict(section_offset=offset,section_sha256=sha(raw[offset:offset+20+len(b)]),parents=parents,
                table_section_offset=start+20,rows=count)


def member_facts(raw):
    models=parse_member(raw);require(repack(models,sha(raw),len(raw))==raw,'Diagnostic parse/repack differs')
    street=next(s for s in models if s.name=='ZE-NAMEN');house=next(s for s in models if s.name=='HAUSNUMMERN')
    vectors=[dict(section_offset=s.offset,section_size=s.payload_size+20,
                  forward_offsets=sorted(parse_vector(raw[s.offset+20:s.offset+20+s.payload_size],s.offset,Part).forwards)) for s in models if s.name=='VEKTORBLOCK']
    b=raw[street.offset:street.offset+20+street.payload_size];inputs=input_from_source(b,vectors)
    refs=[dict(relative_offset=p.offset+20,block=p.value.block,word=p.value.word,width=p.value.width)
          for p in house.parts if p.codec=='house_reference']
    return dict(size=len(raw),sha256=sha(raw),sections=[dict(name=s.name,offset=s.offset,size=s.payload_size+20,sha256=sha(raw[s.offset:s.offset+s.payload_size+20])) for s in models],
                vectors=vectors,xac_header_sha256=sha(raw[:models[0].payload_size+20]),
                street_offset=street.offset,street_input=inputs,
                mmi=mmi_facts(raw,len(inputs['records'])),house=dict(section_offset=house.offset,section_sha256=sha(raw[house.offset:house.offset+20+house.payload_size]),references=refs),
                xac_known_fields={str(at):int.from_bytes(raw[at:at+4],'big') for at in (100,104,108,112,116,120,124,128,132,136,164,168)})


def opaque_inventory(raw,relocations,street_offset,generated):
    models=parse_member(raw);spans=[];targets={}
    for r in relocations:
        if r['old_offset']!=r['new_offset']:
            targets[r['old_offset']]=r['name']+' old member start'
            targets[r['old_offset']+r['old_size']]=r['name']+' old member end'
    old=next(s for s in models if s.offset==street_offset)
    old_bytes=raw[street_offset:street_offset+20+old.payload_size]
    for label,at in [('stream',64),('associations',80)]:
        a=int.from_bytes(old_bytes[at:at+4],'big');b=int.from_bytes(generated[at:at+4],'big')
        if a!=b:targets[street_offset+a]='street old '+label+' member address'
    for section in models:
        for part in section.parts:
            if part.codec!='opaque':continue
            start=section.offset+20+part.offset;size=len(part.encode());end=start+size;coincidences=[]
            # POI bytes remain opaque. This is an address-coincidence inventory
            # for shared non-POI sections, never a POI field interpretation.
            if section.name!='LOCAL POIS':
                for width in (2,4):
                    for at in range(start+(-start%width),end-width+1,width):
                        for endian in ('big','little'):
                            value=int.from_bytes(raw[at:at+width],endian)
                            if value in targets:coincidences.append(dict(offset=at,width=width,endian=endian,value=value,target=targets[value]))
            spans.append(dict(section=section.name,offset=start,size=size,sha256=sha(raw[start:end]),address_coincidences=coincidences))
    return dict(spans=spans,scan='Naturally aligned u16/u32 BE/LE in source-preserved spans, excluding LOCAL POIS; exact moved member-address coincidences only. Packed/unaligned/encoded references are not excluded.',coincidences=sum(len(s['address_coincidences']) for s in spans))


def select_edit(inputs,selection):
    anchors={a['record_index'] for a in inputs['anchors']}
    index=next((i for i,r in enumerate(inputs['records']) if i not in anchors and r['text_bytes'] and all(32<=v<=126 for v in bytes.fromhex(r['text_bytes']))),None)
    require(index is not None,'No eligible non-anchor ASCII text')
    edited=deepcopy(inputs);old=edited['records'][index]['text_bytes'];edited['records'][index]['text_bytes']+=selection['edit']['append_text_bytes']
    return edited,dict(index=index,old_text_bytes=old,new_text_bytes=edited['records'][index]['text_bytes'])


def dependency_contract(before,baseline,edited,relocations):
    require(before['vectors']==baseline['vectors']==edited['vectors'],'Moved graph/descriptor context')
    require(before['xac_known_fields']==baseline['xac_known_fields']==edited['xac_known_fields'],'XAC supported fields changed')
    require(before['house']['references']==baseline['house']['references']==edited['house']['references'],'House relative references changed')
    require(before['mmi']['parents']==baseline['mmi']['parents']==edited['mmi']['parents'],'MMI parent IDs changed')
    return dict(export_allowed=False,footer_locator_update_required=True,supported=['generated street counts/layout/anchor pointers and association framing','unchanged vector bases/descriptors and road targets','unchanged section-relative house indexes/chains and name-indexed MMI parent rows','derived section/member lengths and downstream section relocation for this diagnostic'],
                unresolved=['stale trailing-region locator at section+92 in v19 candidates; footer content/integrity independence remains unresolved','unassigned street/XAC/MMI/header metadata and hidden or packed internal references','collation/search/index semantics for changed text','FLDB allocation/length/unknown directory word and parent archive integrity','ISO extent/manifest regeneration and device validation'],
                moved_sections=[r['name'] for r in relocations if r['old_offset']!=r['new_offset']],
                rationale='Known reader/dependency checks pass; copying opaque bytes and reader acceptance do not satisfy the mutation gate.')


def export_candidate(*args,**kwargs):
    raise ValueError('Street member export refused: footer/integrity, opaque references, search and container/ISO dependencies remain unresolved')


def run(iso,destination,headers_path=Path('outputs/street-edit-v22/headers.json'),selection_path=Path('work/street-edit-selection-v22.json'),freeze_path=Path('work/street-edit-freeze-v22.json')):
    require(not destination.exists(),'Probe output exists')
    plan=json.loads(selection_path.read_bytes());headers=json.loads(headers_path.read_bytes());freeze=json.loads(freeze_path.read_bytes())
    require(headers['selection_sha256']==sha(selection_path.read_bytes()) and freeze['selection_sha256']==sha(selection_path.read_bytes()),'Header/freeze selection binding')
    for p,h in freeze['hashes'].items():require(sha(Path(p).read_bytes())==h,'Frozen file changed: '+p)
    disc=Disc(str(iso))
    try:
        require(disc.verifiedMD5Count==9 and disc.expectedMD5==headers['vendor_md5'],'Source manifest')
        sources=[];outputs={};variants=[]
        for request in headers['rows']:
            item=next(m for m in disc.members if m.name==request['member']);require((item.offset,item.size)==(request['iso_offset'],request['member_size']),'Member location')
            source=disc.read(item.offset,item.size);street=source[request['street_offset']:request['street_offset']+request['street_size']]
            require(street[:100].hex()==request['header_hex'],'Street header changed')
            entry=disc.read(item.directoryOffset,36);require(entry.hex()==request['directory_entry_hex'],'Directory source entry changed')
            sources.append(dict(member=item.name,source_sha256=sha(source),footer=footer_screen(street,request['street_offset'],item.size),directory=directory_screen(source,entry,item.name)))
            if request['role']=='edit':
                original=member_facts(source);inputs=original['street_input'];changed,edit=select_edit(inputs,plan)
                for label,value in [('baseline',inputs),('edited',changed)]:
                    generated=serialize_street(value);audit=audit_generated(generated,value)
                    candidate,relocations=relocate(source,request['street_offset'],generated);facts=member_facts(candidate)
                    filename=label+'.ze.bin';outputs[filename]=generated
                    variants.append(dict(label=label,section_file=filename,section_sha256=sha(generated),section_audit={k:audit[k] for k in ('size','records','anchors','anchor_pointers','regions')},
                                         member=facts,relocations=relocations,footer=footer_screen(generated,request['street_offset'],len(candidate)),directory=directory_screen(candidate,entry,item.name)))
                contract=dependency_contract(original,variants[0]['member'],variants[1]['member'],variants[1]['relocations'])
                opaque=opaque_inventory(source,variants[1]['relocations'],request['street_offset'],outputs['edited.ze.bin'])
                try:export_candidate(source,variants,contract)
                except ValueError as e:refusal=str(e)
                else:raise ValueError('Export unexpectedly admitted')
        result=dict(selection_sha256=sha(selection_path.read_bytes()),freeze_sha256=sha(freeze_path.read_bytes()),headers_sha256=sha(headers_path.read_bytes()),
                    verified_manifest_files=disc.verifiedMD5Count,vendor_md5=disc.expectedMD5,sources=sources,original=original,edit=edit,variants=variants,
                    contract=contract,opaque_inventory=opaque,export_refusal=refusal,candidate_members_written=False,scope='In-memory diagnostic only; source/archive/ISO untouched')
        destination.mkdir(parents=True)
        for filename,raw in outputs.items():(destination/filename).write_bytes(raw)
        (destination/'report.json').write_bytes(encode(result));print('Edit',edit['index'],'baseline/member size',variants[0]['member']['size'],'edited',variants[1]['member']['size'],'export refused')
    finally:disc.close()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('iso',type=Path);p.add_argument('destination',type=Path)
    a=p.parse_args();run(a.iso,a.destination)
