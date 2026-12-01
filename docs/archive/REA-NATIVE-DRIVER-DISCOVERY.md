# Native driver discovery and the remaining FLDB mount bridge

October 26, 2026. This is an intermediate investigation following [V51 queued reads](REA-QUEUED-READ.md). It is not a replacement for the completed V51 checkpoint or proof of changed-image acceptance.

Original code now constructs the native driver, parses a declared synthetic `CD001` volume, initializes a directory iterator, finds a file, and reads its physical sector. Seven controls in each firmware image completed: **14 original sequences**. The independent destination/status verifier checks both 4,096-byte destination buffers, returned metadata, physical-sector events and the required native call chain. A separate retained-code audit checks **3,043 executed PCs, 229 relative branches and 334 literals against 164 REA captures**.

The implementation is [rea_native_driver.py](../../work/rea_native_driver.py); the fixed controls are [declared here](../../outputs/rea-native-driver-2026-10-26/controls-declaration.json) and [recorded here](../../outputs/rea-native-driver-2026-10-26/controls-trial-1/report.json). These are discovery controls over synthetic media, not a canonical source-container or whole-file composition matrix.

## What original code establishes

The provider getter **2564236** obtains its lower driver through **2564112 → 3301714** and passes that pointer in R6 to both actual provider constructors at **2558816**. The native factory constructs the wrapper interface at runtime `BASE+6185404`; its byte-read method is **3300812**. It constructs an underlying platform interface with byte method **3773964** and sector transport **3539378**. The runtime base remains conditional `0x0c002000`.

The synthetic fixture provides only sectors 16, 24 and 32. Original code reads sector 16, checks `CD001`, obtains logical block size 2,048, and publishes root words `[207520188, 2, 0xffffffff, 24, 2048]`. Original iterator initializer **2918956**, reset **3300232**, generic search **3537176**, enumeration **3300316**, directory cache and name conversion find `MEMBER.BIN` from the directory record `MEMBER.BIN;1`. The produced file reference is `[207520188, 2, 68, 24, 2048]`; 68 is the directory-record byte position in this fixture, not a supplied file identity.

The admitted byte path is **2556506 → 3300812 → 2556506 → 3773964 → 3539378 → kernel1126348**. A 2,048-byte request at offset zero reads sector 32 and returns `abcdefghijkl` followed by its sector padding. The remaining 2,048 destination bytes retain the declared `A5` sentinel. No modeled catalog or byte-read result supplies this operation.

Original wrapper logic compares offset plus requested length against logical length plus 2,048. At or above that bound it substitutes the logical file length; this is not the previous modeled EOF clipping rule. The platform then checks alignment. For the 12-byte synthetic file, requested lengths 12 and 4,096, and offset 1 with length 2,048, return **−22** before kernel sector I/O. A stale generation and using the root as a regular file both return **−1** at the wrapper boundary.

## Retained failures and corrections

The first file-search prototype passed a reference where the API requires an initialized iterator. It returned −101 before directory I/O; the original iterator initializer corrects that ABI error. Subsequent prototypes exposed missing admitted helper code; those stops remain harness boundaries, with their original reports retained.

The initial controls declaration incorrectly expected missing-name status −154. Both executions returned **−102**. [The initial verifier failure](../../outputs/rea-native-driver-2026-10-26/controls-trial-1/verification-initial.txt), original declaration and original verifier remain unchanged. [Verifier v2](../../work/verify_native_driver_controls_v2.py) independently requires opcode `e09a` at **3300622**, checks that each missing-name trial executed that instruction, and derives signed immediate −102 from the raw bytes. It verifies the same recorded trials without rerunning or changing them.

The initial code audit lacked retained rows for some already executed native helpers. [Its failure](../../outputs/rea-native-driver-2026-10-26/controls-trial-1/code-audit-initial.json) remains preserved. [The supplemented audit](../../outputs/rea-native-driver-2026-10-26/controls-trial-1/code-audit-supplement-1.json) reuses earlier copy-worker evidence and adds explicit native helper captures. It checks the original recorded instruction set; it does not rerun execution.

## Actual registration lead and next implementation

Provider activation **2559116** enumerates registry interfaces rather than directly mounting the CDFS wrapper. Registry initialization **2548496** builds 50 nodes of 100 bytes using adapter constructor **2548348**. Each adapter stores its node pointer at +60 and underlying driver at +64. Its lower file reference occupies node+80. These interfaces must not be aliased to the native wrapper or to the earlier independent FLDB member object.

Registration entry **2549088** accepts an underlying file reference, obtains its name, and calls **3291778**. That parser explicitly checks `FLDB` at header+20, decodes directory offset/count/stride, and searches for `!dbinfo00`. On success, registration copies the actual underlying reference to the selected node+80. Registry byte method **2546768** obtains a member offset through **3288840**, adds the requested offset and forwards a generic byte read through that stored lower reference. This is a concrete static association for the missing container-to-native-reader bridge; its successful execution is still required.

Next, establish the parser's input-buffer ownership, device-configuration storage and `!dbinfo00` consumer, using declared synthetic controls and already retained source metadata where sufficient. Execute actual registration and provider activation before composing the V51 application/worker/core with these native interfaces. The earlier proposal to supply active device flags remains unused; it cannot replace the now identified registration producer. Preserve any missing retained extent as a fixture boundary.

## Explicit limits

Kernel locks, diagnostics, raw sector transport and medium-ready status remain services. The fixture supplies platform readiness fields and kernel event 3 (`ATAPI_MEDIUM_READY`); original code performs media parsing and reference construction. Physical readiness production, hardware scheduling and complete startup/lifecycle are not established.

The 14 controls do not verify complete wrapper/platform memory, every native method, allocation or integrity policy. Actual FLDB mount/registration and provider activation, source-container extents, whole-file composition with the native driver, and worker execution with the local DIV0S extension remain open. The shared instruction engine is unchanged. No source ISO, reserve, POI or new member body was read, and no changed member/container/image was exported. Production writer admission and all main phase exits remain unchanged.
