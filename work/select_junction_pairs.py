"""Freeze v23 selection before numerical evaluation; verified catalog names only."""
import hashlib
import json
import re
from pathlib import Path


def main():
    old = json.loads(Path('work/side-minimum-selection-v22.json').read_text())
    reports = list(old['exclusion_report_sha256']) + ['side-minimum-validation-v22.json']
    hashes, excluded = {}, set()

    def collect(obj):
        if isinstance(obj, str) and re.fullmatch(r'ED722_\w+_1\.xac', obj):
            excluded.add(obj)
        elif isinstance(obj, dict):
            for value in obj.values():
                collect(value)
        elif isinstance(obj, list):
            for value in obj:
                collect(value)

    for name in reports:
        data = Path('outputs', name).read_bytes()
        hashes[name] = hashlib.sha256(data).hexdigest()
        collect(json.loads(data))
    data = Path('outputs/junction-pair-catalog-v23.json').read_bytes()
    catalog = json.loads(data)
    if catalog['verified_manifest_files'] != 9 or catalog['iso'] != old['iso']:
        raise ValueError('Unverified or different catalog source')
    detailed = sorted(m for m in catalog['members'] if m.endswith('_1.xac'))
    fresh = [m for i, m in enumerate(detailed) if i % 61 == 19 and m not in excluded]
    out = {'iso': old['iso'], 'fresh_members': fresh,
           'regression_members': old['regression_members'], 'excluded_members': sorted(excluded),
           'exclusion_report_sha256': hashes, 'catalog_sha256': hashlib.sha256(data).hexdigest(),
           'rule': 'Sorted verified detailed-member index mod 61 == 19, excluding prior local/discovery/junction/side-minimum cohorts. Pair mean floor((incoming low3 + later incidence low3)/2) before auxiliary table lookup; maximum over physical descriptors after target, clamped below by common path factor. Frozen before fresh numerical evaluation. Index residue 17 was already entirely excluded, so residue 19 was chosen using catalog membership only.',
           'short_control_rule': 'No destination side links, at least 8 interior links, all interior lengths in (0,12] metres, identical expanded attributes on all interior and boundary links; no residual selection.'}
    path = Path('work/junction-pair-selection-v23.json')
    # Keep the originally frozen selection on reruns; differences require review.
    text = json.dumps(out, indent=2) + '\n'
    if path.exists() and path.read_text() != text and json.loads(path.read_text())['fresh_members']:
        raise ValueError('Frozen selection changed')
    path.write_text(text)
    print('Frozen:', len(fresh), 'fresh members;', len(excluded), 'excluded')


if __name__ == '__main__':
    main()
