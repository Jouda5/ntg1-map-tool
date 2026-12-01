"""Exact fixed-rename byte/dependency ledger; no changed-member export API."""
from hashlib import sha256
from collections import Counter
from member_repacker import frame
from street_edit_audit import relocate
from verify_street_dictionary import audit as audit_street


def digest(raw):return sha256(raw).hexdigest()


def require(value,message):
    if not value:raise ValueError(message)


def views(source,sections):
    require(set(sections)=={'baseline','edited'},'Exactly the two saved variants')
    streets=[(p,len(payload)+20) for p,name,payload in frame(source) if name=='ZE-NAMEN']
    require(len(streets)==1,'Exactly one source street section')
    offset,_=streets[0];result={'original':source};relocations={}
    for label,section in sections.items():result[label],relocations[label]=relocate(source,offset,section)
    return result,relocations


def ledger(source,sections,prior):
    buffers,relocations=views(source,sections)
    require(digest(source)==prior['original']['sha256'],'Frozen source member identity')
    rows=frame(source);section_rows=[]
    for ordinal,(offset,name,payload) in enumerate(rows):
        original=source[offset:offset+20+len(payload)]
        entry=dict(ordinal=ordinal,name=name,source=dict(offset=offset,size=len(original),sha256=digest(original)),variants={})
        for label in ('baseline','edited'):
            moved=relocations[label][ordinal]
            target=buffers[label][moved['new_offset']:moved['new_offset']+moved['new_size']]
            require(moved['name']==name and moved['old_offset']==offset,'Relocation frame identity')
            require(name=='ZE-NAMEN' or target==original,'Unselected section changed')
            entry['variants'][label]=dict(offset=moved['new_offset'],size=len(target),sha256=digest(target),
                                         bytes_unchanged=target==original,delta=moved['new_offset']-offset)
        section_rows.append(entry)
    require(sum(row['source']['size'] for row in section_rows)==len(source),'Complete source byte partition')
    for label in ('baseline','edited'):
        before=next(row for row in prior['variants'] if row['label']==label)
        require(relocations[label]==before['relocations'],'Complete prior relocation agreement')
        require((len(buffers[label]),digest(buffers[label]))==(before['member']['size'],before['member']['sha256']),
                'Complete prior candidate identity')
        require(audit_street(sections[label],before['member']['street_input'])==before['section_audit'],
                'Independent complete current street audit')
    opaque=[];totals=Counter()
    for span in prior['opaque_inventory']['spans']:
        start,size=span['offset'],span['size'];raw=source[start:start+size]
        require(digest(raw)==span['sha256'],'Frozen complete opaque range identity')
        owners=[i for i,(at,name,payload) in enumerate(rows) if at+20<=start and start+size<=at+20+len(payload)]
        require(len(owners)==1,'Opaque source ownership');ordinal=owners[0];at,name,_=rows[ordinal]
        require(name==span['section'] and name!='ZE-NAMEN','Opaque partition scope')
        translated={}
        for label in ('baseline','edited'):
            moved=relocations[label][ordinal]['new_offset']+start-at
            require(buffers[label][moved:moved+size]==raw,'Opaque relocated bytes changed')
            translated[label]=moved
        opaque.append(dict(section=name,section_ordinal=ordinal,source_offset=start,size=size,sha256=digest(raw),
                           variant_offsets=translated,all_consumer_independence_proven=False))
        totals[name]+=size
    require(len(opaque)==194 and sum(s['size'] for s in opaque)==5682,'Complete declared legacy opaque partition')
    changes=[]
    street_offset=prior['original']['street_offset'];old_size=len(next(payload for at,name,payload in rows if name=='ZE-NAMEN'))+20
    ze=source[street_offset:street_offset+old_size]
    for label in ('baseline','edited'):
        new=sections[label]
        header=[]
        for at,width in [(16,4),(20,2),(22,2)]+[(p,4) for p in range(24,100,4)]:
            left=int.from_bytes(ze[at:at+width],'big');right=int.from_bytes(new[at:at+width],'big')
            header.append(dict(offset=at,width=width,source=left,generated=right,changed=left!=right))
        before=next(row for row in prior['variants'] if row['label']==label)
        spans=before['section_audit']['spans'];cursor=0
        for span in spans:
            require(span['offset']==cursor and span['size']>0,'Complete generated street byte partition')
            cursor+=span['size'];require(digest(new[span['offset']:cursor])==span['sha256'],'Street partition digest')
        require(cursor==len(new),'Complete generated street extent')
        changes.append(dict(variant=label,member_bytes=len(buffers[label]),member_sha256=digest(buffers[label]),
                            street_offset=street_offset,street_bytes=len(new),street_header=header,
                            generated_street_spans=spans,
                            generated_street_bytes=before['section_audit']['generated_bytes'],
                            supplied_street_bytes=before['section_audit']['supplied_bytes']))
    return dict(schema='fixed-rename-dependency-ledger-v41',source_bytes=len(source),source_sha256=digest(source),
                sections=section_rows,variants=changes,legacy_opaque_spans=opaque,
                legacy_opaque_bytes_by_section=dict(totals),legacy_opaque_bytes=5682,
                affected_member_section='ZE-NAMEN',unselected_sections_byte_exact=True,
                complete_member_byte_partition=True,complete_generated_street_partitions=True,
                legacy_opaque_partition_preserved=True,all_consumer_independence_proven=False,
                allocation_or_integrity_admitted=False,export_allowed=False)
