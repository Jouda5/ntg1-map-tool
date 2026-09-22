# Approach review — September 17, 2026

**The decoder project remains worth pursuing. Continuing the present sequence of geometry/rounding searches as its main strategy is not justified.** A fuller content viewer and a restricted structural writer have concrete next steps. A general encoder that creates working new road networks remains unproven; the existing results do not support a probability or completion estimate.

This review compares the 30 existing documents under `docs/`, the README, the 100 Python scripts and one Swift probe under `work/`, and the relevant production and audit code with the implementation plan. It examines source logic, report totals, dependencies and validation scope. It is not a new whole-disc audit or a line-by-line correctness proof of every experiment. The revised [plan](IMPLEMENTATION-PLAN.md) is the execution queue; the [work index](../work/README.md) records which algorithms to retain, park or retire.

## What has lasting value

| Capability | Assessment | Evidence and practical limit |
|---|---|---|
| Container/section/node/payload reading | Keep as the foundation | Checked framing, reciprocal addresses, attribute inheritance and several relocation/inverse primitives exist in Swift. Some early whole-disc evidence used the damaged image; it must retain that provenance. |
| Geographic graph display | Useful now | Fixed ED722 coordinates have independent geographic checks. The app draws node-to-node links; complete curves and labels are still missing. |
| Specific generated fields | Real encoder progress | Local endpoint modes, source-bit mask `0x1C18`, side minimum `0x0007`, hierarchy index/block-list storage, XAC boundaries, and the Q15 block scale have explicit rules and scoped checks. They do not generate relationship applicability or hierarchy semantics. |
| Cost-table and packed-quantity interpretation | Keep, with conditions | The integer cost lattice has strong scoped evidence. The residual's interpretation as a geometrically computed angle is a further hypothesis. |
| Counterexamples and independent numerical checks | Keep as regression evidence | They eliminate specific complete explanations and prevent repeating them. Passing a verifier establishes the reported calculation, not a vendor algorithm. |
| General route generation and new-map import | Not established | Required relationship selection, access/turn semantics, hierarchy construction, names/search, cost generation and unit behavior remain open. |

The source decoder does not need the original compiler's cost formula merely to **read an existing stored cost**. The formula became a blocker because the work shifted toward generating new values. Likewise, a consumer-compatible new database need not necessarily be byte-identical to the vendor compiler's output. That alternative would require established field semantics and independent device behavior tests; it does not justify installing the approximate candidate.

## Where the approach stopped producing a decoder

**1. Exact packing was easily confused with prediction.** In `integer_cost_probe.angular_range` and `IntegerLocalCost.angularRange`, the stored cost and length constrain a residual `A` under `C <= w*L + a*A < C + step`. Packing that inferred residual back into the source word checks the arithmetic contract. It does not calculate `A` from map inputs.

This is not wholly vacuous evidence: the v24 fresh audit has 122,054 compatible records, 118,946 unique residuals, and only 5,336 cost intervals as wide as the angular coefficient. Many observations therefore constrain the residue strongly. However, no source field independently identifies those residuals as sums of rounded heading changes.

The v25 report makes the difference visible:

| v25 measure | Result |
|---|---:|
| `exact_cost_word_reconstructions`, with source-inferred residuals | 135,948 / 135,948 |
| `geometry_exact_cost_word`, with the fixed stored-coordinate candidate | 97,560 / 135,948 |
| Joint geometry matches on its original fresh cohort | 89,660 / 126,050 — 71.13% |

These are eligible directional records, not a percentage of the database decoded. Branches, mixed coefficients, side links and nonzero length exponents exclude substantial additional scope. The Python/Swift implementations and the reports distinguish the counts correctly; progress summaries must do the same.

**2. The precision solvers answer an inverse feasibility question.** `joint_integer_geometry.solve` and `shared_x_precision.solve` take the desired length/angular quantities as inputs and find coordinates compatible with them. Their witnesses are useful for rejecting overstrong impossibility claims. They are not recovered geometry, and more witnesses do not supply a forward map compiler. The v28 X/XY screens are conservative relaxations: rejection is informative within the model; survival is not even necessarily a shared-coordinate witness.

**3. The proposed complete explanation has already failed.** Three raw-checked FI2G paths reject the fixed v25 kernel even with continuous half-cell variation in both axes and common cell-origin shifts. One needs angular residual 410 where the relaxed maximum is 360. Another requires 225 where the minimum is 241. A universal extra positive penalty cannot repair these opposite-sign discrepancies. Retain the kernel as a baseline; retire coordinate quantization alone as its completion strategy. These conclusions do not exclude other metrics, preprocessing, geometry sources or meanings of the residual.

**4. More records from the same subset do not reveal the missing variables.** The v27 support audit finds 67,974 reciprocal-deduplicated summaries over 380,403 distinct interior links, with no interior-link overlap between paths. In the additive model, one total per path cannot independently recover all component lengths. This does not prove the entire DVD lacks such information; it explains why repeating this subset's inverse searches is unlikely to find it. Its original fresh members have also become discovery/regression data through reuse.

**5. The plan created a dependency that the software does not have.** Phases 2–5 received little implementation attention while Phase 1 expanded through ten analyses. Names, metadata and a no-change member repacker can advance before exact costs. `NameDecoder.table` currently exposes dictionary tokens and search anchors; it does not decode the compressed name stream. `build.sh` excludes the experimental local-cost and integer-geometry implementations from the app, so retiring those research candidates does not remove working viewer features.

## Disposition of old approaches

| Approach | Decision |
|---|---|
| Old coordinate wrapping/descriptor scanning in `geometry_probe.py` and its three dependent scripts | Archived together under `work/archive/recovery-era/`. Superseded by explicit extended-coordinate and payload framing in Swift. Their hard-coded recovery paths are not current source admission. |
| Manual per-tile geographic calibration | Completed/superseded for the supported ED722 viewer. Do not reopen without a geographic counterexample. |
| Attribute-rank/bearing/name-continuity hierarchy selection; broad class-01 neighborhood inclusion; summary bit 8 copied from attribute bit 19 | Retired as complete rules because their retained counterexamples already reject them. Keep fixtures and constraint tools. |
| v21 summary-cap interpretation | Superseded; the decoded side minimum is not a justified direct lookup for that cap. |
| v23 pair-category/order correction | Parked partial correlation. Equal-reciprocal changes and unresolved path/ordering semantics prevent treating it as a decoded junction algorithm. |
| Broad heading/norm/scale sweeps, per-case fitted coordinates, larger witness collections | Stop as default work. The finite tested families remain negative evidence; an arbitrary new family needs a new source-derived reason. |
| Disjoint-summary deconvolution and the repeated nearby-companion search | Closed for the checked subsets. Reopen only for independently associated observations outside those scopes. |
| Cost lattice, exact field inverses, rational enclosures and independent verifiers | Retain. Their scope is part of the result, and historical algorithms remain byte-unchanged for report hash verification. |

Existing reports and selection manifests stay in place. Removing them would erase rejected hypotheses, source addresses and cohort history. The [work index](../work/README.md) removes the retired branches from the active queue without breaking the remaining import graph or hashed evidence. Old audit wrappers that hard-code `ntg1.iso`/`ntg1.map` are documented as historical reproduction commands, not current validation instructions.

## Revised direction and stopping rules

**Next: decode one small name table completely.** This directly advances the original full-content viewer goal. Export raw token definitions, the compressed region, anchor offsets, declared counts and name IDs. Work on one small table, freeze a grammar, then test on another table whose compressed contents were not used to choose it. Success requires exact stream consumption, exact counts, anchor/ID resolution and independently checked visible text. Re-encoding with our own inverse alone is insufficient. If unresolved controls prevent completion, retain their exact byte ranges and competing interpretations; do not label token fragments as decoded names.

**Then: integrate a restricted no-change member repacker.** Rebuild known fields/sections from parsed structures, explicitly preserve opaque spans, and compare against the source. Copying the entire input buffer does not count. Build a dependency inventory for offsets, counts and integrity data. Permit relocation or mutations only where every affected dependency is known; reject the rest. This tests whether individual inverse primitives actually compose, with useful results even while costs remain unknown.

**Routing semantics should resume as an independent track.** The incidence-pair metadata grammar has three retained `FE` escape cases and unresolved ordering; local controls, bit-8 counterexamples and branching references offer source-linked questions independent of floating-point arithmetic. A bounded task should establish one field rule or one explicit unresolved escape, not assign a permission meaning from a geographic correlation alone.

**Cost research is now evidence-gated.** The three FI2G failures and five neighboring controls remain the diagnostic set. A single bounded source-association audit may check whether they use another stored input or aggregation level. Do not resume parameter/rounding searches unless that audit supplies an independent relationship, an independently decoded quantity, or executable evidence from the actual consumer/producer. If it supplies none, leave the branch parked. A later edition, genuine compiler input/output pair, or available unit software could add information, but their availability and usefulness have not been established here.

For every resumed research task, specify the source observation, hypothesis, negative control, reserved validation cohort, and deliverable before running it. At the end of one bounded session, either establish a rule/new observable or record why the branch stops. An improved fit or a larger collection of target-conditioned witnesses alone does not extend the task.

## Viability decision

- **Fuller decoder/viewer:** credible, with several concrete independent leads. Complete text, geometry and routing semantics are not guaranteed.
- **Restricted source-preserving writer:** credible next engineering milestone. It can validate serialization without promising new roads.
- **General new-map encoder:** still a research objective, not an implementation-ready project. It needs generated relationship/hierarchy data and meaningful behavior validation, not just a better local cost fit.
- **Continuing the current precision-search loop unchanged:** stop. It has useful negative results but no demonstrated route to the remaining forward algorithm.

If source-independent cost generation remains unidentifiable after new evidence is sought, document that limitation and choose explicitly between continued content decoding, restricted edits that preserve dependent quantities, or further research requiring another source of evidence. Do not promise that enough additional searches must recover the vendor compiler.

## Checks performed for this review

All **96 Python tests** passed with `python3 -m unittest discover -s work -p 'test_*.py'`; the Swift synthetic suite passed with `sh explorer/test.sh`. These check implementation health, not complete decoding. Report totals above were recomputed from the v24/v25/v27 JSON files. No full-disc audit, new formula sweep, app feature change or hardware test was performed. Original ISO/map files were not changed.
