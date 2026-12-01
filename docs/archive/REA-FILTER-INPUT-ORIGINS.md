# Filter settings and weight origins — November 3, 2026

Original firmware routine **3688834 produces all eight external filter-weight
tables** from fixed numeric constants and two bytes in the 16-byte settings
record. Ten valid settings cases and two diagnostic cases pass across both
original firmware images: 12 cases, 24 executions. This replaces the unknown
weight provenance from the [configured-selection study](REA-SELECTED-CONFIGURED-FILTER.md).
It does not yet replace that study's synthetic weights in a composed execution.

## Evidence and boundaries

The retained evidence is in
[`outputs/rea-filter-input-origins-2026-11-03`](../../outputs/rea-filter-input-origins-2026-11-03).
Both decoded original images are reused evidence, not held-out validation:

- XB1D SHA-256: `1bc30bd3dafda8cfe457878ce237a8caeae1bf553e5d53fa633a1324d7b103c7`.
- XBD SHA-256: `b3e3dfe20e43f0a5a3cd91de2676a4a5bbf7ccfba33b7af59f05bc1a940ac8e9`.

Offsets below are file offsets, with firmware load base `0x0c002000`.
The complete REA captures are:

| Capture | Evidence ID |
| --- | --- |
| settings-and-weights.rea.json | `ev_f2b122bb791d350d8deb4549773edfe04ee8935dbb16d34184c21ced1841d0a4` |
| input-helpers.rea.json | `ev_7e79be0341c51e14fb293110f963f6108cb0ed6f4b7598a2b36c0dcb0dfee697` |
| full-weight-producer.rea.json | `ev_10bda7235c47c510ec8b949f6e9b698b3d0e50478da6555208dcad7c3cbcd389` |

The audit passes 756 instruction locations: 653 executed and 103 additional
static settings/caller locations, plus 201 observed branch pairs and 112 literal
ranges. It checks original paired bytes, REA instruction bytes, relative branch
targets and PC-relative literal addresses. Linear disassembly also includes
data: in particular **2249092 is a logging string, not a function**. Such rows
are excluded unless reached from the declared code. Pointer search results are
candidates, not an exhaustive typed-reference analysis.

## Settings provenance: static, not executed

The caller reads a key from `owner + 0x74`, using the object pointer stored at
`0x0c609254`. It then calls:

1. At 3393994, **2249252** copies a settings record into `0x0c646300`.
2. On successful copy, at 3394024, **3688834** produces the weights.
3. At 3394034, **3410748** initializes/configures the filter collection from
   the same settings record.

Routine 2249252 obtains its source through **2065820**, takes the original
locking path and copies exactly 16 bytes through 651408. Missing lookup returns
an error. Getter 2065820 initializes a missing registry through **2064212**,
obtains an index through **2065732**, rejects unsigned indices greater than 7,
and otherwise returns `registry + 0x1cf4 + 16 * index`.

The registry initializer, index mapping and record writers/defaults remain
unresolved. The settings cases below are declared controls; they do not prove
which profile a production head unit selects. Follow 2064212/2065732 and the
initialization lead 2064584 next, with new source-bound evidence.

## Weight producer: executed and independently compared

Settings byte 5 selects the mixing fraction:

| Byte 5 | Fraction |
| --- | --- |
| 0 | 51 |
| 1 | 205 |
| 3 | Unsigned settings byte 6 |
| Other tested values: 2, 255 | Original assertion service reached |

The valid controls cover selectors 0/1 with unused parameter 0/255 and selector
3 with parameter 0/1/64/128/205/255. Every case executes on both images. Model v2
matches all **192 output bytes per valid case** and the mixing global, with
paired execution records identical. The unchanged settings/owner inputs and
preserved caller registers/stack are checked. Two invalid-selector controls per
image stop at the explicitly modeled assertion boundary.

The eight 24-byte tables are `0x0c657970` (m), `0x0c63f2b0` (f/ct),
`0x0c6578e0` (to), `0x0c650de0` (sc), `0x0c609630` (bc),
`0x0c6521f0` (td), `0x0c63eb60` (up), and `0x0c652220` (tu).
Labels are original short names; this study assigns no expanded travel meaning.

The independent model implements signed 32-bit conversion, truncating signed
division and split-word mixing from helpers **3688680**, **616518**, and
**3400772**. Original helper **3688588** also executes for auxiliary outputs.
All numeric calls and table stores execute original instructions. The producer
uses fixed constants including 707, 2828 and 1000; their physical units and any
map compiler relationship are not established.

The harness supplies BSS storage, stack, a synthetic owner of type 0, and logging
services 1999816/2007160/1999844. Assertion service 1966614 stops execution. The
owner is necessary for the initializer's final auxiliary branch; owner types
4/6 are not covered. Auxiliary writes are retained but are not independently
modeled. This is bounded instruction execution, not a device or complete
application run. Division-by-zero trap 616672 is excluded: declared arithmetic
denominators are nonzero.

## Retained failures and verification

- v1 stopped in preflight on the unsupported division-by-zero trap; no cases
  executed.
- v2 exposed missing DIV0S/LDS MACL support. A local extension reuses the frozen
  DIV0S implementation and adds LDS; the shared instruction engine is unchanged.
- v3 reached an uninitialized owner pointer. It also exposed the first model's
  incorrect default fraction of 0; the original branch stores 51 at 3688942.
- v4 supplies the declared owner boundary and uses model v2. All 24 runs pass.
  Cases, source declarations, snapshots and failed reports remain retained.

Three machine test groups pass: 80 LDS transfer/state controls, 32 original
signed-division controls, and rejection outside admitted code. The instruction
audit and inherited checkpoint binding verification also pass. Reproduce in a
new trial directory with `PYTHONPATH=work python3 work/run_filter_weight_origin_v4.py
run --trial <new-name>`; existing outputs are never overwritten.

## Remaining work

Map-field producer tracing from the initial study question has **not advanced**
in this checkpoint. Existing consumer offsets and predicate behavior do not
establish how the map compiler assigns those fields. Settings registry defaults,
key selection and lifecycle remain static leads. Compose these original weight
outputs with the completed configured-selection path after defining the next
controls; do not rerun its old synthetic matrix as new evidence.

Forward quantity inputs/packing, relationship applicability/order/multiplicity,
legal-travel generation, hierarchy, remaining semantic/address generation,
general graph/image writing and provider conversion remain open. No map member
or ISO was written. This closes the bounded input-origin investigation; it does
not complete the non-POI implementation goal.
