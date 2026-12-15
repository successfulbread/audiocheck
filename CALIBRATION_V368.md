# AudioCheQ v3.6.8 BETA — calibration and validation

## Scope

This release implements the specificity, tape evidence, RPM interpretation and efficiency priorities of the v3.6.7 audit. It is a development calibration, not independent forensic validation. The reference labels are based on the supplied library and archive provenance, not independently authenticated. No audio files are included in the application ZIPs.

## Additional vinyl references (unmodified v3.6.7)

Eight more disc transfers led with vinyl: Led Zeppelin D'yer Maker and The Crunge; Deep Purple Smoke on the Water (studio/live); New Order Blue Monday and Movement; The Stranglers The Raven; Ninon Vallin Batti, batti (1928 historical disc). Longer sources were stream-copy trimmed to 240 seconds. This brings baseline reference vinyl leading results to 24/26. Most do not establish a physical RPM.

## Implemented scoring changes

- Shared hiss without physical corroboration receives no vinyl/tape points; where corroborated, its raw weights are capped (vinyl 0.65, tape 1.5). Diagnostic measurements remain available.
- Weak crackle/rumble and rotation-like signals are discounted unless backed by physical disc evidence. Distributed quiet-passage crackle and established scanned-disc grades are preserved. Avoid deductions against digital from unsupported crackle alone.
- FM filter points without independent support normally capped at 0.25 for codec-shaped and 0.50 for other ambiguous filtering; shallow notch credit capped at 0.25 and related weak FM filtering/noise support bounded. Independent pilot evidence and guarded dual-medium corroboration retained. Highest positive score still determines the leading result.
- At least two temporally separated high-band loss events (>=9 dB, separated by >=1 s, without stronger duplicate evidence or strong disc conflict) can contribute a capped weak tape clue. Reuse existing programme noise modulation measurements as diagnostic context; no unvalidated saturation classifier.
- Persistent 10 kHz depression is described as NDR-compatible, not as proof of station identity. Existing report key retained for compatibility.

## RPM screening

- Search-adjusted chance screen permits local contiguous coverage windows, charging the full interval-choice multiplicity as well as global/local selection. Candidate limit raised to 20,000 using bounded dynamic programming. The random-position model assumes independent uniform click positions conditional on counts in measured approximately five-second strata; not a probability of physical rotation.
- Exploratory later-click prediction fits early matched clicks and measures later matches, residuals and predicted turns outside the selected train in measured coverage. This is not independent out-of-sample validation because the initial fit was selected from the recording. Compare against measured musical onsets and related tempo where available.
- Strong disc control Today: 33.347 RPM; random-match bound 0.574%; 3/3 later matched clicks predicted. Original STQWCOW: 76.280 RPM, 6.165% bound, 4/6 later matched clicks predicted, 0/18 predicted turns outside the selected train, 64.7% of measured events near musical onsets. The re-encoded snippet returns a 75.929 RPM fit and inconclusive 100% upper bound. Both remain tentative timing candidates for nominal 78 RPM. Timing significance is not a posterior probability of record origin. Philco: clear 33 1/3 RPM from independent physical click/surface clues; chance screen remains inconclusive (2,047 candidates).

## Exact efficiency checks

| Reference | Previous localized search (s) | Revised (s) | Identical click and crackle outputs |
|---|---:|---:|---|
| 1949 Philco 33 Demonstration Album - side 1 - dc15 mono eq20Hz.5Q-6dB & 700Hz1q2dB & 1.5KHz1Q-2dB V+5dB(1).mp3 | 1.8818 | 1.1975 | Yes |
| VF Records [V45 F201A] [Side 1] Jack and The Bean Stalk.mp3 | 0.7432 | 0.4594 | Yes |
| Superstudio - Calibro 35 Cassette Tape.mp3 | 0.0005 | 0.0002 | Yes |
| 02.04. Today.mp3 | 1.1997 | 0.5911 | Yes |

Reuse seed search bounds, fits and waveform correlations; skip unused crackle autocorrelation in the full-recording surface scan. No audio coverage removed. Local calculation microbenchmarks only; no claim of equivalent end-to-end speed gain.

## Validation

100 automated tests passed (97 targeted current and regression cases + three startup tests). Three previous tests were revised for intentionally changed unsupported noise/crackle policy, and version-specific tests were updated. Engine copies are byte-identical. 36 completed Standard-mode audio retests, including 8 new 90-second stream-copy excerpts (7/8 correct leading vinyl). No completed audio analysis reported a nonfatal analysis issue.

Short excerpts are not paired identical-input regressions against longer baseline files. D'yer Maker (90 seconds) is a tape false positive: do not count it as correct. The full-length paired retest correctly leads with vinyl. Both controlled TimDolbear tape examples still lead with tentative digital, and the teamusic digital-production sample still leads with tentative FM. Clean professional tape versus digital and ambiguous digital-production filtering remain unresolved. No independent holdout benchmark, complete historical suite or live Streamlit/browser validation. The full-library v3.6.7 success percentage must not be attributed to this release. Pending files are not counted as tested.

| Revised input | Duration (s) | Result | Exact-input v3.6.7 result, if available |
|---|---:|---|---|
| 'Superstudio - Calibro 35 CD.mp3 | 289.1 | Tentative Digital source | Tentative FM radio; Tentative Digital source |
| 02.04. Today.mp3 | 153.6 | Clear finding: Vinyl / Record | Clear finding: Vinyl / Record |
| 1949 Philco 33 Demonstration Album - side 1 - dc15 mono eq20Hz.5Q-6dB & 700Hz1q2dB & 1.5KHz1Q-2dB V+5dB(1).mp3 | 253.7 | Clear finding: Vinyl / Record | Clear finding: Vinyl / Record |
| 2007 _TMS_Check_It_Out(3).mp3 | 176.3 | Likely Cassette / Tape; Tentative FM radio | Tentative FM radio; Likely Cassette / Tape |
| 78-raw.mp3 | 48.0 | Likely Vinyl / Record | Likely Vinyl / Record |
| 90s stream-copy - 58 - Ninon Vallin - Batti, batti (Don Giovanni) Pathe 1928(1).mp3 | 90.0 | Likely Vinyl / Record | Not paired |
| 90s stream-copy - DeepPurple-SmokeOnTheWater7inSingle - 01-Smoke On The Water.mp3 | 90.0 | Likely Vinyl / Record | Not paired |
| 90s stream-copy - DeepPurple-SmokeOnTheWater7inSingle - 02-Smoke On The Water (live version).mp3 | 90.0 | Likely Vinyl / Record | Not paired |
| 90s stream-copy - LedZeppelin-DyerMaker7inSingle - 01-D'yer Maker.mp3 | 90.0 | Tentative Cassette / Tape | Not paired |
| 90s stream-copy - LedZeppelin-DyerMaker7inSingle - 02-The Crunge.mp3 | 90.0 | Likely Vinyl / Record | Not paired |
| 90s stream-copy - NewOrder-BlueMonday12inSingle(1) - 01-Blue Monday.mp3 | 90.0 | Likely Vinyl / Record | Not paired |
| 90s stream-copy - NewOrder-Movement - 01-Side A.mp3 | 90.0 | Likely Vinyl / Record | Not paired |
| 90s stream-copy - Stranglers-TheRaven - 01-Side A.mp3 | 90.0 | Tentative Vinyl / Record | Not paired |
| ckfh-cowan-aug79.mp3 | 187.3 | Tentative AM radio | Tentative AM radio |
| KFDI-1974(1).mp3 | 14.2 | Tentative AM radio | Tentative AM radio |
| LedZeppelin-DyerMaker7inSingle - 01-D'yer Maker.mp3 | 266.2 | Likely Vinyl / Record | Likely Vinyl / Record |
| MapOfTheWorld-DemoTape - 02-Disconnection.mp3 | 218.7 | Likely Cassette / Tape | Likely Cassette / Tape |
| MapOfTheWorld-DemoTape - 08-Monkey Paw.mp3 | 205.7 | Likely Cassette / Tape | Likely Cassette / Tape |
| MapOfTheWorld-MonkeyPaw7inSingle(1) - 01-Monkey Paw.mp3 | 200.4 | Likely Vinyl / Record | Likely Vinyl / Record |
| MapOfTheWorld-MonkeyPaw7inSingle(1) - 02-Disconnection.mp3 | 203.7 | Likely Vinyl / Record | Likely Vinyl / Record |
| Model1-capture-4SC(1).mp3 | 108.5 | Clear finding: FM radio | Clear finding: FM radio |
| N01-21-11-01_tape-2_TMS(1).mp3 | 201.9 | Likely Cassette / Tape; Tentative FM radio | Tentative FM radio; Likely Cassette / Tape |
| Old Memories.wav | 16.0 | Tentative Digital source | Tentative Digital source |
| STQWCOWSnippet.mp3.mp3 | 49.5 | Tentative Vinyl / Record | Tentative Vinyl / Record |
| STQWCOWSnippet.mp3.mpeg | 49.5 | Likely Vinyl / Record | Likely Vinyl / Record |
| Superstudio - Calibro 35 Cassette Tape.mp3 | 288.7 | Tentative Cassette / Tape | Tentative FM radio; Tentative Cassette / Tape |
| Superstudio - Calibro 35 Vinyl 33rpm.mp3 | 287.7 | Likely Vinyl / Record | Likely Vinyl / Record |
| Superstudio - Calibro 35 Vinyl 45rpm.mp3 | 211.3 | Likely Vinyl / Record | Likely Vinyl / Record |
| teamusic - The Experimental Assassin - You've Got The Music (First Mix).mp3 | 197.1 | Tentative FM radio | Tentative FM radio |
| test-audio-flac-16bit-44khz(1).flac | 30.0 | Tentative Digital source | Tentative Digital source |
| The_Love_Of_Life.mp3.mpeg | 147.5 | Tentative FM radio | Tentative Vinyl / Record; Tentative FM radio |
| TimDolbear - NoTape-4424.wav | 91.0 | Tentative Digital source | Tentative Digital source |
| TimDolbear - Tape-Clean-4424.wav | 90.9 | Tentative Digital source | Tentative Digital source |
| TimDolbear - Tape-Pushed-4424.wav | 93.7 | Tentative Digital source | Tentative Digital source |
| TMS from Compilation A(2).mp3 | 174.2 | Tentative FM radio; Tentative Cassette / Tape | Tentative FM radio; Tentative Cassette / Tape |
| VF Records [V45 F201A] [Side 1] Jack and The Bean Stalk.mp3 | 108.4 | Clear finding: Vinyl / Record | Clear finding: Vinyl / Record |

## Installation

Replace all matching files from the update ZIP together (not just analyzer.py). Or use the full ZIP. Deploy separately; no live deployment was performed. Keep BETA designation. Detailed score/RPM validation JSON is available separately.
