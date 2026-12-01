# Original ETA and generated FE publication

The original XAH initializer publishes generated FE membership bytes in
both firmware images. The dense case also loads 512 primary and eight
auxiliary ETA coefficients and publishes their cache. The sparse case
exercises the original ETA absence branch and still publishes FE. Four
runs reach internal offset 2399600 after dispatcher status 0.
[Independent verification](../../outputs/rea-xah-eta-fe-initialization-2026-11-05/independent-verification-v2.json)

The version 4 FE encoder takes declared keys, ORT groups, flags, ordinals
and section memberships. It requires key 1, unique nonzero keys, strictly
ordered member IDs and an exact disjoint partition of sections. Its record
stride is 14 + 2 × member count. Frame padding follows the final record.
These trials distinguish membership keys 1 and 42 from ORT groups 3 and
127. The dense case assigns sections 0, 2 and 3 to key 1 and section 1 to
key 42. The sparse case assigns one section to each. The tests exercise
two bytes of final alignment, missing default and zero-key rejection,
duplicate keys and invalid partitions. Provider rules for selecting the
keys, groups and memberships remain open.
[FE encoder](../../webapp/ntg/fe_groups.py)

The generated XAH comes through the original native path. The dense member
occupies two physical sectors and the sparse member occupies one. Both
forward the CRC to the temporary view and move the XAH to the top of the
pool. The initializer at 2399466 marks the descriptor at pool +0x3960 using
the owner pointer from the original pool setup. Original 2399482 looks up
`ETA-KOSTEN`. The present path calls 2441748 with the actual relocated
frame address. It reads 522 DWORD operands including the two offsets and
copies 520 coefficients. The absent path emits diagnostic 4238.

Original 2399564 calls dispatcher 2434588 with mask 0x800000 and the
temporary XAH view. Its FE callback 2431272 publishes root +204 through
2429200. The dense case also reaches ETA callback 2430672, which publishes
a separate frame owner at root +14416. After original cleanup, the dense
pool links the marked descriptor to ETA, then FE and then the tail. The
sparse pool links the marked descriptor directly to FE and the tail.
The temporary view loses its backing, length, CRC and links. The complete
pool and all captured state match the independent predictions. The lock
and diagnostic service calls are inherited boundaries. The original
dispatcher supplies the section pointers, ownership changes and status.

The first setup tried to map a second owner pointer over an existing pool
overlay and stopped before the initializer. The second stopped on a
fixture attribute that belongs to the pool bootstrap object. The final
runner uses the retained bootstrap pointer. Its cache snapshot includes
the preceding control-object word, which the first checker omitted.
The corrected checker accounts for that word and checks that it stays
unchanged during ETA publication. All generated inputs and observations
are preserved. The audit checks 817 reached locations, 89 relative
targets, 58 literal loads and 26 computed dispatch transfers.
[Code audit](../../outputs/rea-xah-eta-fe-initialization-2026-11-05/code-audit-v1.json)

The next original stage starts at 2399600. The global database ready word
is still zero at that stop. Static source identifies the path
2399798 → 2148912, with a store of 1 to the readiness word at 2148956.
Reaching that store requires following the original intervening calls.
Then the generated collection can feed range lookup and the published FE
frame can feed membership, default key selection and ORT acquisition.
The enclosing return and complete provider image remain open.
[Readiness source capture](../../outputs/rea-xah-generated-range-lookup-2026-11-05/database-ready-callers.rea.json)
