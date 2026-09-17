"""Retain all v23 ordering/equal-reciprocal controls and short paths for v24."""
import hashlib
import json
from pathlib import Path


def main():
    a=Path('outputs/junction-pair-validation-v23.json').read_bytes()
    b=Path('outputs/junction-pair-verification-v23.json').read_bytes()
    audit,verified=json.loads(a),json.loads(b)
    assert audit['verified_manifest_files']==9 and hashlib.sha256(a).hexdigest()==verified['input_sha256']
    fresh=set(audit['selection']['fresh_members']);requests={}
    def add(r,reason):
        key=(r['member'],r['source'],r['target'],tuple(r['prefix']))
        if key in requests:
            requests[key]['reason']+=';'+reason
        else:
            requests[key]={k:r[k] for k in ('member','source','target','prefix')}
            requests[key]['reason']=reason
    for r in verified['post_audit_last_descriptor_controls']:add(r,'last_descriptor_vs_suffix_maximum')
    for r in verified['de1w_regressions']:add(r,'de1w_unresolved_cost_difference')
    for r in audit['retained']:
        if r['member'] in fresh and r['pair_factor']!=r['base_factor'] and r['prefix'][1]==r['reverse_prefix'][1]:
            add(r,'changed_equal_reciprocal')
    for r in audit['short_controls']:add(r,'short_uniform_attribute_path')
    out={'iso':audit['iso'],'verified_manifest_files':9,'requests':[requests[k] for k in sorted(requests)],
         'input_sha256':{'junction-pair-validation-v23.json':hashlib.sha256(a).hexdigest(),'junction-pair-verification-v23.json':hashlib.sha256(b).hexdigest()},
         'limitations':'Existing discovery/regression cases only; this is not a new fresh cohort.'}
    p=Path('work/geometry-input-selection-v24.json');text=json.dumps(out,indent=2)+'\n'
    if p.exists() and p.read_text()!=text:raise ValueError('Selection changed')
    p.write_text(text)
    print(len(requests),'requests in',len({r['member'] for r in requests.values()}),'members')


if __name__=='__main__':main()
