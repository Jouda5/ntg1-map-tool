"""v38 source tile/name-header controls; no global POI record decoding."""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'webapp'))
from ntg.core import Disc
from ntg.directory import TileDirectory


def export(iso):
    disc=Disc(iso)
    try:
        directory=TileDirectory.decode(disc);members={}
        for item in disc.members:
            if item.name not in directory.memberTiles:continue
            header=disc.read(item.offset,100);tables=[]
            for section in disc.inspect(item).sections:
                if section.name!='ZE-NAMEN':continue
                raw=disc.read(item.offset+section.offset+20,68)
                if int.from_bytes(raw[:2],'big')!=2:raise ValueError('Name header version')
                tables.append({'section_offset':section.offset,'section_size':section.size,
                               'header_iso_offset':item.offset+section.offset+20,'header_hex':raw.hex(),
                               'declared_names':int.from_bytes(raw[16:20],'big')})
            members[item.name]={'tile_id':directory.memberTiles[item.name],'member_iso_offset':item.offset,
                                'member_size':item.size,'member_header_hex':header.hex(),'name_tables':tables}
        return {'analysis':'0.38','iso':disc.path,'verified_manifest_files':disc.verifiedMD5Count,
                'vendor_md5':disc.expectedMD5,'neighbor_section_iso_offset':directory.sourceOffset,
                'neighbors':directory.neighbors,'members':members}
    finally:disc.close()


if __name__=='__main__':
    destination=Path(sys.argv[2])
    if destination.exists():raise FileExistsError(destination)
    result=export(sys.argv[1])
    with destination.open('x') as out:json.dump(result,out,sort_keys=True)
    print(f"{len(result['members'])} member headers; {len(result['neighbors'])} source tile IDs; no POI records decoded")
