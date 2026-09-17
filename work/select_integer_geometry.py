"""Freeze a new cohort after discovery; preserve existing frozen selections."""
import hashlib
import json
from pathlib import Path


def main():
    b=Path('work/integer-cost-selection-v24.json').read_bytes();old=json.loads(b)
    excluded=set(old['excluded_members']+old['fresh_members']+old['regression_members'])
    catalog_bytes=Path('outputs/junction-pair-catalog-v23.json').read_bytes();catalog=json.loads(catalog_bytes)
    assert catalog['verified_manifest_files']==9 and catalog['iso']==old['iso']
    names=sorted(n for n in catalog['members'] if n.endswith('_1.xac'))
    fresh=[n for i,n in enumerate(names) if i%61==23 and n not in excluded]
    assert fresh
    paths=['outputs/integer-geometry-v25.json','outputs/fixed-scale-v25.json','work/fixed_scale_probe.py','explorer/Sources/NativeIntegerGeometry.swift']
    out=dict(iso=old['iso'],fresh_members=fresh,regression_members=old['regression_members'],excluded_members=sorted(excluded),
             previous_selection_sha256=hashlib.sha256(b).hexdigest(),catalog_sha256=hashlib.sha256(catalog_bytes).hexdigest(),
             input_sha256={p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in paths},
             rule='Sorted verified detailed member index mod 61 == 23, excluding all previous integer/local cohorts. Frozen native-Y-unit candidate: X displacement times (125/81)*cos(edge mean Y*9e-6 degrees), symmetric nearest integer X, unchanged integer delta Y, nearest integer Euclidean edge length, nearest integer absolute heading, summed circular heading differences. No side links, uniform coefficients, zero length exponent. Discovery selects this fixed candidate; fresh values never tune it.')
    path=Path('work/integer-geometry-selection-v25.json');text=json.dumps(out,indent=2)+'\n'
    if path.exists() and path.read_text()!=text:raise ValueError('Frozen selection changed')
    path.write_text(text)
    print('Frozen',len(fresh),'fresh members')


if __name__=='__main__':main()
