"""Generate reviewable length/CRC row candidates for the saved fixed rename.

Reads retained metadata and member fixtures only. It writes no container or ISO;
allocation and overall image admission remain separate existing gates.
"""
from hashlib import sha256
import json
from pathlib import Path
import fldb_member_crc as crc
from rename_dependency_ledger_v41 import views


def build(catalog,member_declaration):
    catalog=json.loads(Path(catalog).read_text())['catalog'];d=json.loads(Path(member_declaration).read_text())
    source=Path(d['source_member']).read_bytes();members,_=views(source,{k:Path(v).read_bytes() for k,v in d['variants'].items()})
    name=b'ED722_VA01_1.xac';matches=[]
    for container in catalog['containers']:
        header=bytes.fromhex(container['header_hex']);table=bytes.fromhex(container['directory_hex']);stride=int.from_bytes(header[16:20],'little')
        if stride!=36:continue
        for at in range(0,len(table),stride):
            row=table[at:at+stride]
            if row[8:32].split(b'\0',1)[0]==name:matches.append((container,header,at//stride,row))
    if len(matches)!=1:raise ValueError('One retained source directory association required')
    container,header,index,row=matches[0]
    if len(source)!=int.from_bytes(row[4:8],'little') or not crc.verify(source,row[32:36]):
        raise ValueError('Original source body/length/CRC must match retained row')
    address=container['offset']+int.from_bytes(header[:4],'little')+index*36
    old_sectors=(len(source)+2047)//2048;updates=[]
    for label,member in members.items():
        candidate=bytearray(row);candidate[4:8]=len(member).to_bytes(4,'little');candidate[32:36]=crc.encode(member)
        updates.append(dict(variant=label,member_bytes=len(member),member_sha256=sha256(member).hexdigest(),
                            before_row_hex=row.hex(),candidate_row_hex=bytes(candidate).hex(),crc_u32=crc.calculate(member),
                            generated_crc_hex=candidate[32:36].hex(),read_sectors=(len(member)+2047)//2048,
                            read_sector_budget_unchanged=(len(member)+2047)//2048==old_sectors))
    return dict(schema='fixed-rename-crc-dependency',member=name.decode('ascii'),container=container['name'],
                directory_row=index,directory_row_iso_offset=address,member_container_offset=int.from_bytes(row[:4],'little'),
                supported_generated_fields=['little-endian member length at row+4','little-endian firmware CRC at row+32'],
                updates=updates,allocation_admitted=False,container_export_allowed=False,image_export_allowed=False,
                remaining='Required source extent ownership/allocation, remaining exact-edit dependencies, container/manifest/image accounting and both-viewer readback. An unchanged sector count alone does not admit allocation.')


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('output');a=p.parse_args()
    r=build('outputs/consumer-inventory-v109/verification.json','outputs/rea-member-loader-2026-10-22/declaration.json')
    with Path(a.output).open('x') as handle:json.dump(r,handle,indent=2);handle.write('\n')
    print(json.dumps({k:v for k,v in r.items() if k!='updates'}))
