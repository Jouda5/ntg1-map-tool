# Vector quantity inputs and complete ETA caller

October 21, 2026. The [ETA consumer](REA-QUANTITY-CONSUMER.md) now has a source-backed scalar input contract. **Detailed vectors compute their scalar from serialized endpoint coordinates and block-scale words. Higher-level vectors read precomputed base-four quantities.** The original instruction chain connects those inputs to the cached ETA product without supplying the desired scalar or result.

The [implementation](../../work/rea_quantity_origin.py), [source audit](../../work/rea_quantity_origin_audit.py) and [tests](../../work/test_rea_quantity_origin.py) compose the actual vector cache builder, point decoders, complete [integer math pipeline](REA-GEOMETRY-ARITHMETIC.md) and ETA coefficient client. This is runtime quantity production under a declared initialized-cache domain. It does not establish the offline compiler's path aggregation, exponent choice or physical units, and does not enable a changed map/image.

## Actual serialized-to-runtime chain

The entries below have actual pointer loads and subsequent calls in the retained software. Coordinates are decimal decoded-file offsets; runtime mapping remains conditional on `file + 0x0C002000`.

| Entry / call | Supported connection |
|---:|---|
| **2,165,822 → 2,166,118** | Public vector-data wrapper obtains context, locks, verifies the generation number and calls the internal reader |
| **2,166,182 → 2,168,092** | Internal reader passes the real vector pointer, block ID, descriptor byte offset and cache-domain request |
| **2,168,194 → 2,167,058** | Cache lookup/producer path reaches the full serialized vector reader |
| **2,167,550 → 2,168,584** | Finds the descriptor's owning source-node byte offset |
| **2,167,570 / 2,167,582 → 2,168,820** | Expands source and target packed points into two 12-byte runtime points |
| **2,167,800 → 2,394,952** | Reads vector header fields into the cached quantity object's flags |
| **2,167,918 / 2,167,954 → 2,166,456** | Loads precomputed base-four words for the higher-dimension cases |
| **2,166,298 → 2,165,620 → 1,996,656** | Computes the admitted scalar/orientation from the real decoded points |
| **2,166,310 → 2,165,540 → 2,441,928** | Runs the established mode/cache gate, attribute indexing and low32 ETA multiplication |

The [independently verified point contract](REA-VECTOR-POINT-CONSUMER.md) establishes that the first locator finds the descriptor's **owning source**, not its target. Point expansion copies X/Y to runtime +0/+4, a zero byte to +8, an annotation byte to +9 and **the exact framed vector's scale u16 at +22** to runtime +10. Point offsets and descriptors are bytes relative to the full section, including its 20-byte frame. The source association has complete independent raw/production/original-instruction checks on 88,857 points and 187,384 descriptor-owner lookups in the six previously exposed V16/V19 members.

The geometry wrapper uses both endpoint scale words. It passes their X values and u16 scales to the scaled-delta helper, subtracts Y values with signed32 wrapping, then invokes the norm/orientation pipeline. [The exact arithmetic](REA-GEOMETRY-ARITHMETIC.md) includes a minimum magnitude of one for a nonzero scaled X displacement, the fixed small equal-axis sqrt2 shortcut and integer lookup interpolation. These source rules replace no current empirical model automatically; they supply a newly established independent runtime input/operation.

## Quantity field provenance and mode distinction

Let C be the cached vector record returned by the allocation boundary and Q = C+36 the quantity object passed to the original ETA client.

| Cached field | Quantity-object field | Producer/use |
|---|---|---|
| C+12 / C+24 | External point operands | Source/target runtime points |
| C+52 | Q+16 | Expanded ATTRIBUTE and internal descriptor flags; ETA uses bits 10–12, 0–2 and 5–7 |
| C+64 | Q+28 | Mode bits 9–10 come from `(vector[57] >> 1) & 3` |
| C+80 | **Q+44** | Computed detailed scalar or precomputed coarse scalar |
| C+84 | **Q+48** | Cached ETA product or precomputed coarse second quantity |
| C+88 | Q+52 | Normalized integer orientation; initial sentinel depends on mode |

The mode becomes dimension `((mode-1) & 3)+1`, so encoded mode one is the detailed dimension-one case. In that case the cache builder starts Q+44/Q+48 at zero. On the requested computation path, helper 2,165,620 passes **`&Q[44]`** to the geometry wrapper and **`&Q[52]`** as the orientation destination. The actual ETA client then reads that computed Q+44 and multiplies the selected primary coefficient into Q+48, preserving the source's low32 wrapping and nonzero-cache gate.

For dimensions greater than one, the builder obtains Q+44 from the serialized cursor using the established base-four decoder. It also obtains Q+48 when the vector is version two, or when a later version's byte +61 has its high bit set; otherwise that second quantity is zero. The same geometry helper supplies **a null scalar-output pointer** for these modes, retaining the precomputed scalar while it can compute orientation. The ETA client does not run its primary multiplication for these modes. Thus this chain does **not** derive the stored coarse quantities from endpoint chords.

The original caller separately honors request bits 8 and 16 for geometry/ETA work and swaps exported point orientation according to its endpoint selector. Tests cover both selectors and request combinations 0/8/16/24. The internal cached points and magnitude retain source/target order; export orientation and the cached scalar are separate outputs. The geometry wrapper normalizes its 92160-tick orientation using `(angle+127) >> 8` and wraps values above 359 by subtracting 360. This is orientation relative to the decoded X/Y axes; geographic bearing and units remain unassigned.

## Complete operation validation

The [source declaration](../../outputs/rea-quantity-origin-2026-10-20/source-declaration.json) reuses the exact physical descriptors already selected for the earlier producer study, deduplicates them and replays both endpoints. It is discovery/regression, not a semantic holdout. Each release uses its own ATTRIBUTE and ETA-KOSTEN sections; complete current member/global hashes are rechecked. The runtime vector getter maps the declared vector-header u16 IDs to their exact buffers; actual loader/cache ownership initialization remains an assumption.

Twenty cases across V16/V19 VA01/MO00 run in both software images: **40 complete original-instruction caller runs**, all successful. Independent packed-byte point decoding agrees with both full 12-byte runtime operands. Independent source attribute index fields and the newly established integer arithmetic reproduce every scalar, ETA product and cached orientation. Neither desired scalars nor desired result lists enter the firmware path.

The [source audit](../../outputs/rea-quantity-origin-2026-10-20/source-audit-verified.json) retains exact descriptor/member/ISO locations, point locations, release-specific section hashes, expected and actual fields, calls, branches and output bytes. It visits **1,175 distinct original instruction addresses**, each covered by independently byte-checked REA captures; structured relative branch destinations are checked from the raw opcodes. This is bounded coverage, not proof of every cache or malformed-input path. Root captures and the separate math/point captures preserve the actual source words. Rizin's incorrect textual long-branch destinations are ignored in favor of independently decoded raw branches and the executing machine.

Seven focused tests also vary coordinates, coefficient index fields, block scales, endpoints and request bits, exercise all three coarse dimensions and version-dependent second-word presence, and verify low32 overflow in the combined chain. A changed equal-axis case retains the source's 1682 result where exact nearest Euclidean rounding gives 1681. A coarse synthetic case retains serialized scalar/cost **48/28** while geometry would produce a different magnitude, and confirms the primary product is not invoked. That synthetic routine-memory fixture deliberately shares a word between its source backlink and its coarse scalar; it is **not** claimed to be a complete generated vector block. The source-map cases independently establish the detailed input association. Math helpers additionally have 6,840 separately tested executions, including division, sqrt, orientation, overflow and mutation controls.

Only context, cold cache lookup/allocation, vector-buffer getter, lock/unlock and four-byte memcpy are modeled in the combined chain. Source readers, header/attribute expansion, point decoding, scalar/orientation math, export copies and ETA multiplication execute original instructions. Unmapped memory, unsupported opcodes, unexpected calls and diagnostic paths refuse. Original saved registers, stack/PR, output canaries and unchanged vector/ATTRIBUTE/ETA input buffers are checked. No firmware boot, MMU initialization, actual device or whole-disc runtime behavior is implied.

Reproduce, choosing a new source-audit destination:

```sh
python3 -m unittest discover -s work -p test_rea_quantity_origin.py -v
python3 work/rea_quantity_origin_audit.py --out /tmp/rea-quantity-origin-replay.json
PYTHONPATH=work python3 -m unittest work/rea_geometry_math_tests.py work/rea_vector_point_test.py -v
```

The follow-up [turn/summary operation](REA-TURN-COST-CONSUMER.md) now establishes actual initialization, accumulation, boundary penalties and signed fixed-point conversion. [Separately declared fixed trials](REA-PATH-QUANTITY-VALIDATION.md) reproduce all twenty retained V19 short-control lengths and conditional angular intervals, but broader V16 validation retains **1,059 zero-exponent length failures**. This rejects universal use of the runtime edge-scalar sum as the stored-path generator; the original runtime operation remains established. Next seek actual producer/serializer or independent compiler-input evidence. Do not tune another precision/heading family. Coarse quantity generation/packing, graph relationship generation, full search/edit dependencies and writer exits remain open.
