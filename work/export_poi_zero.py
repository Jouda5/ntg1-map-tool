"""Export the fixed v36 cohort without decoding reserved POI records."""
import argparse
import hashlib
import json
import sys
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'webapp'))
from ntg.core import Disc


def export(iso,selection_path,destination):
    if destination.exists():raise FileExistsError(destination)
    selection_raw=selection_path.read_bytes();selection=json.loads(selection_raw)
    disc=Disc(str(iso))
    try:
        destination.mkdir()
        members=[]
        for request in selection['members']:
            item=next(m for m in disc.members if m.name==request['member'])
            inspection=disc.inspect(item)
            if inspection.consumed!=item.size:raise ValueError('Member framing')
            raw=disc.read(item.offset,item.size)
            with (destination/(item.name+'.bin')).open('xb') as out:out.write(raw)
            members.append(dict(request,member_iso_offset=item.offset,member_size=item.size,
                                member_sha256=hashlib.sha256(raw).hexdigest(),
                                sections=[asdict(s) for s in inspection.sections]))
        manifest={'iso':disc.path,'verified_manifest_files':disc.verifiedMD5Count,'vendor_md5':disc.expectedMD5,
                  'selection_sha256':hashlib.sha256(selection_raw).hexdigest(),'members':members}
        with (destination/'manifest.json').open('x') as out:json.dump(manifest,out,indent=2,sort_keys=True)
        print(f'Exported {len(members)} members; {disc.verifiedMD5Count} vendor MD5 payloads verified')
    finally:disc.close()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('iso','selection','destination'):p.add_argument(name,type=Path)
    a=p.parse_args();export(a.iso,a.selection,a.destination)
