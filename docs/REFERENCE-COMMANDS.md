# Hierarchy command experiments — analysis 0.10

> Planning status, September 17, 2026: this is an evidence note; its next-step paragraphs are historical. Use the [implementation plan](IMPLEMENTATION-PLAN.md) and [approach review](APPROACH-REVIEW.md) for current work.

This pass uses `mbndvdca-entg1v19.iso`, admitted through the normal strict `Disc` reader with all nine vendor manifest checks passing. It does not bypass integrity checks or use the unresolved recovery ISO. The GPS conversion is the existing empirical ED722 formula: longitude = X / 72000, latitude = Y × 0.000009. No new OSM requests or fitted geographic constants are involved.

## Revalidated anchors and expanded fixtures

All **2,028** path starts across **11** detailed tiles match their independently decoded higher-level source coordinates exactly. The sample includes CZ00, FRDX, DE28, GR0V, BE00, FR00, IT00, NL00, SP00, SW00 and FI00. UK00 and AT00 were requested but did not supply a usable selected level-3 pair; they are explicitly listed as skipped. This is sample coverage, not a replacement for the historical whole-disc audit.

The new fixture exporter retains source member offsets/sizes, vector section offsets, graph points and reciprocal edge addresses, expanded attribute words, higher-level graphs, raw commands and indexes. It deliberately omits unrelated names and record payloads to keep generated fixtures smaller. Original payloads remain addressable in the verified image.

## Absolute opcode: additional-link-count hypothesis

For an absolute command immediately followed by another absolute command within the same indexed path, first traverse the addressed edge. Then hypothesize that opcode `N` describes **N additional links** before the next explicit anchor. There are 384 such pairs, of which 299 have nonzero opcodes.

A fixed heuristic chooses an outgoing link other than the incoming edge, prefers an identical expanded attribute word when available, and then chooses the straightest node chord. Bearings use the local tangent-plane scaling from the existing GPS formula. This reaches **368/384** next anchors. It is not an execution rule: **16 failures remain**, and matching an endpoint does not prove the intermediate route.

| Hypothetical continuation rule | Endpoint matches / 384 |
|---|---:|
| First connection in record order | 204 |
| Last connection in record order | 193 |
| Straightest native-coordinate chord | 346 |
| Straightest geographically scaled chord | 347 |
| Equal attributes preferred, then native chord | 368 |
| Equal attributes preferred, then geographic chord | 368 |

On the same 299 nonzero-opcode pairs, using N−1 additional links produces **0** endpoint matches, N produces **283**, and N+1 produces **1**. This supports the count hypothesis without proving the continuation selection rule. A bounded undirected breadth-first search reaches every next anchor within N hops; 316 have shortest hop count exactly N and 68 admit shorter alternatives. These searches ignore permissions and costs, so those shorter alternatives are not evidence of valid shortcuts.

## Compact bytes: a useful negative result

There are **69** paths where a zero-opcode absolute command already ends at the exact higher-level destination and is followed by one final compact byte. The trailing values are `81` (3 cases), `82` (3), `84` (25), `85` (34), and `87` (4), in hexadecimal.

In GR0V, three such final `81` bytes occur after explicit edges already at the destination. An unconditional interpretation of `81` as one extra nonzero-displacement edge is therefore inconsistent with these paths under the established path grouping. This does **not** prove compact bytes are ignorable, nor establish whether they control traversal, state, reuse or another structure. They remain preserved and unexecuted.

## Smallest failed continuation fixture

Start with NL00 command-stream byte **214**, absolute word **61794** (`0x0000F162`), opcode **2**. The next absolute command is at stream byte **219**. Its opcode is zero and its reference word is **45471** (`0x0000B19F`). Addresses below are member-relative bytes in `ED722_NL00_1.xac`.

After traversing descriptor **40520**, exactly one two-hop non-backtracking graph walk reaches the next anchor: descriptors **40664**, then **40652**. This is conditional graph evidence for the count hypothesis, not a legal-route assertion. The competing branch is descriptor **40668**.

| Descriptor | Expanded attributes | Raw descriptor and payload words |
|---|---|---|
| 40520, incoming | `00011084` | `F1A8 87FF 8001 1084` |
| 40664, required first additional link | `00011064` | `F1A2 082B` |
| 40652, required second additional link | `00011064` | `F19A 0825` |
| 40668, competing branch | `01011084` | `F1B0 0168` |

All four have local mode zero. The junction after the incoming edge is at approximately **4.23540278° E, 51.392574° N**; the next anchor is **4.237875° E, 51.396903° N**. This small case is a better next decoding target than the 63-step failures. Inspect attribute bits and traversal orientation here before changing the continuation model, then test any rule against every other failure and a fresh sample. These attribute values alone do not establish one-way or road-class meanings.

## Reproduction and outputs

Run from the project root:

```sh
sh explorer/test-reference-commands.sh
# Optional verified source path:
sh explorer/test-reference-commands.sh /absolute/path/to/verified.iso
# Repeat hypothesis comparisons without re-reading the ISO:
python3 work/reference_command_probe.py
sh explorer/test.sh
```

The first command compiles the Swift fixture exporter, strictly verifies the source, checks anchor invariants, and runs the Python comparisons. Only derived outputs are replaced:

- `outputs/reference-command-fixtures-v10.json`: verified-source graph and reference fixtures, with anchor audit summaries.
- `outputs/reference-command-analysis-v10.json`: all comparison counts, 16 failed walks with exact commands and addresses, two-step constraints, and 69 exact trailing-byte controls.
- `outputs/reference-command-counterexamples-v10.geojson`: the 16 rejected heuristic walks and their independent target points, geographically positioned for GIS inspection. Features explicitly identify candidate walks as rejected; the lines are node chords, not decoded road shapes.

The app decoder and encoder primitives have not been taught these unproven heuristics. The remaining blocker is the exact continuation/compact-command grammar, followed by path quantity aggregation. Rebuilding the app is unnecessary for these analysis-only tools.

## Follow-up: packed-field ranking experiment

A separate 70-rule exploratory sweep compares minimum/maximum values of contiguous attribute fields, using geographic bearing to break ties. Of the fields tested, minimizing **bits 0–2** performs best: **371/384** next-anchor matches. This is further evidence that these bits affect continuation priority, but it does not identify their vendor meaning or legal-access semantics.

A second sweep first minimizes bits 0–2, then ranks a second field. Its best rules reach **373/384** by minimizing bits 8–12 or bits 5–12. Eleven failures remain. These rules were selected on the same sample and have not passed a held-out test; their higher scores must not be promoted to an encoder contract. The NL00 junction remains a particularly useful constraint. Simple tests excluding links based on a set bit 24 did not solve the general continuation problem, so that bit is not assigned a one-way meaning here.

Reproduce the full comparisons, including lower-scoring alternatives:

```sh
python3 work/reference_rank_probe.py
python3 work/reference_rank_probe.py --low3-first
```

These write `outputs/reference-rank-sweep-v10.json` and `outputs/reference-rank-secondary-v10.json`. Both explicitly label the results as exploratory. Next, resolve the shortest failure using node/link attributes and reciprocal orientation, then validate a fixed rule on new tiles before expanding compact command execution.

## Follow-up

[REFERENCE-PATH-CONSTRAINTS.md](REFERENCE-PATH-CONSTRAINTS.md) records fresh-tile evaluation, street-name counterevidence and exact graph constraints for 786 adjacent-reference segments. Its 658 unique conditional walks provide stronger investigation fixtures than the earlier heuristic paths; 128 segments remain ambiguous.
