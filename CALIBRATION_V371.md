# AudioCheQ v3.7.1 BETA — complete saved results and UI refinements

## Changes
- Live and newly saved public results use the same rendering path, including digital file history, embedded readable tags, decoded RDS / RadioText, signal checks, file characteristics, analysis intervals, notch and stationary-noise screens, timing, graph warnings and optional-check diagnostics. The public consent explicitly covers embedded text tags and decoded station text. No uploaded audio or artwork is stored. The existing metadata parser's safety limits remain (90 fields, bounded field and value length), and prior saved snapshots cannot recover previously omitted information.
- Origins evidence plots are above the Why disclosure and are not duplicated inside it.
- Explicit contrasting text/background styles for form labels, expander headers, consent controls, publish buttons and link buttons, including visited links.
- The actual uploader displays a red, accessible error panel on invalid selection or failed read. Oversized selections show the measured size and limit; unsupported or empty files are identified. Server-side failures appear beside the upload controls with the specific failure message and guidance. Existing limits are unchanged (12 MB and five minutes on the website).
- The stored HTML allowlist adds only the harmless `small` element used in the metadata card. User-derived tag values remain escaped; scripts, external images and arbitrary styles remain disallowed. The existing temporary public-report storage limits are unchanged.
- No changes to analysis algorithms, scoring, adaptive coverage, RPM gauges or dependencies. Both identical engine files have only their version identifier updated.

## Validation
- 36 targeted report, startup, RPM gauge and adaptive tests passed. Two legacy cassette scoring tests fail on both the unmodified v3.7.0 baseline and the revised engine; they were excluded from the 36-pass run. The old test requiring omission of private metadata was updated for the newly consented full-report policy. Another 12 upload-validation tests passed.
- Actual chart-enabled analysis of Homme Tout Petit saved and reloaded through the bounded local report store. All 13 extracted text fields were retained (including artist, album, comment, encoder, transfer details). Eleven report sections; 1,040,638-byte serialized snapshot. Origins figure appears before Why. Actual audio was not stored.
- Chromium exercised the actual uploader HTML at 390 px: 13 MB file was blocked, invalid extension was blocked, and valid file selection cleared the error and enabled upload. Save/share styles were checked on representative Streamlit markup, not a running Streamlit application. Live deployment and full historical regression remain untested.
