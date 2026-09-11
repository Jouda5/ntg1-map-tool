"""Summarize the native decoder's full-disc audit without reading or modifying inputs."""
import collections
import json
import sys
from pathlib import Path

project_root = Path(__file__).resolve().parents[1]
root = Path(sys.argv[1]) if len(sys.argv)>1 else project_root / 'outputs' / 'full-disc'
document = Path(sys.argv[2]) if len(sys.argv)>2 else project_root / 'docs' / 'validation' / 'full-disc.md'
report = json.loads((root / 'geometry-validation.json').read_text())
rows = report['tiles']
fields = ['blocks', 'skipped_blocks', 'nodes', 'skipped_nodes', 'links',
          'matched_links', 'declared_links', 'cross_block_links',
          'links_without_coordinates', 'name_associations', 'unmatched_name_links']
totals = {field: sum(row.get(field, 0) for row in rows) for field in fields}
name_errors = [r for r in report['name_tables'] if 'error' in r]
association_errors = [(r['name'], n) for r in rows for n in r['notes'] if n.startswith('Street associations:')]
mismatches = [r for r in rows if r['matched_links'] != r['declared_links']]
summary = {'tiles_tested': len(rows), 'totals': totals,
           'tiles_with_link_count_mismatch': len(mismatches),
           'mismatches_without_omitted_blocks': [{'name': r['name'], 'declared_minus_matched': r['declared_links']-r['matched_links']} for r in mismatches if not r['skipped_blocks']],
           'name_table_errors': name_errors, 'association_errors': association_errors,
           'name_tables_decoded': sum(r.get('tables', 0) for r in report['name_tables'])}
(root / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
text = ['# Full-disc decoder validation', '',
        'All {:,} XAC members were inspected. This measures the implemented subset; it does not certify full map decoding or encoder correctness.'.format(len(rows)), '',
        '| Metric | Count |', '|---|---:|']
text += ['| {} | {:,} |'.format(k.replace('_', ' '), v) for k, v in totals.items()]
text += ['', '{} tiles have a mismatch between reciprocal matches and declared link counts in decoded blocks.'.format(len(mismatches)),
         '{} supported name tables decoded; {} name-table errors; {} street-association errors.'.format(summary['name_tables_decoded'], len(name_errors), len(association_errors)), '',
         'Damaged blocks and ambiguous coordinates are omitted. A missing or unreadable section header can prevent discovery of later sections, so omitted-block counts do not enumerate everything lost to disc damage. The detailed JSON retains per-file decoder notes.', '',
         'Street-association decoding includes a byte-for-byte unchanged-data serialization check for each accepted association region. Unidentified block header words and padding are preserved. This is not a relocation test or a complete map encoder.', '',
         '{} mismatching tiles have no omitted blocks. Counts alone cannot certify topology.'.format(len(summary['mismatches_without_omitted_blocks'])), '',
         '## Association exceptions', '']
text += ['- {}: {}'.format(name, error) for name, error in association_errors] or ['None.']
text += ['', '## Name-table exceptions', '']
text += ['- {}: {}'.format(r['name'], r['error']) for r in name_errors] or ['None.']
document.parent.mkdir(parents=True, exist_ok=True)
document.write_text('\n'.join(text) + '\n')
print(json.dumps(summary, indent=2))
