# REA action plan for functional NTG1 maps

Initial planning baseline: October 23, 2026, through v45; the v46 implementation update is recorded below. This is the short execution roadmap for [IMPLEMENTATION-PLAN.md](IMPLEMENTATION-PLAN.md); [REA-RESEARCH-PLAN.md](REA-RESEARCH-PLAN.md) retains detailed experiments, source leads and historical results. No phase exit changes here.

**Planning refresh — October 24:** reviewed the implementation plan, [current state](CURRENT-STATE.md), [phase dependency review](PHASE-DEPENDENCY-REVIEW.md), [encoder requirements](ENCODER-READINESS.md) and completed v40–v49 evidence. The next executable task is the remaining application read path. Independent routing/quantity generation remains the highest-value new-road research, with explicit evidence required before reopening stopped hypotheses. The task cards below describe proposed work; they do not promote unfinished experiments or change production export guards.

**Implementation update, v46:** [Actual request construction and initialized-pool lifetime](REA-NAME-BUFFER-LIFETIME.md) now pass for all three saved layouts in both images. Reuse that request/allocation/publication/unlink contract. The next D1a work replaces whole-file acquisition, caller-supplied region extent and pool bootstrap; those boundaries still prevent complete image admission.

**Implementation update, v47:** [Original pool-setup prefix](REA-NAME-POOL-BOOTSTRAP.md) now derives reserved extent and sentinel geometry from runtime partition 4. Reuse it for whole-file acquisition/region production and internal-descriptor composition. Later initializer completion and partition-table production remain explicit; this does not complete boot or admit an image.

**Implementation update, v48:** [Whole-file core](REA-NAME-FILE-LOADER.md) now supplies original allocation/alignment/trim/dispatch through the real internal descriptor, without a supplied ZE/MMI window. All saved variants retain correct target text after cleanup. Application filesystem stat/read helpers remain modeled; next replace their driver/service boundary and required outer lifecycle, then affected integrity/image dependencies.

**Implementation update, v49 (October 24):** [Original provider/stat stack](REA-FILE-PROVIDER.md) now generates actual runtime metadata and forwards logical length into the whole-file core. Reuse the completed query/reference family. Next replace the application block-read boundary and establish required lower catalog/extent/registration inputs; those services remain explicit and no image is admitted.

**Implementation update, v50 (October 24):** [Original FLDB control/metadata](REA-FLDB-MEMBER-CONTROL.md) passes260 controls /300 open/control/close entries with complete independent state and footprint checks. Reuse the 38-entry switch and boundary effects; none of the admitted controls uses copied directory word+32. Its meaning, wider integrity and source allocation stay open. The next ready implementation remains D1a's original block-read path; no checksum scoring or image admission follows.

**Implementation update, v51 (October 26):** [Original queued read](REA-QUEUED-READ.md) now replaces the application2413876 hook with original request, worker/job/provider translation and completion polling. All32 paired controls and six saved whole files pass;251 frozen inputs, ten operation/six report tests and31 corruption refusals verify. Reuse this application path. Next establish the actual lower driver's registration and metadata/catalog/extent mapping, plus required lifecycle. The worker pause and modeled lower services remain explicit; image and new-road generation gates are unchanged.

REA's main value is exposing how the shipped NTG1 firmware consumes map data. Use those observations to specify the missing encoder requirements. Recovering a reader does not necessarily recover the offline compiler that generated its input.

## Delivery goals

1. **Restricted street rename:** finish the existing graph-preserving Vatican edit, generate its required dependencies, write a separate derived image and validate it in both project viewers. This is the nearest useful partial-encoder milestone.
2. **Small generated road network:** generate quantities, relationships, hierarchy, names and required address associations from independent inputs, then pass integrated image and route checks. This remains the main project goal.

New-road dependency order remains **Phases 1 + 2 → 3**, with required **Phase 4** work alongside, then **5 → 6**. A restricted rename has its own smaller dependency set. Hardware acceptance remains deferred; Phase 7 POI semantics remain parked. New-map fixtures still need consistent empty-POI storage.

## Areas to investigate

| Area / phase | Specific use of REA | Reviewable deliverable | Readiness and stopping condition |
|---|---|---|---|
| **D1a — Lower byte driver/catalog and lifecycle / 4–5** | Reuse v49 provider/stat and v51 actual application/request/worker/poll; follow the registered lower driver's +44 method, native metadata, extent/catalog and registration producers. | A native driver/input contract with complete byte/error effects and required lifecycle/ownership provenance. | **Next executable investigation.** Reuse v42/v46–v51. The cooperative worker pause and modeled byte/catalog services do not establish native IO or complete initialization. |
| **D1b — Container allocation and integrity / 5** | Follow member allocation, the 836-byte directory-copy source extent, length handling and later consumers of directory word +32. | For the exact rename, every affected field is generated or independently shown unaffected; otherwise export refuses. Then ordinary writer code creates a separate member/container/image. | Bounded consumer tracing can proceed independently; image admission requires the relevant D1a and edit-dependency gates. Numerical slack is insufficient allocation evidence; missing fixture bytes are not a firmware rejection. |
| **A1 — Routing relationships / 2** | Seek an independent input selecting paths, applicability, rank, bit 8, ordering, multiplicity and allowed transitions. Reuse the Monaco node 946 / descriptor 956 investigation. | Field provenance followed by a supported graph-to-relationship rule, challenged by reversal, a denied transition and a tied rank. | **Highest new-road priority, but needs a discriminating new lead.** Reuse v43–v45 policy, population and selected-row behavior. Stop a lead that merely forwards compiled answers. |
| **B1 — Quantities / 1** | Find a stored-word producer or independently associated compiler input for aggregation, units, exponent choice and packing. | A forward quantity rule with changed-geometry/attribute, reversal and exponent-boundary checks; otherwise a precise missing-compiler boundary. | Start only with a concrete new producer/input lead. Preserve the 1,059 failed broader length cases; do not restart coefficient, heading or rounding sweeps. |
| **C2 — Addresses and localities / 4** | Follow one actual street/link lookup through house-number side/count data and locality/postcode associations. | A supported changed-address generation and relocation contract, including empty, rejected and malformed cases. | Can proceed independently where inputs are established. Needed for an address-capable import; need not delay the fixed rename. Reopen count hypotheses only with a discriminating consumer input. |
| **E1 — Road hierarchy / 3** | Resolve continuation, cross-level selection and ambiguous FE/incidence operands through actual consumer reads. | Coarse paths, partitions, references and aggregate quantities generated from established detailed inputs. | After relevant A1/B1 exits. Supplying source path lists does not establish path generation; unsupported command families remain explicit. |
| **E2 — Provider conversion / 6** | Diagnose a concrete disagreement between one small licensed non-POI conversion and an established firmware contract. | A reproducible converted image with independent geometry, name/address, permission and supported-route checks. | After the relevant Phase 1–5 exits. Conversion/serialization use ordinary project code; viewer appearance alone does not verify legal routing. |
| **R8 — Execution assumptions / cross-cutting** | Resolve an address mapping, alias, initialization or indirect call that blocks one named task above. | The exact blocking assumption is validated or remains an explicit boundary. | On demand. Broad boot reconstruction is not a prerequisite for every bounded contract. |

## Next reviewable tasks

### 1. D1a: replace the remaining application read boundary

**Question:** how does a provider reference become a byte-read request, and which lower extent/catalog inputs determine the bytes returned?

Start from [v49's confirmed leads](REA-FILE-PROVIDER.md#next-implementation-work): decoded file offsets **2,413,876 → 2,934,520 → 2,555,604 → 3,296,232**. Reuse the completed provider/stat, pool, whole-file and publication contracts. Pin both decoded firmware images and the saved original/baseline/edited member layouts before extending the harness.

**Completed within v51's declared profile:** [actual queued read](REA-QUEUED-READ.md) now executes that path, the worker/job/provider forwarding and original completion poll. The next step is the registered lower driver and its +44 byte method: establish actual registration, metadata/catalog/extent and required lifecycle inputs. Do not repeat the completed caller matrix or manufacture a bridge to the separate FLDB object.

**Experiment:** trace request fields, logical-to-physical extent mapping, returned counts/status, destination writes and completion/cleanup. Compare an ordinary read, zero-length/EOF boundary, partial result and lower-service failure where reachable. Compose the admitted path with all three saved layouts in both images. A lower driver may remain modeled only if its exact contract and the remaining provenance are stated.

**Pass:** an independently checked read contract and whole-file/name readback, with every remaining external service named. **Stop:** an undeclared call, missing extent or unknown initialization becomes a specific next dependency; do not supply the expected bytes/status and call that native IO. Trace registration or outer lifecycle only when this operation depends on it.

### 2. D1b: complete the exact edit's container dependency ledger

**Question:** which directory, allocation, length and integrity fields must change when the renamed member grows?

Reuse [v41's complete byte ledger](REA-MEMBER-RELOCATION.md) and the [FLDB directory](REA-FLDB-DIRECTORY.md), [lookup](REA-FLDB-MEMBER-LOOKUP.md), [IO](REA-FLDB-MEMBER-IO.md) and [v50 control/metadata](REA-FLDB-MEMBER-CONTROL.md) studies. V50 closes the admitted control-handler question without finding a word +32 input association; do not repeat that family. Follow remaining actual consumers and the source extent needed by the 836-byte lookup copy. Keep object identities explicit: member +148 and container +148 are different fields.

**Experiment:** change one declared field at a time in synthetic/source-backed fixtures and observe reads, decisions and state. Trace actual input association before proposing another checksum identity. Preserve the rejected filename-hash hypothesis. A handler that does not read a field establishes only that handler's behavior.

**Pass:** each affected field has a generation rule or an independently supported unchanged argument, and allocation is supported by more than apparent numerical slack. **Stop:** retain unresolved fields and export refusal; missing retained bytes are a fixture boundary. Neither a bounded no-use result nor successful open/read establishes universal integrity independence.

### 3. Phase 5: deliver the restricted rename

After the exact operation's required D1a/D1b and metadata gates pass, implement its writer changes with ordinary project code. Generate a separate member/container/disc image, recording all relocated intervals, directory entries, lengths and manifest changes. Keep original images read-only and retain rejection for unsupported mutations.

**Acceptance:** independently parse the emitted image; compare unchanged spans; verify every affected reference/count and new text/search result; reopen the image in both NTG1 viewers. Include a stale-offset or corrupted-length refusal. Report software validation separately from deferred device acceptance. This milestone delivers a graph-preserving rename; it does not satisfy new-road Phase 1/2 exits.

### 4. A1/B1: obtain the missing new-road generation inputs

At each handoff, assess whether there is a concrete independent compiler/input lead. For **A1**, begin from Monaco node 946 / descriptor 956 and reuse v43–v45: identify a new input distinguishing path/applicability, rank, bit 8, order, multiplicity or travel permissions. Validate a proposed rule on a straight connection, branch, reversal, denied transition and tied-rank case without supplying compiled answers.

For **B1**, require a stored-word producer or independently associated aggregation/packing input. Reuse the established detailed-vector arithmetic and runtime accumulation; retain the 1,059 broader length failures. Validate a fixed forward rule with changed geometry/attributes, reversal and exponent boundaries using a separate implementation.

**Pass:** a supported graph-to-record or quantity generator with independent validation. **Stop:** a lead only forwards compiled records/costs, or the necessary compiler input is absent. Record that boundary without another fitted coefficient/rounding sweep. If firmware cannot supply the original compiler rules, document the missing inputs; any compatible alternative generator needs its own explicit scope and validation proposal.

### 5. C2 → E1 → E2: extend only the supported scope

**C2 addresses can proceed independently:** locate a confirmed non-POI street/link/house-number lookup, trace side/count, locality and postcode associations, then validate one changed address plus empty/rejected cases. Produce field/relocation rules before implementing the address adapter. Existing house-number display is useful evidence but does not establish generation.

**E1 road hierarchy follows relevant A1/B1 gates:** trace continuation and cross-level consumers against the retained class-01/class-10 and 197 ambiguous-path cases. Generate coarse paths, partitions, boundary references and aggregate quantities from detailed inputs. Source path lists cannot select the result.

**E2 import follows the relevant Phase 1–5 exits:** define the admitted source-neutral subset, convert one small licensed non-POI fixture and independently check geometry, names/addresses and permitted/denied routes. Diagnose concrete contract disagreements with REA; build conversion and serialization in ordinary code. Include consistent empty-POI storage without reopening parked POI semantics.

## Research checkpoints

Before each experiment, record the phase dependency, exact question, input hashes, prior exposure, modeled services, controls, independent prediction and stop condition. After it, update one canonical result and the current-state/implementation handoff with the dependency removed or the missing input found. Completed v40–v49 contracts are reusable inputs, not pending reruns.

Use the resulting contracts to make implementation decisions. Additional disassembly is justified when it can change an unresolved field rule, supported operation or explicit refusal. Phases 1–5 remain incomplete until their existing exits pass; Phase 6 waits for the supported generator/writer and Phase 7 remains parked. No completion-date estimate follows from the number of decoded functions.

## Tools and acceptance

Use the already established **Codex → REA → Rizin** route for bounded raw SuperH disassembly and bytes, with explicit SH/32-bit/big-endian settings. Reuse the existing instruction harness for declared routines. Independently verify opcode bytes, branch targets, literals and state changes; retain complete REA Evidence and artifact hashes. The [tool assessment](REA-RESEARCH-PLAN.md#tools-and-evidence) records the current provider limits. No new engine installation is a prerequisite for this queue.

REA's upstream [firmware guide](https://github.com/morluto/rea/blob/main/docs/firmware-analysis.md) covers inspection/extraction; it does not provide an NTG1 execution environment. Treat Hopper/Ghidra as conditional aids when their actual architecture/import support is demonstrated. Generator implementation, serialization, ISO writing and viewer work remain ordinary development tasks.

Every investigation must produce one contract or documented stop: exact question and phase dependency; pinned inputs and modeled services; original observations; independent predictions; changed-input and negative controls; unsupported cases; and the next dependency removed. Label the result as **consumer behavior**, **forward generation**, **changed-image software validation** or **device acceptance**.

Reuse completed extraction, search, MMI, relocation, cold publication, policy and runtime-selection studies. Additional replay or disassembly is justified only by a new input, failure or dependency. Both delivery goals retain their own acceptance gates; neither a passing reader nor a restricted rename completes a general map encoder.
