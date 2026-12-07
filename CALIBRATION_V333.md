# v3.3.3 BETA — tape calibration

## Changes
- Apply the same 0.6 scale to shared hiss evidence for tape and vinyl. Move one point of the tape mechanical budget to surface/quiet noise (3 and 2 respectively); retain the 12-point ordinary budget.
- Screen lower spectral envelopes under changing programme audio in separate one-second blocks. Report percentile-envelope levels, not isolated hiss RMS. A candidate receives limited shared weight (0.65 tape / 0.5 vinyl before scaling) and does not identify tape by itself.
- Keep sparse coherent two-band delayed frames; allow separate excerpts to corroborate a strong broadband delay. Broadband noise can reinforce weak alignment. Fixed delay is not unique to tape.
- Track short 4-second musical passages with independent nonharmonically related partials, measuring 3.3 seconds after trimming. Require matching modulation rates, amplitude agreement and correlated pitch tracks. A musical candidate remains tentative, is not an absolute speed reference, and needs separate analog evidence for a small tape contribution. The long tracker remains a fallback.
- Reduce stable musical-line weighting, retaining the independent digital evidence requirement. No source-specific labels or file names enter the detector.
- Display lower-envelope measurements, sparse alignment status and musical partials in the detailed report.

## Validation
32 targeted tests passed (v3.3.3, v3.3.2, v3.3.1, v3.3.0, v3.2.9, v3.2.8 and the v2.9.0 musical modulation control). All runtime modules compile; both engine files are identical. The rendered origin/analog HTML was checked using Mother of Sue; live Streamlit/mobile deployment was not tested. The full historical suite was not rerun. The runtime duration limit is unchanged; local checks temporarily allowed 600 seconds. Why (608 seconds) exceeded even that temporary limit and was not included in the final comparison. The final report-only extension retains additional measured lines that agree with the selected musical pair; no score changes. The shorter tracker passed controlled mono wobble tests, but no qualifying musical wobble appeared on the four latest tape controls. The lower-envelope screen is not source separation. Further calibration is needed for clean mono and restored tapes. These are heuristics, not empirical likelihood ratios.

## Standard-mode sample runs
| File | Result | Seconds |
|---|---|---:|
| OriginalReadersATrack01(1).mp3 | Tentative Cassette / Tape | 5.02 |
| sue-justnr.mp3 | Tentative Cassette / Tape | 6.09 |
| Cassette-Tape-Before.mp3 | Tentative Cassette / Tape | 1.84 |
| interview-hum.mp3 | Origin undetermined | 2.51 |
| local-before.mp3 | Likely Vinyl / Record | 3.23 |
| test-audio-mp3-128kbps(1).mp3 | Tentative Digital source | 3.94 |
| JOPC - Freak City Rappin Part 1.mp3 | Tentative Cassette / Tape | 6.63 |
| CrucifiedByLove.mp3 | Tentative FM radio | 8.81 |
| 78-raw.mp3 | Tentative Vinyl / Record | 4.89 |
| WGR get down.m4a | Possible AM radio | 4.95 |
| 2007 _TMS_Check_It_Out.mp3 | Tentative FM radio | 6.14 |
| day-raw.mp3 | Tentative Cassette / Tape | 6.49 |
| OriginalReadersATrack02.mp3 | Origin undetermined | 6.28 |
| Cassette-Tape-After.mp3 | Tentative Cassette / Tape | 1.66 |
| Vinyl-Before.mp3 | Likely Vinyl / Record | 3.67 |
| test-audio-flac-16bit-44khz(1).flac | Tentative Digital source | 4.30 |
| trick-fake-flac-24bit-from-128kbps-mp3.flac | Tentative Digital source | 4.03 |
| original-clip.mp3 | Origin undetermined | 1.96 |
| KFDI-1974.mp3 | Possible AM radio | 1.82 |
| CKLG-1970-08-Rick-Honey.m4a | Possible AM radio | 6.20 |

Mother of Sue: 1.09 tape, 0.30 vinyl; lower-envelope readings −62.9, −62.8, −62.7 dBFS. Nonesuch and Wedding Music: 1.56 tape, 1.20 vinyl. Pavan: stable-line digital score 1.28, origin undetermined.
