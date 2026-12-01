# Original native mount, queued read and saved-member loading

October 26, 2026. The declared initialized-runtime read operation now runs through original native CDFS parsing, FLDB registration, provider activation/stat, application request, worker, extent translation, physical-sector transport, completion, whole-file core and cleanup. **All eight paired controls and six saved-member cases pass independent checks.** This advances [D1a's read-contract milestone](REA-ACTION-PLAN.md); source-container allocation/integrity and changed-image admission remain separate requirements.

The [direct native driver investigation](REA-NATIVE-DRIVER-DISCOVERY.md) remains frozen. This study extends it in [rea_native_mount.py](../../work/rea_native_mount.py) and [rea_native_mount_composition.py](../../work/rea_native_mount_composition.py). [The source execution contract](../../outputs/rea-native-mount-2026-10-26/source-execution-contract.json) froze **1,824 inputs before scoring**; original execution was not changed or replayed afterward.

## Actual interface connection

Registry setup **2548496**, paused at **2548580** before separate kernel configuration acquisition, constructs all 50 nodes and their adapter interfaces using **2548348**. An initially empty device table and 128 KiB arena are explicit runtime inputs. Original registration, rather than supplied mount flags, produces their contents.

Registration **2549088** takes the native CDFS-produced file reference and invokes parser **3291778**. The parser checks `FLDB`, obtains directory offset/count/stride, handles its optional `!dbinfo00` path, converts the declared member table to a name/index representation and publishes device fields, generation, checksums and active flags. Registration stores the underlying native file reference at node+80. Provider activation **2559116** enumerates these adapters, obtains their root references and publishes the provider's active state.

The resulting path is:

```text
original whole-file core / application2413876
  → request2934520 → original worker/job
  → provider2558592 / translation2556844
  → registry adapter2546768 → member extent3288840
  → stored native container reference at node+80
  → native byte3300812 → platform3773964
  → sector transport3539378 → kernel1126348
  → original callback/count decrement/poll → core/cleanup
```

This does not fabricate a conversion to the earlier library FLDB member object at offsets125xxxx. That separate interface's 836-byte copy boundary is not executed by this declared native route; it remains a separate dependency if a later required operation uses it.

## Inputs, controls and results

The carrier exists only in RAM: a synthetic `CD001` volume contains one synthetic FLDB file, with its one member at container offset2,048. It uses no `!dbinfo00` text and an empty header label. The native parser's fallback accepts this declared input. This is not a test of the original disc's complete mount layout or optional metadata.

The four controls run in both firmware images: ordinary read, directory word+32 changed to `0x01020304`, wrong `FLDB` magic, and missing member name. Wrong magic returns **−109** before registration; missing name returns **−102** and supplies no application read. Both accepted variants read physical sector33 through the actual worker and return the complete declared sector, including padding.

The frozen source matrix reuses the three already saved Vatican members:

| Layout | Member bytes | Paired result after native load and cleanup |
|---|---:|---|
| Original | 11,540 | `CENTRO DEL BOSCO, VIALE` |
| Baseline re-encoding | 12,124 | `CENTRO DEL BOSCO, VIALE` |
| Edited | 12,136 | `CENTRO DEL BOSCO, VIALE EXTENSION` |

Each source case reads six sectors from physical sector33 into the original pool allocation. The core receives the whole member through actual stat/read interfaces; no ZE/MMI selection window, catalog result, metadata result or byte-read result supplies it. Original getters and text reading still work after cleanup.

The [control verifier](../../work/verify_native_mount_controls.py) and [source verifier](../../work/verify_native_mount_source.py) import independent byte specifications, not the execution producer or instruction engine. They check the complete **135,168-byte device arena, 5,000-byte registry, 76-byte provider, 316-byte configuration, 628-byte queue**, complete destinations, whole backing/collection states and raw target text. The [context supplement](../../work/verify_native_mount_context.py) checks the complete300-byte application context and4-byte semaphore across all136 recorded caller entries, including ten application/core completions. Eight corruption tests reject altered unused arena bytes, lower references, sector padding, a missing native call, pool tail bytes, target text, physical extents and application-context bytes.

[The combined code audit](../../outputs/rea-native-mount-2026-10-26/combined-code-audit-initial.json) passes on its first attempt: **8,696 executed PCs /792 relative branches /873 literals across177 retained REA captures**. The records contain166 entries/prefixes/readback witnesses and721,282 instructions; that instruction count excludes the reused fixture bootstrap entries not included in those records. Raw opcode-derived branch destinations, rather than Rizin's occasionally inconsistent textual labels, are authoritative.

## New word+32 and checksum distinction

Native table converter **3290418** reads serialized directory word+32 as little-endian and stores it at runtime index-entry+8. This is a concrete additional consumer beyond the earlier library loader/control studies. Both declared word values survive complete independent device/index checks and permit the current stat/read operation.

Helper **51552** computes a rolling checksum over big-endian runtime words. The parser uses it for the retained native metadata buffer, and **2265536** uses it for the2,224-byte device table. These are observed runtime consistency checks. They do not identify the serialized directory word+32, validate member bodies, establish a standard CRC, or authorize retaining that word across arbitrary edits.

## Preserved discovery failures and runtime boundaries

All mount and activation prototypes remain retained. Their undeclared helper stops were harness boundaries. The diagnostic formatting stop at **2000052** was a `snprintf`-style call, not a wait or firmware rejection. A restricted diagnostic formatter at the exact original callsite and declared diagnostic printing/hexdump services remain explicit.

The first worker trial used the earlier fixture's destination+8 and reached the native **−22** alignment refusal. The native descriptor requires destination alignment16 and offset/count alignment2,048. The new composition passes destination+16 as an external caller input; it preserves the rejected trial. Each copied worker installs the existing local DIV0S instruction extension separately. The shared instruction engine is unchanged.

Kernel locks, diagnostics, raw-sector bytes, medium-ready event3 and the supplied platform readiness snapshot remain services. The worker pauses at2554988 after its original job/callback/count decrement; this is scheduling, not worker termination or a hardware scheduler. Complete startup, media discovery/removal and other consumers of optional metadata are not established.

## Next implementation

Reuse this read path. The next delivery dependency is [D1b allocation and integrity](REA-ACTION-PLAN.md): associate any required later use of native index-entry+8, establish the exact rename's remaining affected container/allocation/integrity fields, and support relocation by more than numerical slack. Use existing retained source header/directory metadata where sufficient; preserve any missing source extent as a fixture boundary. Do not start another checksum-fitting family or repeat completed one-member read matrices without a new input or failure.

Then ordinary writer code can emit a separate member/container/image only after its required admission rules pass, followed by unchanged-span comparison, stale-offset/corrupted-length refusal and both-viewer readback. No source ISO, reserve, POI or new member body was accessed here. No changed container/image was emitted; production writer guards, hardware deferral and all main new-road generation phase exits remain unchanged.

The five current handoff documents and the October26 integration index remain unchanged in this checkpoint because the source contract binds their existing contents. This dedicated report and its local manifest provide the new handoff without invalidating those frozen inputs.
