"""Export v34 member and graph fixtures after verified-source admission.

Only vector geometry is decoded here; reserved POI records remain uninspected.
Uses a new directory and refuses every overwrite.
"""
import argparse
import hashlib
import json
import sys
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'webapp'))
from ntg.core import Disc
from ntg.geometry import GeometryDecoder, DecodedMap, MapRecord, MapEdge


def export(iso, selection_path, destination):
    selection_raw=selection_path.read_bytes()
    selection=json.loads(selection_raw)
    if destination.exists():
        raise FileExistsError(destination)
    disc=Disc(str(iso))
    try:
        destination.mkdir()
        members=[]
        for request in selection['members']:
            item=next(m for m in disc.members if m.name==request['member'])
            inspection=disc.inspect(item)
            if inspection.consumed!=item.size:
                raise ValueError('Incomplete member framing')
            raw=disc.read(item.offset,item.size)
            with (destination/(item.name+'.bin')).open('xb') as out:out.write(raw)
            member=dict(request,member_iso_offset=item.offset,member_size=item.size,
                        member_sha256=hashlib.sha256(raw).hexdigest(),sections=[asdict(s) for s in inspection.sections])
            members.append(member)
            vectors=[s for s in inspection.sections if s.name=='VEKTORBLOCK']
            graph=DecodedMap()
            for section in vectors:
                part=GeometryDecoder.block(raw[section.offset+20:section.offset+section.size],section.offset)
                base=len(graph.points)
                graph.points.extend(part.points)
                graph.edges.extend(MapEdge(from_=e.from_+base,to=e.to+base,recordOffset=e.recordOffset) for e in part.edges)
                graph.records.extend(MapRecord(nodeIndex=r.nodeIndex,sectionOffset=r.sectionOffset,recordOffset=r.recordOffset,
                                               coordinateWords=r.coordinateWords,words=r.words,
                                               pointIndex=r.pointIndex+base if r.pointIndex is not None else None) for r in part.records)
            GeometryDecoder.topology(graph,[s.offset for s in vectors])
            geometry={'member':item.name,'member_sha256':member['member_sha256'],
                      'edges':[{'offset':e.recordOffset,'a':[graph.points[e.from_].x,graph.points[e.from_].y],
                                'b':[graph.points[e.to].x,graph.points[e.to].y]}
                               for e in sorted(graph.edges,key=lambda e:e.recordOffset)]}
            with (destination/(item.name+'.geometry.json')).open('x') as out:json.dump(geometry,out,sort_keys=True)
        manifest={'iso':disc.path,'iso_size':disc.size,'verified_manifest_files':disc.verifiedMD5Count,
                  'vendor_md5':disc.expectedMD5,'selection_sha256':hashlib.sha256(selection_raw).hexdigest(),'members':members}
        with (destination/'manifest.json').open('x') as out:json.dump(manifest,out,indent=2,sort_keys=True)
        print(f'Exported {len(members)} members after {disc.verifiedMD5Count} manifest checks; no POI records decoded')
    finally:
        disc.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('iso',type=Path);parser.add_argument('selection',type=Path);parser.add_argument('destination',type=Path)
    args=parser.parse_args();export(args.iso,args.selection,args.destination)
