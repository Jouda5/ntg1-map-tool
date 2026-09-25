"""Source-address controls for the fixed v35 cohort; no added target selection."""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path


def run():
    root=Path('outputs/global-poi-fixtures-v35')
    manifest=json.loads((root/'manifest.json').read_text())
    raw=(root/'vectors.json').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==manifest['vectors_sha256']
    catalog=json.loads(raw)
    counts=Counter(c['member'] for v in catalog.values() for c in v['copies'])
    summary=Counter();examples=[]
    with Path(manifest['iso']).open('rb') as source:
        for cohort in ('discovery','reserved'):
            report=json.loads(Path(f'outputs/global-poi-{cohort}-v35.json').read_text())
            for case in report['cases']:
                for row in case['records']:
                    if row['candidate']['status']!='exact_descriptor':
                        continue
                    gid=row['global_block_id'];copy=catalog[str(gid)]['copies'][0]
                    assert copy['member'].endswith('.xac')
                    source.seek(copy['member_iso_offset']);header=source.read(100)
                    assert header[:16].rstrip(b'\0 ')==b'XAC HEADER'
                    tile=int.from_bytes(header[76:78],'big')
                    summary['tile_id_equal' if gid==tile else 'tile_id_different']+=1
                    summary['fits_local_ordinal' if gid<counts[copy['member']] else 'outside_local_ordinals']+=1
                    if len(examples)<2:
                        examples.append({'member':case['member'],'ordinal':row['ordinal'],'global_id':gid,
                                         'target_member':copy['member'],'tile_id':tile,
                                         'tile_id_iso_offset':copy['member_iso_offset']+76,
                                         'vector_count':counts[copy['member']]})
    return {'scope':'Fixed four-country nonzero targets; comparison with target member tile ID and local block ordinals.',
            'counts':dict(summary),'examples':examples}


if __name__=='__main__':
    result=run()
    with Path(sys.argv[1]).open('x') as out:
        json.dump(result,out,indent=2,sort_keys=True)
    print(json.dumps(result))
