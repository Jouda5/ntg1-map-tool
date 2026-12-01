# Serialized travel-predicate fields — November 3, 2026

The original vector reader now connects serialized ATTRIBUTE/payload/header
bytes to all nine configured predicate inputs. **86 cases / 172 paired-image
comparisons pass**, covering 344 original reader executions and 1,548 original
predicate entries. This establishes byte provenance and behavior, not the
assignment of real road-feature meanings or legal-route generation.

This follows the [settings registry](REA-SETTINGS-REGISTRY.md),
[weight producer](REA-FILTER-INPUT-ORIGINS.md), and
[configured selected-road consumer](REA-SELECTED-CONFIGURED-FILTER.md).
The independent model is [predicate_field_model.py](../../work/predicate_field_model.py).

## Field map

Let C be the cached vector record, E its 68-byte exported geometry record, and
P = E+12 the operand supplied to a predicate. The selected target wrapper places
E at target object +52, so its predicate operand is target +64. The current
operand can instead be the separately materialized current-road scratch record.

| Predicate | Original input | Serialized producer |
| --- | --- | --- |
| `m` | `u32(P+16) & 0x1c00 == 0` | ATTRIBUTE dictionary expansion, including inline halfword overrides; exported E+28 = C+52 |
| `f` | bit 10 of `u32(P+20)` | First optional payload extension, E+32 = C+56 |
| `ct` | bit 9 of the same word | First optional extension |
| `tu` | bit 27 of the same word | First optional extension |
| `to` | bit 8 of the same word | First optional extension |
| `up` | bit 16 of the same word | First optional extension |
| `td` | bit 28 of the same word | First optional extension; a hit writes the established side-effect byte |
| `sc` | low two bits of `u16(P+26)` | Second optional extension, E+36 = C+60; this halfword is E+38 |
| `bc` | current/target byte P+31 differ | Each vector section's byte +59, copied to E+43 = C+67 |

For `sc`, mode 0 is false and mode 1 true. Mode 2 compares the current operand's
byte +54 against 1 when the low 16 bits of direction are zero, otherwise 0;
mode 3 reverses that comparison. That byte is current E+66, written by the
exporter's endpoint selector. It is not a second map flag or a quantity.

The labels above are original short names. Their expanded meanings remain
unassigned. In particular, the main secondary predicate word is **C+56**, not
the quantity object's C+64 header/mode word. C+64 contains header information;
only its last byte supplies the `bc` comparison.

## Original producer and export path

Cache builder **2167058** resolves a direct or shared payload, expands its
ATTRIBUTE entry and optional high/low overrides, and places the resulting
primary attribute at C+52. Original stores copy descriptor bits 13/12/14 into
attribute bits 22/21/20, clear extension-presence bit 30, and set bits 31/15.

Before clearing that presence bit, the builder checks expanded ATTRIBUTE
**bit 30** to consume a four-byte first extension at 2167654–2167694. It checks
**bit 28** for the four-byte second extension at 2167718–2167758. Each is stored
as `raw_u32 & 0x7fff7fff`: per-halfword continuation bits are removed. Missing
extensions use the original four-zero-byte constants at 2167049 and 2167053.
The cursor advances by four bytes for each present extension.

Header helper **2394952**, called at 2167800, copies vector byte +59 to C+67.
It also derives C+64's bits 9–10 from `(vector[57] >> 1) & 3` and bit 8 from
`vector[57] & 1`. These dimension/header fields are separate from C+56.

Exporter **2166118** copies C+36 onward to E+12 using original copy helper
616336 at 2166322, then stores the endpoint at E+66 at 2166332. The wrapper
returns complete exported records; predicate execution receives them unchanged.
No predicate input field is patched after materialization.

## Source and controlled evidence

The independent inventory examines **93,692 roads** across the already exposed
V16/V19 Vatican, Monaco and FI2G members. Expanded ATTRIBUTE values agree with
the independent production decoder after excluding continuation bits. There
are 92,290 records without either extension and 1,402 with only the first;
none in these six members use the second extension. This is structural inventory,
not 93,692 runtime or semantic validations.

Selection was declared as the first physical descriptor for each present
extension-presence combination in each member. Twelve selections, both endpoint
selectors, give 24 unchanged source cases. The additional 62 controls use one
selected V19 Monaco record: 34 first-extension bit/value cases, 16 second-extension
mode/current-endpoint/direction combinations, eight header-byte changes and four
primary-attribute mask cases. Second-extension controls transfer the presence
flag from bit 30 to bit 28 and reuse the same four-byte space. They do not
establish a source-map occurrence or semantic meaning for that extension.

Both original firmware images execute the current and target reader under
request 0, followed by all nine predicates. The independent checks compare
primary attributes, both extension words, header flags, endpoints, predicate
results and side effects. The reader checks unchanged vector/ATTRIBUTE/ETA
inputs, caller state and buffer canaries. Predicate execution checks unchanged
complete reader outputs and preserved caller state. Existing context/cache/
vector-getter/locking/four-byte-copy boundaries remain explicit. Predicate
object argument zero is unread in these methods; constructors, collection
evaluation and the selected-road wrapper are not executed in this study.

## Failures, audit and reproducibility

Evidence is retained in
[`outputs/rea-predicate-field-origins-2026-11-03`](../../outputs/rea-predicate-field-origins-2026-11-03).
The initial inventory comparison retained 1,700 mismatches caused by comparing
an unmasked continuation bit against the production decoder's masked value.
Inventory v2 compares both under `0x7fff7fff`; no field model changed.

Runtime v1's literal first-extension value `0x400` reached original point-reader
diagnostic call 2169034 on both images after replacing the original continuation
bits. That failed control remains retained. Other v1 cases had no field or
predicate mismatches. V2 preserves original continuation bits and reruns only
the 50 affected extension controls: **100 new paired runs**, with **72 unchanged
v1 runs reused**. All 86 final cases verify. These routine-input changes remain
outside general complete-graph mutation admission.

All eight report test groups pass, rejecting wrong fields, missing original
reader/predicate evidence, changed side effects, altered expectations and missing
pairs. The source-bound instruction audit checks 1,046 code locations, 150
observed branch pairs and 76 literal ranges against both original images and
retained REA captures. The audit lists every reused capture and evidence ID;
no new REA provider invocation was required. Original zero constants are also
checked in both images. All examples are reused evidence, not geographic holdouts.

The final report uses `v2/verification.json`, which explicitly references the
36 unchanged v1 records. Its record hashes and the separate report verification
prevent treating the retained failed v1 aggregate as a passing run. Historical
sources and captures are preserved; the latest handoff supplies the checkpoint.

## Remaining work

This removes the unknown runtime origin of the predicate operand fields. It
does not establish what semantic provider features should set those bits,
relationship applicability/order/multiplicity, one-way/turn permissions, or a
complete route. Next trace settings payload/key suppliers and any discriminating
semantic flag suppliers, then compose original settings/weights and these reader
outputs with the selected-road consumer under declared controls. Reuse these
field matrices. Forward quantities, semantic/address generation, hierarchy,
general writer and provider conversion remain required. No member or ISO was
written; the full goal stays active.
