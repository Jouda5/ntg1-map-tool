# Source directory, native delivery and the fixed Vatican rename

October 27, 2026. The original firmware now registers the complete retained
256-row FLDB directory, delivers each saved whole-member layout through the
native extent/read path, publishes its name frames and reads the target name
after cleanup. All six cases pass independent state and byte checks. This
advances D1a/D1b; allocation and changed-image admission remain false.

The [execution contract](../../outputs/rea-source-extent-2026-10-27/whole-source-contract.json)
freezes 1,989 inputs, including all 1,944 unchanged inputs from the
[CRC checkpoint](REA-MEMBER-CRC.md). It reuses the already verified original
case in image 0 and executes the other five cases without changing the contract.
The [independent verification](../../outputs/rea-source-extent-2026-10-27/whole-source-independent-verification.json)
passes for the complete matrix.

## Actual source metadata and the remaining synthetic boundary

The experiment uses the exact retained header and directory of
`kN172EUx13_2.db_XAC`: source ISO offset 16,650,240, carrier size 133,203,968,
544-byte header and 256 directory rows of 36 bytes. Only the selected row's
length and CRC change for the saved baseline and edit. Every other row remains
byte-exact. The optional `!dbinfo0001` directives are retained and parsed by
original firmware; the earlier one-member mount fixture omitted them.

The outer CD001 volume and root-directory record remain the declared RAM
fixture, with the carrier starting at LBA 32. This is execution with real FLDB
metadata inside a synthetic filesystem shell. It does not demonstrate mounting
an actual source ISO, its Joliet tree or a changed disc image. No source ISO or
unrelated member body was opened by this study.

The new source-memory boundary marks every unretained physical byte unknown.
A firmware read before an original write defines that byte stops the case.
Known header, directory and member spans alone are supplied to raw-sector IO.
Ten guard/index/accounting tests pass, including partial writes, unknown reads,
extent aliases, crossing a neighboring sector and incomplete metadata.

## Directory ownership and the corrected neighbor

The target is row 253, **not the last member**. Earlier “last-member” wording
in the frozen CRC handoff and initial extent question was incorrect. The
[retained correction](../../outputs/rea-source-extent-2026-10-27/source-position-correction.json)
supersedes that wording; no writer was admitted on that assumption.

| Row | Member | Relative start | Original length |
| --- | --- | ---: | ---: |
| 253 | `ED722_VA01_1.xac` | 133,187,584 | 11,540 |
| 254 | `ED722_VA01_2.xac` | 133,199,872 | 956 |
| 255 | `ED722_global.tlt` | 133,201,920 | 1,200 |

Independent [directory accounting](../../outputs/rea-source-extent-2026-10-27/declared-extent-accounting.json)
checks all 256 entries: unique names, aligned payload starts, complete metadata,
carrier bounds and nonoverlapping physical footprints. The selected member's
six-sector footprint ends exactly at row 254's start in all three layouts.
The original native worker requests exactly these six sectors, LBA 65065–65070
in the declared RAM shell, and never requests the neighboring member's sector.

This establishes separation from every *declared directory member*. It does
not establish that formerly unreferenced padding has no other owner or consumer.
That distinction still prevents allocation/image admission.

## Paired whole-file results

| Layout | Member bytes | Generated CRC | Unread physical padding | Images passed |
| --- | ---: | --- | ---: | ---: |
| Original | 11,540 | `0x276A7678` | 748 | 2/2 |
| Baseline | 12,124 | `0x16AAFFEB` | 164 | 2/2 |
| Edited | 12,136 | `0xC83FD2F6` | 152 | 2/2 |

For every case, the independent verifier checks:

- All 8,544 live native-index bytes, the 2,228-byte device table and 5,000-byte
  registry, including the normalized dbinfo text, all names, sorted index
  entries and runtime checksums.
- Complete provider/configuration and worker queue states, the actual native
  extent/read forwarding chain and the exact six-sector request.
- Whole-file construction/load/cleanup and getter returns, complete collection
  transitions, and every known byte in the 65,536-byte pool.
- An explicit partition of known pool bytes and unknown physical padding;
  unknown padding is excluded from all physical-byte equality claims.
- Native optional metadata outputs for both length and regenerated CRC, with
  output guards, and original post-cleanup name readback.

The edited result is `CENTRO DEL BOSCO, VIALE EXTENSION`. Original and baseline
retain `CENTRO DEL BOSCO, VIALE`.

The registration's seven-sector metadata read initially brings 4,576 unknown
physical bytes into RAM. Original index construction overwrites part of that
scratch storage before reading it. The residual 480 unknown scratch bytes stay
outside the complete live index. They remain unknown in every completed case.
The target member's 748/164/152 bytes of sector padding likewise remain unknown
and unread. Legacy internal full-backing digests in inherited call records are
not evidence about these bytes; the independent verifier scores the explicit
known/unknown projection instead.

The [code audit](../../outputs/rea-source-extent-2026-10-27/whole-source-code-audit.json)
checks paired instruction bytes at 9,109 executed offsets, 870 raw branch
targets and 899 literal reads using 191 retained REA captures. Seven separate
report-corruption tests refuse altered native index data, padding masks/claims,
known backing bytes, sector count, optional CRC and target text. These are
verifier refusals, not firmware rejection tests.

## Preserved discovery boundaries

The initial attempts stop at unadmitted strlen/dbinfo/tokenizer/switch/sort
paths. Those failures and new REA captures remain in the output directory.
Prototype 7 reaches the reference harness's one-million-instruction limit
during checksum calculation; it is not a firmware rejection. Successful
registration needs 1,014,206 instructions for the original source case.

The longer run uses the existing interval-index adapter with source guards and
access observations restored around its memory operations. Its complete
recorded one-million-instruction source prefix matches the reference run:
history, calls, events, PCs, metadata snapshot and unknown ranges. The old
reference probe did not retain registers or its access digest, so that source
comparison makes no claim about them. Separate synthetic differential tests
compare complete registers and accesses.

Whole-file prototype 1 exposed a worker-copy interaction with the adapter's
temporary executable-range selection. The corrected worker receives the full
prepared declaration. Prototype 2 also records a `-21` metadata request using
an uninitialized direct-query reference; prototype 3 performs the original
query before the optional metadata call. Both early producers/results are
retained. No firmware result or instruction was replaced to fix either fixture.

## Next work and stopping rule

Reuse this completed source-directory/delivery profile instead of repeating it.
Next account for the exact edit's outer container/ISO/Joliet and manifest fields,
the ownership or necessary unchanged argument for the bytes consumed from old
padding, and remaining header/opaque dependencies. Then implement the restricted
writer and independent changed-image parsing/readback in both viewers, with
explicit refusal for unsupported edits. Hardware acceptance remains separate.

No container or ISO was emitted, the production reconstruction-only writer
guards remain in place, and none of the main new-road generation phases is
declared complete. The five older handoff documents remain frozen checkpoint
inputs; this document is the current handoff for this source-extent result.
