"""v35 verified-source POI fixtures and global vector-header directory.

No selected POI records are decoded here. Duplicate vector IDs must have exactly
identical bytes; physical copies are retained, not silently overwritten.
"""
import argparse
import hashlib
import json
import sys
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'webapp'))
from ntg.core import Disc


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def export(iso, selection_path, destination):
    if destination.exists():raise FileExistsError(destination)
    selection_raw=selection_path.read_bytes();selection=json.loads(selection_raw)
    disc=Disc(str(iso))
    try:
        destination.mkdir()
        members=[]
        for request in selection['members']:
            item=next(m for m in disc.members if m.name==request['member'])
            inspection=disc.inspect(item)
            if inspection.consumed!=item.size:raise ValueError('Incomplete member')
            raw=disc.read(item.offset,item.size)
            with (destination/(item.name+'.bin')).open('xb') as out:out.write(raw)
            members.append(dict(request,member_iso_offset=item.offset,member_size=item.size,
                                member_sha256=digest(raw),sections=[asdict(s) for s in inspection.sections]))
        catalog={};copies=0
        for item in sorted(disc.members,key=lambda m:m.name):
            if item.kind not in ('xac','b'):continue
            for section in disc.inspect(item).sections:
                if section.name!='VEKTORBLOCK':continue
                raw=disc.read(item.offset+section.offset,section.size)
                if len(raw)<56 or int.from_bytes(raw[20:22],'big')!=3:raise ValueError('Vector header')
                block_id=int.from_bytes(raw[52:54],'big');key=str(block_id);h=digest(raw)
                copy={'member':item.name,'member_iso_offset':item.offset,'section_offset':section.offset,
                      'iso_offset':item.offset+section.offset,'size':section.size}
                if key in catalog:
                    if catalog[key]['sha256']!=h:raise ValueError('Conflicting global vector copies')
                    copies+=1;catalog[key]['copies'].append(copy)
                else:catalog[key]={'id':block_id,'sha256':h,'copies':[copy]}
        with (destination/'vectors.json').open('x') as out:json.dump(catalog,out,sort_keys=True)
        manifest={'iso':disc.path,'iso_size':disc.size,'verified_manifest_files':disc.verifiedMD5Count,
                  'vendor_md5':disc.expectedMD5,'selection_sha256':digest(selection_raw),'members':members,
                  'vectors_sha256':digest((destination/'vectors.json').read_bytes()),
                  'global_vector_ids':len(catalog),'identical_duplicate_copies':copies}
        with (destination/'manifest.json').open('x') as out:json.dump(manifest,out,indent=2,sort_keys=True)
        print(json.dumps({k:manifest[k] for k in ('verified_manifest_files','global_vector_ids','identical_duplicate_copies')}))
    finally:disc.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('iso','selection','destination'):parser.add_argument(name,type=Path)
    a=parser.parse_args();export(a.iso,a.selection,a.destination)
