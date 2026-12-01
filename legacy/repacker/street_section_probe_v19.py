"""Standalone generated street batches; freeze before reused source scoring."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from ntg1.core import Disc
from member_repacker import parse_associations, Part
from name_repacker import parse_names
from vector_repacker import parse_vector
from street_section_encoder_v19 import serialize_street
from street_section_fixtures_v19 import synthetic_cases

DEPENDENCIES = ('work/street_section_encoder_v19.py', 'work/street_section_fixtures_v19.py', 'work/street_section_probe_v19.py', 'work/street-section-v18-evidence.json', 'work/street_section_encoder.py', 'work/street_section_fixtures.py', 'work/street_section_probe.py',
                'work/member_repacker.py', 'work/name_repacker.py', 'work/vector_repacker.py', 'ntg1/core.py',
                'ntg1/directory.py', 'ntg1/geometry.py', 'work/street-section-contract-v19.json')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()


def input_from_source(raw, vectors):
    payload = raw[20:]
    def n(at):return int.from_bytes(payload[at:at + 4], 'big')
    def region(at):return payload[n(at) - 20:n(at) - 20 + n(at + 4)]
    dictionary, words, stream = region(32), region(20), region(44)
    models, _, names, _ = parse_names(words, dictionary, stream)
    rows = [dict(text_bytes=n['text'].encode('latin1').hex(), area=r.area, b5=r.b5, tag=r.tag,
                 trailer=None if r.trailer is None else str(r.trailer), trailer_width=r.trailer_width) for r,n in zip(models.records,names)]
    reset_starts = {n['byteStart']:i for i,(r,n) in enumerate(zip(models.records,names)) if r.reuse == 0}
    anchor_bytes = region(8)
    anchors = [dict(record_index=reset_starts[int.from_bytes(anchor_bytes[at + 8:at + 12], 'big')], key_hex=anchor_bytes[at:at + 8].hex()) for at in range(0,len(anchor_bytes),12)]
    associations = parse_associations(payload,n(60) - 20,n(64),len(rows),[v['section_offset'] for v in vectors],[v['section_size'] for v in vectors])
    groups = [dict(block=g.block, unknown_word=int.from_bytes(g.unknown,'big'), entries=[{'name_id' if marker else 'forward_offset':v} for marker,v in g.entries]) for g in associations.groups]
    return dict(records=rows, anchors=anchors, dictionary_bytes=dictionary.hex(), reserved_word=int.from_bytes(payload[2:4],'big'),
                header_words=[n(at) for at in (68,72,76)], stream_record_word=n(40), groups=groups,vectors=vectors,
                footer_bytes=raw[n(60) + n(64):].hex())


def run(destination, stage, iso, contract_path=Path('work/street-section-contract-v19.json'), freeze_path=Path('work/street-section-freeze-v19.json')):
    if destination.exists():raise ValueError('Destination exists')
    contract = json.loads(contract_path.read_bytes())
    failed = contract['previous_failed_trial']
    if sha(Path(failed['path']).read_bytes()) != failed['sha256']:raise ValueError('Previous failed evidence changed')
    prior_path = Path(contract['prior_evidence']['path'])
    if sha(prior_path.read_bytes()) != contract['prior_evidence']['sha256']:raise ValueError('Prior evidence changed')
    if stage == 'source':
        freeze = json.loads(freeze_path.read_bytes())
        for p,h in freeze['hashes'].items():
            if sha(Path(p).read_bytes()) != h:raise ValueError('Frozen file changed: ' + p)
        if sha(contract_path.read_bytes()) != freeze['contract_sha256'] or iso is None:raise ValueError('Source contract/ISO')
    disc = Disc(str(iso)) if stage == 'source' else None
    try:
        requests, outputs, cases = [], {}, []
        if disc:
            if disc.verifiedMD5Count != 9 or disc.expectedMD5 != contract['vendor_md5']:raise ValueError('Source manifest admission')
            for r in contract['source_cohort']:
                item = next(m for m in disc.members if m.name == r['member']);sections = disc.inspect(item).sections
                if (item.offset,item.size) != (r['iso_offset'],r['member_size']):raise ValueError('Source location')
                vectors = []
                for s in sections:
                    if s.name == 'VEKTORBLOCK':
                        model = parse_vector(disc.read(item.offset + s.offset + 20,s.size - 20),s.offset,Part)
                        vectors.append(dict(section_offset=s.offset,section_size=s.size,forward_offsets=sorted(model.forwards)))
                for offset in r['section_offsets']:
                    s = next(s for s in sections if s.name == 'ZE-NAMEN' and s.offset == offset)
                    source = disc.read(item.offset + s.offset,s.size)
                    if source[:100].hex() != r['headers'][str(offset)]:raise ValueError('Source header changed')
                    requests.append(dict(id=item.name,input=input_from_source(source,vectors),source=source,offset=offset))
        else:
            requests = synthetic_cases()
            if [c['id'] for c in requests] != contract['synthetic_cases']:raise ValueError('Synthetic inventory')
        for request in requests:
            raw = serialize_street(request['input']);case_id = request['id']
            if input_from_source(raw,request['input']['vectors']) != request['input']:raise ValueError('Generated logical readback differs')
            c = dict(id=case_id, input=request['input'], section_file=case_id + '.generated.ze.bin', section_sha256=sha(raw), size=len(raw),
                     records=len(request['input']['records']), anchors=len(request['input']['anchors']), input_readback_equal=True)
            outputs[c['section_file']] = raw
            if disc:
                source=request['source'];c.update(source_file=case_id + '.source.ze.bin', source_sha256=sha(source), source_size=len(source),source_section_offset=request['offset'], generated_byte_equal_source=source == raw)
                outputs[c['source_file']] = source
            cases.append(c)
        report = dict(stage=stage,contract_sha256=sha(contract_path.read_bytes()),cases=cases,implementation_files={p:sha(Path(p).read_bytes()) for p in DEPENDENCIES},
                      verified_manifest_files=disc.verifiedMD5Count if disc else None, scope='standalone alternative storage; explicit dependencies; production edits blocked')
        if disc:report.update(vendor_md5=disc.expectedMD5,freeze_sha256=sha(freeze_path.read_bytes()))
        outputs['batch.json']=encode(report);destination.mkdir(parents=True)
        for name,data in outputs.items():(destination/name).write_bytes(data)
        print(stage,'generated',len(cases),'sections;',sum(c['records'] for c in cases),'names;',sum(c['size'] for c in cases),'bytes')
    finally:
        if disc:disc.close()


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('destination',type=Path);p.add_argument('--stage',choices=('synthetic','source'),required=True);p.add_argument('--iso',type=Path)
    a=p.parse_args();run(a.destination,a.stage,a.iso)
