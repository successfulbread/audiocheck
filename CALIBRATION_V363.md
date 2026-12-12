# AudioCheQ v3.6.3 BETA - shifted FM pilot confidence

- Strong shifted pilot already qualified by separate agreeing hum or tape-compatible measurement can now support Likely FM with at least two strong excerpts (at least two-thirds of tested excerpts), >=24 dB prominence, relative level >=-85 dB, a 14.5-16 kHz repeated edge >=45 dB deep, at least 1.5 bandwidth points, no opposing FM deductions, and no adaptive codec or sample-rate ceiling. Codec-shaped or ambiguous edges require a qualified >=10 dB notch in at least two and two-thirds of excerpts. Likely also requires >=3 net points and two meaningful evidence families. These are conservative heuristic starting thresholds, not calibrated probabilities.
- Deep repeated qualified notch accompanying a qualified shifted pilot receives 1.00 instead of 0.35 points on the weak notch route. Filter-only and faint residual routes retain previous restrictions. No second pilot vote or separate flutter vote for FM; Clear still requires verified FM under existing rules.
- When the strong shifted FM gate and technical flutter both qualify, add a possible -1.50 direct digital-only contradiction under strongest-conflict-only policy. Musical production and subsequent digitization remain possible. No change to tape, disc, RPM, hum or playback speed algorithms.
- Website and both engine copies use 3.6.3 BETA. The earlier proposed additional vinyl/tape discriminators are not included in this targeted release.

## Actual Standard retests (charts disabled)
- Joe Jackson Steppin Out: Likely FM radio; Likely Cassette / Tape. FM 7.25 (shifted pilot 4.50, edge 1.75, notch 1.00), tape 3.28, vinyl 0.95, digital -1.00 (0.50 support and -1.50 contradiction), AM -6.00, TV 0. Pilot 18963.429 Hz, 28.3 dB prominence, three strong excerpts; notch 9983.33 Hz, strongest depth 17.64 dB, three excerpts; flutter 13.333 Hz. A nonfatal full-recording surface-scan decoding ValueError remains. No change to pilot verification or technical speed reference policy. Retest preceded final tightening for earlier_filter_band_match; this recording is codec_band_match and is unaffected by that tightening.
- Dedheart: Tentative FM 2.35, unchanged; no nonfatal issues.
- Remaining control batch timed out before Check It Out and BBC completed. Deep mode and live deployment not tested.

## Tests
37 passed, 1 failed in seven targeted modules, including five new passing tests. Existing test_v337_shifted_fm::test_nominal_pilot_unchanged expects 12 but actual is 14 on both unchanged v3.6.2 and v3.6.3; independently reproduced on baseline. Full legacy suite not run. Both engine copies byte-identical. No new dependencies or folders. Install all update files together.
