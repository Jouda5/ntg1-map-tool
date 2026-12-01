# Serialized traffic-code record producer

October 20, 2026. R1 of the [REA plan](REA-RESEARCH-PLAN.md) now reduces the comparison's opaque inputs to serialized sources for an admitted initialized-cache domain. The producer at **2,197,266** obtains type-4 name references and copies four-byte rows from **ZF-NAMEN**, filtering by their stored leading-sign bit. This is a traffic-code compatibility input, not a generator for local road relationships or travel permission.

The [original-instruction harness](../../work/routing_record_producer.py) executes the complete producer, name-list reader, section metadata/cache clients, shared ATTRIBUTE getter, type-map client and bytewise u32 reader. The [independent byte model and audit](../../work/audit_routing_record_producer.py) agree on 240 synthetic scenarios across both software images and 18 source-backed witnesses from V16/V19 Vatican/Monaco. At least the nonempty Monaco witness reaches the established comparison with firmware-produced records rather than desired lists supplied to it.

## Source provenance

All coordinates below are decoded-file offsets; runtime addresses use the conditional `file + 0x0C002000` mapping. The two software identities are unchanged from [the first study](REA-NTG1-RESULTS.md).

| Entry / source | Established operation |
|---:|---|
| **2,197,266** | Produces bounded four-byte record list |
| **2,178,182** | Reads forward descriptor/shared ATTRIBUTE and ordered name references |
| **2,129,692** | Reads ZF version and framed fields +64/+68/+72 into producer metadata |
| **2,474,776** | Selects/populates name metadata cache; admitted initialized member/type path runs |
| **2,130,052** | Reads the ZF header, checks global token identity, associates word/type tables |
| **2,486,248** | Gets reference type through the serialized ZF-LTMAP indirection |
| **2,137,972** | Gets own-release ATTRIBUTE entry-array base |
| **2,394,196** | Gets cached ZF section pointer, using collection stride 376 and slot 120 |
| **2,184,704** | Resolves declared block ownership through the initialized selector cache |
| **2,394,862** | Reads big-endian u32 values bytewise, including unaligned serialized fields |

The exact `ZF-NAMEN` registry callback selects that same collection slot, independently verified in [R4](REA-NAME-SEARCH.md). Thus the table association comes from a named registry, callback, getter and real field reads. The producer diagnostic `xac_get_tmc_of_vector` and reader diagnostic `get_names_of_vector` corroborate their roles; strings alone were not used to assign the source fields.

The descriptor reader follows a shared-attribute backward reference when present, reads the appropriate own-release dictionary entry, consumes declared overrides/scalar/pair fields and traverses the physical name list. Each command contributes a 14-bit name index, with bit 14 controlling continuation; `0x3fff` terminates. It produces at most **32** name references. The encoded runtime reference also carries section/member/type bits; the producer uses its low 16 bits as the row index. Packed global namespace initialization remains a runtime boundary.

For framed ZF section base S:

- Header +36/+40/+44 describes the word table; the reference index selects its two-byte row.
- Its first byte selects a two-byte `ZF-LTMAP` row; the second remap byte supplies the reference type. The admitted version-three path obtains this table through the global cache.
- Only type **4** continues into the producer. Header +64 is required nonzero; +68 locates the four-byte tail and +72 supplies its byte extent.
- Reference index i selects `BE32(S + BE32(S+68) + 4*i)`. The source start-offset check is `4*i < extent`; it does not independently prove the whole four-byte read fits. The harness requires complete source spans.

The [earlier independent text inverse](LOCALITY-TAIL.md) associates these rows with canonical class-4 code text. Bit **19** of the u32 is the text's leading sign (`+`=1, `-`=0). That same bit is ignored by the later comparison mask. This establishes which serialized bit the endpoint selector consumes; it does not assign physical travel direction or external code semantics universally.

## Complete admitted producer behavior

Arguments are R4 packed descriptor/block address, R5 signed byte selector, R6 mode and R7 signed word maximum; stack arguments are a u16 count destination and record-array pointer. It saves/restores R8–R14, PR and the stack. Its local frame is 316 bytes in addition to the 32-byte saved-register area.

The source rejects null output/count pointers with −1. For valid pointers it initializes count zero; a nonpositive maximum returns zero before locking. In the exercised domain, it locks, captures the nonnegative generation number, reads the declared context/section/vector sources and obtains the ordered reference list. Failures leave a negative return; unsupported calls/memory/opcodes stop the harness explicitly.

Let b be row bit 19 and e the incoming signed byte selector. It skips a row when b equals:

| Mode | Effective exclusion selector | For boolean e |
|---:|---|---|
| 0 | e | Keeps b = 1−e |
| 1 | e XOR 1 | Keeps b = e |
| 2 | −1 | Keeps either bit |

Non-boolean selectors in the tested signed-byte domain can retain both bit values. The producer copies each selected row unchanged, preserves name-reference order and duplicates, and stops at the caller maximum. It does not enforce uniqueness. A final generation-number mismatch returns **−1 after output records/count may already have been written**; callers must not interpret such output as success or assume rollback.

The harness explicitly supplies initialized cache ownership (each runtime block belongs to declared section zero/type one), context getter, lock/unlock effects, vector-buffer getter and memcpy. It executes the actual metadata initialization/read path. The tested `cache_hit` switch refers to the **generation/epoch check**, not a warmed name-metadata cache across separate producer calls. Other cache-miss resolvers, the enclosing check's early paths/policies and device initialization remain unproved. Every reached instruction is covered by byte-checked REA output; literal islands are excluded from executable ranges.

## Source replay and verification

The [separate declaration](../../outputs/rea-routing-producer-2026-10-20/source-declaration.json) precedes the new map-field replay. It selects already exposed VA01/MO00 in both releases and each release's own ATTRIBUTE, ZF-TOKEN and ZF-LTMAP. This is reused discovery, without a reserved or geographically matched validation claim. The [R2 fixtures](REA-RELEASE-FIXTURES.md) supply verified release/member identities; their local relationship namespace is kept distinct from these name/traffic-code references.

The independent model scans **5,876 stored descriptors / 11,752 endpoint cases**, with zero rejected model cases. These counts are model/source coverage, not firmware replay of every descriptor. The fixed first-two-per-output-category rule selects **18** firmware witnesses, replayed in both software images. Each Monaco release has exactly one nonempty selected descriptor: V16 member offset **1,018**, V19 **1,016**, endpoint one, producing **`20 f9 93 fe`**. The opposite endpoint produces an empty list. Both Vatican members have zero tail rows. The identical Monaco row is not a second independent semantic validation value.

The comparison harness consumes those actual producer outputs for both strict selectors and agrees with its independent model. This combines source-backed production with the established comparison tail; it does not execute the full enclosing eligibility/selection pipeline or establish its earlier fast paths.

Synthetic controls cover counts 0/1/2/10/32, selectors −1/0/1/2, all three modes and maxima 0/1/10/32: **240 scenarios / 480 paired replays**. Additional tests cover duplicates, physical order, type filtering, negative maximum, epoch-check paths, negative generation, changed generation after writes, source identity and malformed dictionary identity. Thirteen local REA captures check **6,648 returned byte rows** against the immutable software; the paired source/literal check and replay visit **962 distinct instruction addresses**. This does not claim all decoded branches were exercised.

Reproduce from the repository root, choosing a new audit destination:

```sh
python3 -m unittest discover -s work -p test_routing_record_producer.py -v
python3 work/audit_routing_record_producer.py --out /tmp/rea-routing-producer-replay.json
```

The [audit](../../outputs/rea-routing-producer-2026-10-20/audit.json) retains exact member/ISO coordinates, header/table/tail bytes, current section hashes, calls, branches and source results. [REA evidence](../../outputs/rea-routing-producer-2026-10-20/rea-evidence-bundle.json) retains provider output. No production reader/writer, source ISO, coordinate guard or edit admission changed.

## What this changes next

The original producer study reduced R1's serialized-input boundary. The follow-up below now closes both enclosing producer paths, cache/error propagation and fast exits in a declared initialized-cache domain. R2 must still independently establish local relationship applicability, rank/bit-8, ordering and generation inputs; substituting this traffic-code producer for those requirements would answer a different question. Straight-connection/branch/reversed-endpoint generation remains blocked on those missing inputs. No encoder phase is complete.

## Complete enclosing compatibility operation

October21 follow-up: [the full bounded operation at3,400,816](../../outputs/rea-routing-enclosing-2026-10-21/FINDINGS.md) executes both original serialized producers, original identity/canonical-alias helpers, caller/global caches, comparison and error returns. Neither the compared lists, equality result nor final compatibility answer is hooked. Context/buffer ownership, locks/diagnostics and copying remain declared runtime boundaries.

Both producer paths use mode1 and maximum10. In one branch the current/other lists use the supplied endpoint selectors; the other branch reverses list order and complements both endpoint selectors. Source order, duplicates and truncation are retained. An identity/alias fast success copies the caller's six-byte cache and can bypass generation checks. Count0/1 cache forms avoid production; count2 is a recomputation sentinel. Full global-cache hits use the existing key/rows, and misses publish actual producer output. A successfully published first cache can survive a later producer failure; no rollback is assumed. Empty output-cache row data has no semantic value when its count is zero.

The [completed synthetic audit](../../outputs/rea-routing-enclosing-2026-10-21/audit-final.json) passes2,039 scenarios /4,078 original executions. The [source audit](../../outputs/rea-routing-enclosing-2026-10-21/source-final.json) adds208 V19 ordered descriptor-pair scenarios /416 executions, plus20 image-specific actual-produced cache compositions /40 calls. Complete retained Vatican/Monaco members and their own-release global sections match prior source hashes; no ISO was reopened. Eight focused tests pass. These4,534 executions cover all406 enclosing instructions; the [verification](../../outputs/rea-routing-enclosing-2026-10-21/verification.json) checks all1,519 executed offsets and explains the single infeasible conditional outcome within this domain.

The [44-file manifest](../../outputs/rea-routing-enclosing-2026-10-21/manifest.json) and byte/branch verification were independently rechecked during integration, with [zero errors](../../outputs/rea-integration-2026-10-21/routing-enclosing-parent-verification.json). V16 source replay and arbitrary cache/context transitions are not claimed. The global key does not encode every branch/generation input; its validity and invalidation lifecycle remain external requirements.

This removes the opaque enclosing compatibility answer for the admitted runtime domain. It does not supply the candidate target lookup, policy provenance or a local relationship generator. The next main-track question is an independently generated applicability/rank/bit8/order input for one controlled relationship. Cache-lifecycle tracing is useful only when needed for that supported operation. No legal-travel, quantity-packing, writer, image or phase-exit claim follows.
