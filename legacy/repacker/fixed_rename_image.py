"""Emit only the frozen ED722 Vatican rename into a new, preimage-checked ISO.

The public profile is pinned to its completed dependency checkpoint. The older
member reconstruction writer and its original-size/SHA guards stay unchanged.
"""
from hashlib import sha256, md5
import json
import os
from pathlib import Path
import shutil
from byte_patch import Patch, overlay, validate

PARENT = Path('outputs/rea-image-layout-2026-10-27/manifest.json')
PARENT_SHA256 = '3ea18fae6590229e8548de823ae0b3fc002baebe2d7512fb0063733a5ade6831'
SPEC = Path('outputs/rea-image-layout-2026-10-27/writer-specification.json')
MEMBER_SHA256 = 'a73b5a99f8d1e51a3c9c694d8e3376974f1e597744699477f04ccb261bfb4dd3'
CHUNK = 4*1024*1024


def need(ok, message):
    if not ok:
        raise ValueError(message)


def _check_member(member):
    need(len(member) == 12136 and sha256(member).hexdigest() == MEMBER_SHA256,
         'Unsupported mutation: only the frozen Vatican rename is admitted')


def profile():
    raw = PARENT.read_bytes()
    need(sha256(raw).hexdigest() == PARENT_SHA256, 'Pinned image-dependency checkpoint identity')
    for binding in json.loads(raw)['bindings']:
        data = Path(binding['path']).read_bytes()
        need(len(data) == binding['bytes'] and sha256(data).hexdigest() == binding['sha256'],
             'Frozen image dependency '+binding['path'])
    from rename_dependency_ledger_v41 import views
    from fldb_member_crc import encode
    declaration = json.loads(Path('outputs/rea-member-loader-2026-10-22/declaration.json').read_text())
    original = Path(declaration['source_member']).read_bytes()
    members, _ = views(original, {key:Path(value).read_bytes() for key,value in declaration['variants'].items()})
    member = members['edited']
    _check_member(member)
    spec = json.loads(SPEC.read_text())
    acquisition = json.loads(Path('outputs/rea-image-layout-2026-10-27/acquisition-trial-1.json').read_text())
    padding = bytes.fromhex(acquisition['selected']['padding_hex'])
    patches = []
    for row in spec['patches']:
        if row['label'] == 'frozen edited whole member':
            before = original+padding[:len(member)-len(original)]
            after = member
            need(sha256(before).hexdigest() == row['before_sha256']
                 and sha256(after).hexdigest() == row['after_sha256'], 'Exact selected member preimage and output')
        else:
            before, after = bytes.fromhex(row['before_hex']), bytes.fromhex(row['after_hex'])
        need(len(before) == row['bytes'], 'Exact frozen patch width')
        patches.append(Patch(row['offset'], before, after))
    patches = validate(patches, spec['source']['bytes'])
    need(len(patches) == 4 and encode(member) == next(p.after for p in patches if p.offset == 16659924),
         'Four exact patches and generated firmware CRC')
    return spec, patches


def _identity(stat):
    return stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns


def _checked_copy(source_path, destination, patches, expected_source_sha256, size,
                  carrier=None, expected_carrier_md5=None):
    source_path, destination = Path(source_path), Path(destination)
    need(source_path.resolve() != destination.resolve(), 'Source and destination must differ')
    need(not os.path.lexists(destination), 'Destination already exists; overwrite is refused')
    need(destination.parent.is_dir(), 'Destination parent must exist')
    patches = validate(patches, size)
    need(shutil.disk_usage(destination.parent).free >= size+16*1024*1024, 'Insufficient free space for separate image')
    created_identity = None
    with source_path.open('rb') as source:
        initial = os.fstat(source.fileno())
        need(initial.st_size == size, 'Exact source image length required')
        before_hash, after_hash, carrier_hash = sha256(), sha256(), md5()
        offset = 0
        while offset < size:
            raw = source.read(min(CHUNK, size-offset))
            need(raw, 'Short source preflight read')
            changed = overlay(raw, offset, patches)
            before_hash.update(raw)
            after_hash.update(changed)
            if carrier is not None:
                low, high = max(offset, carrier[0]), min(offset+len(raw), carrier[0]+carrier[1])
                if low < high:
                    carrier_hash.update(changed[low-offset:high-offset])
            offset += len(raw)
        need(before_hash.hexdigest() == expected_source_sha256, 'Source SHA256 differs from the admitted source')
        need(_identity(initial) == _identity(os.fstat(source.fileno())), 'Source changed during preflight')
        if carrier is not None:
            need(carrier_hash.hexdigest() == expected_carrier_md5, 'Generated carrier MD5 differs from the proved dependency')
        expected_output = after_hash.hexdigest()
        source.seek(0)
        try:
            descriptor = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(descriptor, 'wb') as output:
                created_identity = _identity(os.fstat(output.fileno()))[:2]
                source_hash, output_hash = sha256(), sha256()
                offset = 0
                while offset < size:
                    raw = source.read(min(CHUNK, size-offset))
                    need(raw, 'Short source emission read')
                    changed = overlay(raw, offset, patches)
                    output.write(changed)
                    source_hash.update(raw)
                    output_hash.update(changed)
                    offset += len(raw)
                output.flush()
                os.fsync(output.fileno())
                need(os.fstat(output.fileno()).st_size == size, 'Output image size differs from source')
            need(_identity(initial) == _identity(os.fstat(source.fileno()))
                 and source_hash.hexdigest() == expected_source_sha256, 'Source changed during emission')
            need(output_hash.hexdigest() == expected_output, 'Emitted image differs from complete preflight')
        except Exception:
            if created_identity is not None and destination.exists():
                if _identity(destination.stat())[:2] == created_identity:
                    destination.unlink()
            raise
    return dict(source=str(source_path.resolve()), destination=str(destination.resolve()),
                source_sha256=expected_source_sha256, output_sha256=expected_output,
                bytes=size, patches=[dict(offset=p.offset, bytes=len(p.before),
                    before_sha256=sha256(p.before).hexdigest(), after_sha256=sha256(p.after).hexdigest()) for p in patches],
                expected_changed_bytes=sum(sum(a != b for a,b in zip(p.before,p.after)) for p in patches),
                source_unchanged=True, separate_image_emitted=True,
                independent_validation_complete=False, device_acceptance=False)


def run(destination=None, source_path=None):
    spec, patches = profile()
    destination = Path(destination or spec['destination_suggestion'])
    source_path = Path(source_path or spec['source']['path'])
    return _checked_copy(source_path, destination, patches, spec['source']['sha256'], spec['source']['bytes'],
                         carrier=(16650240, 133203968), expected_carrier_md5=spec['expected_carrier_md5'])


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--destination')
    parser.add_argument('--source')
    parser.add_argument('--report', required=True)
    args = parser.parse_args()
    need(not os.path.lexists(args.report), 'Report destination exists')
    report = run(args.destination, args.source)
    with Path(args.report).open('x') as handle:
        json.dump(report, handle, indent=2)
        handle.write('\n')
    print(json.dumps({key:report[key] for key in ('destination','output_sha256','bytes','expected_changed_bytes')}))
