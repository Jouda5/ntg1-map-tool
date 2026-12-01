# Global locality query policy, modes and expanded validation

November5, 2026. Original global lookup3244522 now agrees with an independent
model on **219 queries /438 paired-image calls** over six new generated profiles
containing135 locality records. Coverage includes Latin-1/case/punctuation,
duplicates across blocks, identical eight-weight keys, trailing stars, signed
mode words,223-byte queries/names, empty tables and varying numeric metadata.
The additive data-level lookup API agrees on every returned field.

This extends [default keys and anchor lookup](REA-GLOBAL-LOCALITY-KEYS.md).
Execution uses unchanged firmware instructions in the bounded interpreter;
runtime root/group/ready/epoch, application filesystem and owner/cache/lock
boundaries remain explicit. Alternate locale/full initialization, complete
locality generation, integrity/image admission and device behavior remain open.

## Distinct original switches and return branches

The query argument is copied into224 bytes, a trailing literal`*` is stripped,
and the query is uppercased through2434824 →2438084 →3845958 →3836264 →3836120.
The original source-byte-capped query key and anchor binary/backtrack selection
remain as established previously. Queries in this admission contain at most223
NUL-free Latin-1 bytes. Long queries additionally fetch and uppercase each
candidate through the original public text path.

The two switches occupy different stack words: the signed-sixteen-bit mode
argument at **+600**, the independently computed trailing-star flag at **+604**.
The main candidate comparator2434880 returns0 for a raw match after its current
preparation,±1 for equal-primary-weight raw differences and±2 for primary
differences. The actual policy is:

| Effective mode | No trailing star | Trailing star |
| --- | --- | --- |
| Zero | Accept comparator0; stop on positive difference | Accept0; positive differences run helper3244306; continue otherwise |
| Nonzero | Accept−1/0/+1; stop on primary-greater candidate | Accept−1/0/+1 or a primary-greater candidate |

Thus nonzero mode with star behaves as a primary lower-bound operation in these
controls. It can return a greater name without a conventional prefix match.
Mode2,−1,65,536 and65,537 controls confirm the signed-word truth boundary;
65,536 has effective mode0,65,537 effective mode1. Call/branch comparisons also
distinguish the paths when final result values coincide.

Helper3244306 is asymmetric. A first direct-prefix equality returns0, which its
caller accepts. After a first nonmatch, it generates the candidate's primary
weight string using2435088; equality on the **second** comparison returns1,
which the caller rejects, while a second nonmatch returns0. Exact original
3244438…3244444 conditional/delay-slot words establish this inversion. Its
2436636 comparisons use mapped±3/±4 results rather than2434880's±1/±2.

Concrete outcomes in the declared mixed-name frame include:

| Query/mode | Result |
| --- | --- |
| `ALP`,0 | absent |
| `ALP*`,0 | `ALPHA` |
| `Ä*`,0 | `Ä` |
| `Ä*`,1 | `AE` |
| `MUENCHEN`,1 | `MÜNCHEN` |
| `MUENCHEN*`,0 | `MUNCHEN` |

These are observed original results. The helper is not replaced with an
intuitively nicer prefix predicate. Physical record IDs are returned before
the separately established one-parent normalizer. Numeric class/catalog and
group/trailer outputs retain their bounded storage interpretation.

## Predeclared profiles and complete verification

Six profiles cover24 mixed-case/punctuation/Latin-1 names;65 names with the same
first eight weights;33 duplicate names spanning three blocks;12 expansion,
prefix and long/empty-name records; an empty table; and a signed-mode control.
Class codes vary through0/255, with parents/normalization flags, tags and up to15
opaque trailer values. All frames come from the unchanged preceding generator.
No vendor/POI body or ISO is opened in this study.

| Independently checked original observation | Count |
| --- | ---: |
| Unique semantic queries /paired calls | 219 /438 |
| Successes /misses | 356 /82 |
| Whole-file runs | 12 |
| Complete cache blocks /populated text and list slots | 630 /7,936 each |
| Original record decodes, including direct fallbacks | 8,068 |
| Complete context materializations | 542 |
| Anchor comparisons | 902 |
| Text comparisons, including helper stages | 4,268 |
| Original public long-query text calls | 80 |
| Mode-zero star helper calls | 24 |

Every full268-byte result and guard, ID/class/catalog-high/group-list/text field,
untouched miss/gap, comparison input/length/result/order, normalization, selected
outer/inner block, populated/zero cache slot, trailer sentinel/remainder,
context/owner prefix, original132-byte copy ABI, cold-only object write,
service argument, source read and output-byte write agrees. Complete independent
pool/root/collection/descriptor/global/metadata snapshots verify loading and
read-only lookup. Both images' complete per-query streams are byte-identical.

The key wrapper's source cap can emit17 bytes into a temporary buffer only12
bytes before the main context. In **16 outer-block observations**, expanded keys
overwrite the context's four mask bytes and first version byte. The observer
retains the actual passed132-byte context; the independent model predicts the
exact overlap. Other fields used by this path and outputs remain correct in
these controls. No emulator repair or hidden mask reset is introduced, and a
corruption test rejects a report that pretends the original mask stayed1.

Code coverage accounts for **4,081 locations /474 relative targets /376 literal
loads**, including the exact mode/star selectors and asymmetric helper branch.
It accounts for all12 original whole-file cores,8,756 runtime-profile reads and
502 normalization calls. Fresh REA observations supplement retained complete
captures; paired opcodes, signed targets and literal bytes verify unchanged.

## Additive data-level API

[`ntg.global_locality_search.lookup_global_locality`](../../webapp/ntg/global_locality_search.py)
takes a version3 frame, explicit group, query and mode. It returns the physical
encoded ID, numeric class/catalog-high, opaque group values and public text,
or`None` for an original miss. It follows the actual query/anchor/mode/helper
policy above. All **438 original results** match every API result field.

This API neither initializes the original runtime nor writes an image. It uses
the existing profile1 data reader and immutable default weights. Malformed
frames, unsupported query encoding/length, unvalidated result/list profiles,
large anchor offsets without the established key-NUL boundary and oversized
converted helper text refuse. In particular, helper conversions beyond its
validated224-byte temporary capacity have no admission from this matrix. Wider
locale/character encodings and full search/UI policy remain required where used.

## Retained failures and test evidence

V1 predicted the two selectors in opposite roles. The first counterexample is
sequence33,`Ä*`/mode0: predicted physical8/`AE`, actual9/`Ä`. V2 uses the actual
+600/+604 selectors, but initially treated the helper's second equality as
acceptance. Sequence109,`MUENCHEN*`/mode0, instead returns physical17/`MUNCHEN`
rather than16/`MÜNCHEN`. V3 follows the exact original return inversion and mapped
comparison classes. All corrected predictions are declared before their next
score. Input records, generated frames, query order and original instructions
remain unchanged. Complete failed predictions, outputs and models are retained.

V3 native streams exactly equal the **34-record V1 and110-record V2 prefixes**,
including their failed-prediction observations. These repeated prefixes are
corroboration, not extra query coverage or holdouts. The complete V3 matrix
passes in both images. This retains rather than conceals the failed hypotheses.

CheckerV1 stopped before semantic scoring because Python tuples serialize as
JSON arrays; checkerV2 normalizes transport shape before exact comparison.
Seven test groups pass **21 report-corruption controls and11 input/profile
refusals**. TestV1 passes with resource warnings from an API witness-stream loop;
API-checker/testV2 close streams explicitly, with unchanged logic/API/native
data and clean passing output. All versions and logs are preserved.

```sh
python3 work/test_global_locality_query_v2.py
```

The [query checkpoint](../../outputs/rea-global-locality-query-2026-11-05/manifest.json)
inherits every parent binding. Execution/prediction writers use exclusive output
creation; new experiments require versioned paths. The mutable latest handoff
is outside its bindings. All study processes are terminal.

The immediate query-policy expansion is complete for these declared controls.
Next follow actual selected-group/file ownership and required global
initialization/profile/supplementary/excess/integrity dependencies, and retain
unsupported query/helper/locale boundaries. Populated postcode header+36, other
name/MMI/language generation and address counts/sides/relocation remain required.
Independent Phase1/2 quantities/relationships/legal travel remain critical
before hierarchy, general writing and the independently verified licensed
provider-map conversion in both viewers. No phase exit, image or hardware
acceptance follows; the full goal stays active.
