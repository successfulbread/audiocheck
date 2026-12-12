# AudioCheQ v3.5.4 BETA — origin eligibility and tape dropout specificity

## Changes
- Confirmed disc crackle can qualify for a Tentative Vinyl / Record headline without validated rotation or resonance if at least two excerpts have irregular clicks, at least two quiet frames and two quiet clicks each, at least five total quiet frames and 14 crackly frames, and no music-dominated click flag. This is a presentation gate, not new RPM evidence or added crackle points.
- Without separate transport corroboration (alignment, technical wow, pitch match, drift, periodic treble loss or repeated treble-only loss), generic multi-dropout evidence is capped at 0.6 raw points (0.42 after scaling). Generic dropouts alone cannot amplify hiss weighting. Existing confirmed transport evidence retains its weighting.
- Close unselected positive candidates within 0.75 points (minimum 0.5) in the same category are shown as competing possibilities, not independent combined stages. Higher-scoring excluded candidates are explicitly explained. Uncertain close medium comparisons without corroborating motion/transport are kept tentative. Independent broadcast and carrier findings can still coexist.
- Website and both engine files identify v3.5.4 BETA. The required engine version follows APP_VERSION. Existing upload-only interface, hum detection and other detectors retained.

## Standard-mode calibration (actual audio)
| Recording | v3.5.3 | v3.5.4 |
|---|---|---|
| 1949 Philco 33 Demonstration Album side 1 | Tentative Cassette / Tape; vinyl 1.80, tape 1.79 | Tentative Vinyl / Record; vinyl 1.80, tape 0.72; no reliable RPM clue |
| Rock On (7-inch 45 RPM) | Likely Vinyl / Record, 4.00 | unchanged, no reliable RPM clue |
| Blue Skies (FM-to-cassette) | Tentative Cassette / Tape + FM radio, 2.08 / 4.50 | unchanged |
| Tivoli Model 1 direct FM | Clear FM, 10.50 | unchanged |
| Old Memories digital control | Tentative Digital source, 0.65 | unchanged |

The Philco baseline is from the prior local analysis of the exact uploaded file. The remaining four controls were run on both versions and all origin scores were identical. This is a small reference set, not a measured population accuracy rate.

## Automated testing
66 targeted tests: 58 passed, 8 failed. All eight failing test IDs also failed on the unchanged corrected v3.5.3 baseline (52 passed, 8 failed on the 60 existing tests). Six newly added tests passed, including mono disc qualification, music-dominated rejection, missing measurements, dropout weighting with and without transport support, preservation of FM/disc signatures, and explanation of higher unselected scores. Startup tests passed. Python compilation passed.

Known failing tests: test_v333_tape (shared hiss budget; stable lines), test_v325_tentative_leads (weak leads), test_v315_fair_weighting (competing example and two clean tape weighting variants), test_v316_buckets (fixed budgets), test_v340_tentative (obsolete light theme).

Remaining limitations: generic signal interruptions may still receive small tape points; strong quiet crackle is not unique to vinyl, so the new standalone lead stays tentative. Actual RPM recognition has not been improved. Deep-mode audio and live Streamlit rendering/deployment were not tested. No new dependencies or folders.
