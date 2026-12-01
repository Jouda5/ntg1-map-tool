# Restricted rename: actual viewer acceptance and browser cache repair

October 27, 2026. After the user unlocked the Mac, the experimental
[Vatican rename image](REA-RESTRICTED-RENAME-IMAGE.md) was opened in the actual
native and browser viewers. Both show `CENTRO DEL BOSCO, VIALE EXTENSION`, valid
integrity, nine vendor MD5 checks, 5,955 internal files and the unchanged Vatican
163-node / 178-link graph. Highlight, zoom and fit controls work. The restricted
rename's pending software viewer checks are now complete. Device acceptance and
the general new-map goal remain incomplete.

## Native viewer

The existing built `outputs/NTG1 Explorer.app` first displayed the original ISO.
Filtering for `VA01_1` and selecting `ED722_VA01_1.xac` showed 48 declared names
and the original name 1, `CENTRO DEL BOSCO, VIALE`. The actual Open ISO dialog
then loaded the derived image. The same member's Names view displays the exact
extended name; the selected-road tooltip also shows it.

The Map view shows all 178 declared links matched, 143 name/link associations,
three decoded blocks and no omitted blocks/nodes. Highlighting street ID 1
colors its road chain. The zoom control changes the visible scale to 1.5× and
Fit returns it to 1.0×. Screenshots and complete accessible states are retained.
Native accessibility text retains an old combined header in some snapshots;
the rendered screenshot and selected member/name rows show the actual Vatican
member. The acceptance does not rely on that stale combined header string.

![Native edited names](../../outputs/rea-viewer-ui-2026-10-27/native-edited-names.jpg)

## Browser discovery and fix

Actual browser testing at `http://127.0.0.1:5058` revealed a real UI defect when
switching original and edited images with the same member IDs: Names fetched
the new text, while Map kept the previous image's geometry and old road name.
The [retained failure](../../outputs/rea-viewer-ui-2026-10-27/cache-failure.json)
links the original source snapshot, DOM and screenshot.

The browser's `mapCache` was keyed only by member ID and survived a successful
Open ISO. The previous selected-item metadata also survived. The repair in
[app.js](../../webapp/static/app.js) clears image-specific geometry, neighbors,
selection and POI state on successful open, then selects from the new item list.
A generation token prevents late old-image geometry, neighbor, POI, item metadata
and Names responses from repainting the new image. Reopening the same path also
invalidates these values. Image-open errors preserve the last valid data and
restore the Open control/spinner; the earlier error path could leave the button
disabled after a failed verification.

[Eight regression tests](../../work/test_web_disc_cache.mjs) execute the actual
application functions with controlled HTTP replies and delayed responses.
The unmodified source reproduces the cache bug as `original → original` instead
of `original → edited`. The repaired source passes all eight cases. The first
repair's failed-open test exposed the error-handling defect; that intermediate
seven-pass/one-failure log is retained. The accepted final log is
`cache-regression-tests-final.log`.

After reloading the script, the actual browser repeated the original-to-edited
switch without a page reload between those two opens. The selected member
metadata refreshes from 11.5 KB to 12.1 KB, Names shows the extension, and the map's
road hover information now shows the extension too. Selected-road state is not
used as browser acceptance evidence; the verified map road-information result
is the hover label. Highlight, zoom to 1.5× and Fit to 1.0× pass while the graph
and address display retain 178 links and one address entry on two links.

The initial 455-pixel embedded browser viewport squeezed the desktop viewer's
map to an unusable width. A temporary 1440×1000 desktop viewport was required to
exercise the map; it was restored to the original 455×983 afterward. Desktop
viewer acceptance is established here, not mobile layout acceptance. The browser
tab remains open as a deliverable, with the edited image selected.

![Browser edited names](../../outputs/rea-viewer-ui-2026-10-27/browser-fixed-edited-names.jpg)

## Evidence and scope

The [UI evidence check](../../outputs/rea-viewer-ui-2026-10-27/ui-evidence-verification.json)
corroborates ten retained text observations, 18 complete JPEG screenshots, the
original cache-test failure, eight final passing tests and restored viewport.
The visual review was performed on actual computer-control screenshots; the
checker validates identities/text/JPEG structure, not image recognition.
Earlier screenshots and unsuccessful coordinate-selection attempts remain
retained and are not promoted into stronger acceptance claims.

All 2,517 previous normal checkpoint bindings remain unchanged. The browser
application script was not a bound historical input. Exact before/after script
snapshots are retained, while the live source remains editable for future work.
The original and derived ISO files, native binary and library readers are
unchanged. Their completed byte comparison, nine payload hashes, reader parity
and original firmware over actual ISO sectors are reused from the rename
checkpoint. No additional 4.7 GB artifact hash was required for this UI repair.

This completes the restricted rename's planned software-viewer acceptance. It
does not establish head-unit boot, hardware acceptance, generated new roads,
route permissions or general address/image export.

The interrupted C2 investigation has [retained static findings](../../outputs/rea-house-reference-2026-10-27/static-findings.json):
the first-reference wrapper/decoder at 3327658/3326754 needs the actual per-section
runtime vector base at context +28; the subsequent 2166072 wrapper reaches the
already established vector reader 2165822. Next validate reference production
and its vector-reader composition with explicit runtime-base provenance.
