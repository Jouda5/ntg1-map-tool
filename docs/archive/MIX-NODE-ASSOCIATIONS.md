# MIX node identities and FE operands — v74/v75

## Result and scope

Both finite discovery trials stop without an admitted reference meaning. V74 rejects all 24 declared common-point address models on eight selected MIX candidate rows. V75 finds no source/neighbor association for any of eight retained-FE operand models. **822 Python tests pass**. Phase 2 remains incomplete; no quantity rule, relationship generator, travel permission or export is added.

This follows the [v71–v73 storage/context study](GLOBAL-RELATION-TABLES.md). The original MIX layout/count hypothesis remains failed: 10,758 candidate rows versus a proposed 7,349 count. Association trials operate on those retained candidate fields; they do not repair that hypothesis or validate the complete MIX grammar.

## V74 declaration and source checks

The [selection](../../work/mix-node-selection-v74.json) pins 3,975 bindings before source/association scoring. Within each observed tuple count (two, three, four, five), discovery selects the first and last row. Eight other rows at the one-third/two-thirds positions are withheld from this trial. Association reservation does not claim historically untouched DVD bodies; members can overlap and some have earlier reader coverage.

Discovery rows are `0, 16, 521, 5403, 8576, 10461, 10732, 10757`, containing 28 tuples. All referenced lower first-word values select both fine (`_1.xac`) and coarse (`_2.xac`) member candidates using the established tile-header inventory. Competing literal/masked global block IDs select source blocks using the established vector catalogue; no POI bodies are decoded.

Fresh native admission verifies the nine expected vendor MD5 payloads, complete global/MIX hashes and selected tuple fields. Independent Python rereads and checks the complete member hashes, frames, backlink coordinates, declared counts and source headers. Their complete inventories agree on:

- **56 members, 626 vector sections and 1,008,059 nodes**.
- **56 competing global control blocks and 73,624 nodes**.
- Every target set and score for all 24 models.

The native extractor uses the established geometry reader at block scope; the raw verifier independently walks group/backlink/node records. These are coordinate/address checks, not a new audit of legal routes or every payload meaning.

## V74 models and retained failures

For each fine/coarse tile namespace, test flat node ordinals and boundary-node ordinals (zero/one based), member byte/word addresses and block byte/word addresses. For literal/masked global IDs, test block node ordinals (zero/one based) and block byte/word addresses. The fixed success predicate requires exactly one coordinate common to every tuple in a row. Every resolved and unresolved target remains in the reports.

| Models | Complete discovery result |
|---|---|
| Fine boundary ordinal, zero based | 1/8 rows; row 0 has common point `[-57936,5296532]` |
| Fine boundary ordinal, one based | 1/8 rows; row 0 has common point `[-57933,5296547]` |
| Other 22 models | 0/8 rows each |

The two isolated row-0 matches select different coordinates. No model passes the complete discovery set. The declared reserve gate therefore keeps the eight withheld associations untested. No rule is revised against those rows.

This rejects these models as complete common-point identity explanations. It does **not** disprove noncoincident connections, other entities/orderings or a tile namespace whose second word has another meaning. Bounds and an isolated match do not establish a reference.

## V75 separate FE-to-MIX trial

The [selection](../../work/fe-mix-selection-v75.json) pins 3,987 bindings before scoring. All three retained FE witnesses are reused discovery: two NL00 nodes with big-endian operand 989, and one DE01 node with operand 566. No new FE body/sample is selected.

Eight models combine big/little endian with direct scalar, scalar low 16 bits, zero-based row ordinal and one-based row ordinal. Every scalar collision and selected row is retained. Candidate tuple lower first words are screened for the own tile and the own tile plus its established directory neighbors. This is a necessary **local-association test**, not an assertion that all FE references must be local.

Every model has **zero own-tile and zero own-or-neighbor hits**. Direct/full and low-16 scalar models find no candidate row for these operands. Big-endian ordinals resolve rows, but their tuple values do not match the local context; little-endian ordinals are outside the candidate sequence. The complete native/producer/raw predictions agree.

The native predictor reuses pinned v62/v68/v72 source fields. Python independently re-admits the current ISO, rechecks all global/MIX/directory bytes, complete NL00/DE01 hashes, every retained node/metadata byte and raw-derived node coordinates. This is not a fresh native ISO run or reserved semantic validation.

## Tests, evidence and next work

V74 adds five tests for common-coordinate requirements, ordinal bases, byte/word units, namespace refusal and ambiguous target sets. V75 adds four tests for source/neighbor separation, scalar collisions, ordinal bases and refusal. Full suites pass at **818** and then **822** tests.

- [V74 native discovery](../../outputs/mix-node-association-v74/discovery-native.json), [independent verification](../../outputs/mix-node-association-v74/discovery-verification.json), [final ledger](../../work/mix-node-v74-evidence.json): **3,981 bindings verified**.
- [V75 native prediction](../../outputs/fe-mix-association-v75/native.json), [independent verification](../../outputs/fe-mix-association-v75/verification.json), [final ledger](../../work/fe-mix-v75-evidence.json): **3,993 bindings verified**.
- Source/code: [V74 extractor](../../work/MixNodeSourceV74.swift), [predictor](../../work/mix_node_association_v74.py), [raw verifier](../../work/verify_mix_node_association_v74.py); [V75 auditor](../../work/FEMixAuditV75.swift), [predictor](../../work/fe_mix_association_v75.py), [raw verifier](../../work/verify_fe_mix_association_v75.py).

Keep both finite families stopped. Next separately capture literal member-header/non-POI section/index context in the existing discovery members to identify a possible tuple entity/order source. Keep opaque fields and unproved meanings explicit; do not expand flat-node or scalar/row models without a new source association. Review any result against the Phase 1/2 foundation gates. Apps, production writer, source ISO and prior frozen evidence remain unchanged; no new app/hardware test was performed.

## Subsequent source context

[V76–v79](MIX-MEMBER-NODE-CONTEXT.md) completes the proposed member/layout context and identifies three XAC words as mirrors of named-section words. This supplies a separately testable name/locality-record ID question, with 831 tests passing. The original finite point/FE families stay stopped; their prior next paragraph above is historical.

## Subsequent name-record association

[V80/v81](MIX-NAME-IDENTITY.md) supports fine-member zero-based ZE-NAMEN record IDs on eight discovery/eight reserved MIX rows, with common raw text/class on all 56 tuples and 836 tests. The original MIX count failure and earlier stopped models remain unchanged. Optional tag/trailer context is the next separate question; no FE/travel generator or integrated export is admitted. Earlier next-task paragraphs above are historical.
