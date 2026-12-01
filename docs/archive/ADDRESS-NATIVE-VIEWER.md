# Native viewer address integration

November 2, 2026: the separate **NTG1 Address Explorer** build integrates the
[verified Swift address reader](ADDRESS-SWIFT-READER.md). Open a verified ISO,
select a detailed `_1.xac` member, enter its logical street ID and optional house
number, then choose **Locate address**. Blank/nonpositive numbers select the
street fallback. The viewer shows the native point, highlights its road and
selects that road for inspection. **Clear address** removes the address
result. Input edits, misses and context replacement also clear it.

This is supported address reading and desktop software validation. It does not
generate addresses, move their associations, create a new map or establish
device routing. Phase 1/2 quantity and travel generation remain the critical
path. Address counts/sides/locality/postcode and semantic search generation,
hierarchy, general writer and provider conversion still require completion.

## Implementation

The additive `explorer/AddressViewer` sources preserve the original frozen app
and map sources. `AddressService.swift` requires a fully verified `Disc`, an
intact detailed member and one intact global `XAC-STRUKTUR L1` table. It reads the
member's section, then the actual table count/base pair at `24 + 44*section + 16`.
Vector count and all vector identities are checked by the service/reader.
Returned provenance includes the actual ISO table-pair offset.

`AddressQueryModel.swift` caches only within a configured context. A new context
discards the cache. Every clear, input edit or new query advances a revision;
late results/errors publish only if that revision still matches. Reader creation
and lookup run off the main actor. The app clears the context when an ISO load
starts, and reconfigures it when selection refreshes. Failed image loading can
restore the existing verified context.

The map draws the native point with its existing coordinate transform. Road
inspection is derived directly from the result's physical record offset and
query revision. A later manual selection can supersede that road; clearing the
address preserves the manual selection. The scrollable map pane and minimum
canvas height prevent controls from consuming all available map height.

## Verification and limits

- **44 actual-ISO comparisons pass** against authenticated original firmware
  source cases: all 24 numeric and 20 fallback paired-image cases. The native
  audit opens the real retained rename image, checks all nine vendor MD5s, and
  uses the same service as the UI. An independent checker compares complete
  point bytes, status, reference and actual descriptor offsets; bounded reads
  verify unchanged vector/HNR bytes and actual table-pair provenance. The
  Vatican name text differs in the previously accepted rename, so these are
  reused source cases, not new-address or new-geography validation.
- **14 service/model check groups pass**, including corrupt/missing/duplicate
  tables, base/count/section mismatches, unverified/damaged sources, unsupported
  members, input validation, cache reuse, misses, clear/input/context changes,
  same-context overlapping queries and stale successes/errors.
- Actual UI observations cover Monaco 256/5 (`9E0925BE`, point
  `(534345, 4859672)`), its blank-number fallback (`9E09259C`,
  `(534349, 4859661)`), canonical 255 agreement, number-4 miss, switching to
  Vatican, Vatican 18/1 (`FCD503F0`, `(896904, 4656054)`) and explicit clear.
  The expanded Monaco road inspection shows physical offset `0x2886`.
  Five AX assertions and five visually inspected screenshots are retained.
- Some macOS accessibility snapshots omitted labels or retained old aggregate
  text even when screenshots showed the current result. The checker distinguishes
  exact AX assertions from hash-bound human visual observations; it does not
  claim automated screenshot text/marker recognition. One observation timed out
  and reset the control session; the existing running app was reconnected.
- The initial small-window canvas collapsed, and the first address point did
  not update road inspection. The fixes add a scrollable pane/minimum canvas
  and derive road selection directly from the result. Actual scrolling and
  corrected road inspection were observed. Later zoom attempts did not establish
  a smaller window, so **compact-window acceptance is not claimed**. The files
  `resize-attempt-unchanged.*` retain that limitation.
- Image replacement and delayed-query completion are model regression checks;
  actual UI switching in this checkpoint is between members. Full boot,
  hardware acceptance, complete address profiles and generated map acceptance
  remain outside this result.

The initial compiler failures are retained: a relative/absolute module-cache
alias caused a compiler crash; the restricted compiler helper then prevented
SwiftUI macro expansion. Using a canonical cache path and an authorized local
build resolved them. One test helper needed private visibility before its test
binary compiled. No source ISO or original frozen app was changed.
The initial UI-file verifier assumed PNG captures; native captures were JPEG.
That failed check is retained. Capture bytes stay unchanged, file extensions
now match their actual format, and the corrected checker verifies both formats.

## Build and run

```sh
sh explorer/build-address-viewer.sh
sh explorer/build-address-checks.sh outputs/address-native-viewer-2026-11-02
outputs/address-native-viewer-2026-11-02/service-tests
python3 work/verify_address_native_disc.py
python3 work/verify_address_native_ui.py
```

The app bundle is `outputs/NTG1 Address Explorer.app`, with bundle identifier
`local.ntg1.address-explorer`. It has separate saved preferences and uses the
original app's icon. This build was tested on the current Mac; other macOS/CPU
targets were not validated. After this checkpoint is frozen, use a new output
directory/versioned build when changing sources or regenerating reports, to
preserve retained identities.

The next implementation work returns to discriminating inputs for the open
quantity/travel and address/search generation rules. Completed reader/UI
matrices should be reused; they do not justify reopening stopped generation
hypotheses without new evidence. The full Phases 1–6 goal remains active; POIs
and hardware remain deferred as previously scoped.
