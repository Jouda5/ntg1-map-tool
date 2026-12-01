# Browser address lookup

November 1, 2026. The browser viewer now locates supported numbered addresses
and no-number street points through the verified
[address-position reader](ADDRESS-POSITION-API.md). It displays a yellow point
and selects the returned road in the existing map. The integration reads the
opened ISO's own runtime-vector table; users do not supply or guess its base.

Start the additive viewer from the repository:

```sh
python3 webapp/address_app.py
```

Open [the viewer](http://127.0.0.1:5059/), open a verified image, select a detailed
`_1.xac` member, and use its Map tab. Enter a **Street name ID**, optionally a
**House number**, then choose **Locate address**. A blank number selects a street
point. **Clear address** removes the result and its road selection. The original
viewer entry point and its frozen assets remain byte-unchanged; this launcher
adds one endpoint, a small script and stylesheet to the same application.

For the retained Monaco member, street 256 is an alias of 255. Number 5 selects
road `0x9E0925BE`, native point `(534345, 4859672)`. A blank number selects road
`0x9E09259C`, point `(534349, 4859661)`. Number 4 returns a miss and removes the
previous marker. These are the original caller's endpoint midpoints, not
interpolated building positions or validated route destinations.

## Source and lifetime handling

[`DiscAddressReader`](../../webapp/ntg/address_service.py) requires full ISO integrity
admission, a complete detailed version-9 XAC member and an intact
`XAC-STRUKTUR L1` table from the same `ED722.xah`. It obtains the section ID at
member +76, reads the table's original count/base pair at
`24 + 44 * section + 16`, checks the count against actual vector frames and
passes that base into the bounded reader. The returned runtime road reference
is translated to a member-relative forward-descriptor offset for the renderer.
Native coordinate bit patterns are converted to signed values for its existing
projection. Provenance includes the actual ISO location of the table pair.

The HTTP endpoint accepts ordered logical IDs and a signed 32-bit number. It
returns 422 for unsupported/malformed data, 400 for invalid request shape, 404
for an absent member and 409 during image opening or if the opened image changes.
A single cached reader is tied to the actual Disc object and member ID, so
reopening the same path cannot reuse the previous reader. Work completes against
one captured Disc object and its result is checked again before publication.

The browser also checks the selected member, image generation and query serial.
Changing inputs, clearing the query, changing members or opening another image
invalidates pending replies and removes the old marker. Clearing a query removes
only a road selection owned by that query; a later manual road selection is
preserved. The extension uses the existing viewport and redraw path for marker
placement, including zoom and fit.

## Checks and evidence

- **11 service tests** cover original table/base/descriptor mapping, misses,
  request types and bounds, integrity/profile refusals, missing tables/count/base
  errors, same-path Disc replacement and late completion after image replacement.
- **10 browser logic tests** execute the actual extension with controlled HTTP
  replies. They cover sent queries, marker coordinates, exact road selection,
  fallback, misses, manual selection, member/image/query races, errors and input
  validation. These tests are separate from actual browser observations.
- **44 live HTTP comparisons** cover every paired source case from the numeric
  and fallback firmware checkpoints. The verifier authenticates the retained
  evidence, compares complete point bytes/status/reference, reads actual opened
  ISO ranges and confirms unchanged vector/HNR bytes and exact table pairs. The
  derived Vatican name text differs as expected; its address inputs still agree.
- Actual browser checks show the numbered/fallback difference, alias/canonical
  agreement, a cleared miss and member-change invalidation. The opened image
  reports nine verified vendor MD5 files and 5,955 internal members. DOM records
  and screenshots are retained under
  [`outputs/address-viewer-2026-11-01`](../../outputs/address-viewer-2026-11-01).

The first JavaScript error test simulated a failure inside JSON parsing instead
of the server's JSON error response; its failed log is retained. The corrected
test uses the actual error shape. An explicit invalid-response guard was also
added. The first live verifier attempt was denied localhost access by the
sandbox; the same read-only check passed with reviewed localhost permission.
The final presentation adds a matching dark input style and an accessible name
for the shared street-ID field.

A final UI selection attempt overlapped the filename filter's refresh and left
the previous default member selected. The observed heading/result were retained,
then the settled Vatican row was selected and its heading checked before the
successful lookup. That intermediate observation is not address acceptance.
Final Vatican and Monaco screenshots include the themed input, yellow marker
and expected result. The viewport reset was confirmed after the resize settled.

Reproduce, with the declared derived image already opened in the local server:

```sh
python3 -m unittest discover -s work -p test_address_service.py -v
node --test work/test_address_query.mjs
python3 work/verify_address_viewer_http.py http://127.0.0.1:5059
```

The default embedded browser width is too narrow for this desktop viewer's map.
Visual checks use a temporary 1440×1100 viewport; the override is restored after
testing. Mobile layout acceptance is not claimed.

## Remaining work

Native Swift address-reader parity and actual native-viewer integration are
next. This browser result does not establish those checks. No new member or ISO
is written, no firmware is rerun and no new geographic holdout is used. Existing
POI rendering is unchanged; POI generation remains parked.

The full Phases 1–6 objective remains active. Address count/sides,
locality/postcode and search generation, association relocation, forward quantity
and legal-travel generation, hierarchy, general writer and provider conversion
still require their stated evidence. Hardware acceptance remains deferred.
