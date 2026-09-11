"""Compare raw suffix values with geometry and cost-table values; select no interpretation."""
import collections
import hashlib
import json
import math
from pathlib import Path

source=json.loads(Path('outputs/suffix-sample-v08.json').read_text())
costs=json.loads(Path('outputs/cost-tables-v08.json').read_text())
rows=source['links'];rates=set(costs['primaryValues'])
small=[r for r in rows if 0<r['suffix'][0]<4096 and r['suffix'][1]<4096]
matches=[r for r in small if r['suffix'][1]%r['suffix'][0]==0 and r['suffix'][1]//r['suffix'][0] in rates]
raw_short=[]
for r in rows:
    x,y,u,v=r['xy'];chord=math.hypot(x-u,y-v)
    if r['suffix'][0]+2<chord:
        raw_short.append(dict(r,native_chord=chord))
raw_short.sort(key=lambda r:r['native_chord'],reverse=True)
comparison=[r for r in rows if 0<r['suffix'][0]<1000 and r['suffix'][1]>=4096]
models=[]
for bits in range(9,14):
    for hidden in [False,True]:
        def decode(word):
            exponent=word>>bits;mantissa=word&((1<<bits)-1)
            if not hidden:return mantissa<<exponent
            if exponent<2:return word
            return ((1<<bits)+mantissa)<<(exponent-1)
        errors=[min(abs(decode(r['suffix'][1])-r['suffix'][0]*k) for k in rates) for r in comparison]
        models.append(dict(mantissa_bits=bits,implicit_leading_bit=hidden,records=len(errors),exact_table_product_matches=sum(e==0 for e in errors),within_two_integer_units=sum(e<=2 for e in errors)))
report={
    'selection':'Five named higher-level XAC members; only matched mode-0 links with two-word tails',
    'source':source['iso'],'recovery_map':source['map'],
    'map_sha256':hashlib.sha256(Path(source['map']).read_bytes()).hexdigest(),
    'links':len(rows),'members':dict(collections.Counter(r['name'] for r in rows)),
    'small_pair_records':len(small),'exact_raw_table_products':len(matches),
    'matching_multipliers':dict(collections.Counter(r['suffix'][1]//r['suffix'][0] for r in matches)),
    'raw_first_below_native_chord_minus_two':len(raw_short),'chord_counterexamples':raw_short[:10],
    'cost_primary_count':len(costs['primaryValues']),'cost_auxiliary_count':len(costs['auxiliaryValues']),
    'cost_round_trip':source['cost_round_trip'],'candidate_numeric_models':models,
    'selected_numeric_model':None,
    'limits':'Multiplier agreement supports a cost-related hypothesis, but table index semantics, aggregation, penalties, units and numeric packing are unresolved. Chord comparison assumes native-coordinate units, which are not a confirmed physical distance metric. Candidate-model scores do not prove or disprove the numeric model without those dependencies.',
}
def base4(code):return (code&4095)<<(2*(code>>12))
profile_scores=[]
for profile in range(8):
    def coefficient(r):return costs['primaryValues'][64*profile+8*(r['attribute']&7)+((r['attribute']>>5)&7)]
    profile_scores.append(dict(profile=profile,small_exact_matches=sum(r['suffix'][0]*coefficient(r)==r['suffix'][1] for r in small),base4_exact_matches=sum(base4(r['suffix'][0])*coefficient(r)==base4(r['suffix'][1]) for r in rows)))
report['base4_candidate']={
    'formula':'mantissa = code & 4095; exponent = code >> 12; value = mantissa * 4**exponent',
    'normalized_sample_values':sum(v<4096 or v&4095>=1024 for r in rows for v in r['suffix']),
    'sample_values':len(rows)*2,
    'proposed_table_index':'64 * profile + 8 * (expanded_attribute_word & 7) + ((expanded_attribute_word >> 5) & 7)',
    'profile_scores':profile_scores,
    'profile_ambiguity':'Primary table profiles 1–4 are byte-identical; profiles 6 and 7 are also identical. Numerical agreement cannot distinguish identical profiles.',
    'status':'Supported structural packing candidate; physical units, correct cost model, profile selection and rounding policy are not established.',
}
Path('outputs/suffix-analysis-v08.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
print(f"Suffix analysis: {len(rows)} records; {len(matches)}/{len(small)} small pairs equal a raw cost-table product; no numeric model selected.")
