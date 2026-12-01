# Version-5 numeric address generation — November 4, 2026

The additive [numeric codec](../../webapp/ntg/house_numeric_codec.py) generates
numeric groups from positive integer endpoints and a declared step of one or
two. Original firmware publication, indexed open/parser and number-membership
instructions validate all 50 predeclared profiles on both software images:
100 paired executions and 688 membership queries. Complete 128-byte numeric/
reference contexts and EOF effects agree with the semantic model. This closes
a bounded numeric serialization dependency of Phase 4; section-count, street/
road associations, locality/postcode and address-image generation remain open.

## Supported encoding contract

The low flag nibble selects the left numeric descriptor, the high nibble the
right. Left/right are the reader's slots; the physical road-side assignment
has not been established by this experiment. Equal endpoints normalize to
class 5 in the original runtime context.

| Nibble | Version-5 payload and semantic value |
|---|---|
| 0 | Absent side; no numeric bytes. |
| 1 | One unsigned byte, a single number. |
| 2 / 3 | Two unsigned byte endpoints; inclusive range with step 1 / 2. |
| 5 | Variable-width single number: first byte has eight data bits, subsequent bytes seven, minimum two bytes; high bit of each subsequent nonfinal byte continues. |
| 6 / 7 | Two big-endian unsigned 16-bit endpoints; step 1 / 2. |
| 8 / 9 | Two bytes: first endpoint is `((head & 3) << 8) | tail`; signed step count is `(head >> 2) - 32`. Last endpoint adds that count times step 1 / 2. |
| A / B | Big-endian unsigned 16-bit first endpoint, then a byte whose value minus 128 is the signed step count; step 1 / 2. |
| C / D | Right descriptor only: two nibbles biased by 8 add to the left first/last endpoints; step 1 / 2. |
| E / F | Two variable-width endpoints using the nibble-5 integer form, each biased by 65,536; step 1 / 2. |

The codec chooses a compact supported form, validates positive signed-32-bit
endpoints and parity, and refuses unsupported ranges crossing the extended
endpoint boundary. Small crossings can use the signed-delta forms. Derived
right ranges are explicit opt-in, require matching steps and offsets −8…7,
and are verified as separate cases. Absolute references admit block 0…127 and
word index 0…16,383, with explicit chain continuation. Road existence,
ownership and relocation still require independent map validation.

The controlled frame has version 5, an empty street 0, one generated street 1,
a terminal index and aligned storage. **Header +36 is supplied as 1 solely to
pass the known positive runtime gate.** This experiment derives no general
section-header count. Source count hypothesis 913 versus stored 940 remains
rejected; do not tune a replacement to that answer.

## Original-code evidence and historical decoder corrections

The previously retained [parser capture](../../outputs/rea-house-number-2026-10-27/house-numeric-parser.rea.json)
supplies the instruction evidence. Nibble 5's version-5 paths are at
3323842–3323916 / 3324266–3324340; compact 8/9 paths at
3323964–3324020 / 3324404–3324460; A/B paths at
3324022–3324080 / 3324462–3324520; right C/D at 3324522–3324570;
extended E/F at 3324082–3324184 / 3324572–3324674.

The frozen historical `HouseNumberDecoder` inferred nibble 5 as fixed u16,
8 as empty numeric data, 9 as a modified single, and C–F as derived forms on
either side. Those interpretations are superseded for this version-5 numeric
scope by the original-code evidence above. The additive codec preserves old
frozen inputs. Existing bounded production group/position APIs admit only
their independently verified profiles and are not widened by this module.
General historical-decoder output for the corrected formats is not validation.

Low nibble **4** is a separate control in version >2: the parser stores the
high nibble at context +42 and reads another flag. It does not parse an
ordinary right descriptor/reference at that point. Right nibble 4 and left
C/D are outside this encoder's admitted grammar. Low-4 controls and corrected
wide forms are a concrete next source-grammar investigation; their presence
or contribution to header +36 has not yet been established.

## Verification and limits

Inputs and implementation hashes were declared before original execution in
[declaration.json](../../outputs/rea-house-numeric-encoder-2026-11-04/declaration.json).
The [trial report](../../outputs/rea-house-numeric-encoder-2026-11-04/v1/verification.json)
contains all 50 paired records and 688 queries. Endpoint neighbors, interior
values, ascending/descending and step-two behavior are checked from semantic
inputs, independently of numeric decoding. Original ABI preservation and
read-only serialized input are enforced by the inherited harness; warm
publication/storage, locks and diagnostic services remain explicit boundaries.

The [code audit](../../outputs/rea-house-numeric-encoder-2026-11-04/code-audit.json)
checks 1,375 executed locations, 187 encoded relative branch targets and
64 literal loads against retained REA observations and both original images.
It independently checks 26 distinct observed membership-table dispatches.
Only membership edges were retained by the runner; parser edge coverage is
not claimed. REA captures are reused code evidence, not fresh firmware runs.

All five [test groups](../../outputs/rea-house-numeric-encoder-2026-11-04/report-tests.log)
pass, including domain/reference/derived-range refusals and 16 deliberately
corrupted or incomplete reports. These supplement original execution; they
do not prove complete malformed-stream behavior or all numeric boundaries.
No source/member/ISO or viewer was modified, and no hardware was exercised.

Reproduce saved-report verification with `python work/verify_house_numeric_encoder.py`
and `python work/test_house_numeric_encoder.py`. The declaration and original
runner use exclusive creation; replay into an explicitly new evidence version.
