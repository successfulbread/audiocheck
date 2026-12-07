# AudioCheQ v3.3.6 BETA — FM receiver discrimination

## Installation
Extract the update ZIP and replace corresponding files in the repository root, retaining folder paths; commit together and reboot Streamlit. Full ZIP is the complete source. No audio samples included. The upload interface, time limits, report storage and dependencies are unchanged. Both engine copies are identical.

## Changes
- Hiss-only tape findings are disabled. When no separate physical tape-compatible clue reaches 0.3 raw points, each positive hiss contribution is capped at 0.5 raw points (normally 0.3 applied after family scaling). Existing alignment, transport and independently corroborated noise rules are preserved. Hiss is still reported and may arise from receiver noise, tape or other electronics.
- Permit a strictly tentative FM filter lead without an independent pilot/RDS when all measured excerpts (at least two) have a steep 14.5–16.0 kHz edge, median decline >=50 dB, declared encoder low-pass >=2 kHz higher, no conflicting upper-band evidence, sample-rate ceiling, matched codec reference or adaptive codec signature. An MP3 scalefactor boundary can still match; a previous encoder or non-radio filter remains possible. This does not set the FM verified or independent-support flags, and is not a confirmed FM reception finding. Unknown or matching encoder filters remain diagnostic only.
- In the existing spectrum computation, distinguish unusually stationary upper-band energy from clearly varying programme content: upper-band interquartile power spread <=1 dB, absolute correlation with mid-band <=0.25, mid-band interquartile spread >=3 dB and upper-band relative level <=-18 dB. With a reliable near-19 kHz pilot only, reduce wideband penalties when the remaining nonstationary broad-band excerpts are fewer than the existing majority threshold. This is not a positive FM vote. Without a reliable pilot the existing penalty is unchanged. Structured interference can have low spectral flatness, so do not require a flat noise spectrum for this diagnostic. No additional STFT pass.
- Avoid labeling weak digital-compatible production clues as a separate direct digital carrier when FM evidence qualifies; retain production characteristics in the separate evidence group. A tentative filter-only FM lead does not suppress independently supported tape findings. Existing stronger pilot/RDS rules remain intact.

## Validation
44 targeted tests passed (eight test modules, including four new regression tests). Four expectations in three older test modules were intentionally updated for the new FM and hiss policy; the underlying controls still test encoder ambiguity, independent confirmation and noise measurement. Python compilation and engine-copy equality verified. Full historical suite and live Streamlit deployment not run.

Actual recordings, Standard mode, charts disabled:

| Recording | v3.3.5 finding | v3.3.6 finding |
|---|---|---|
| Silicon Chip FM tuner | Tentative tape | Tentative FM (3.50 FM, 0.30 tape points) |
| Tivoli Model 1 tuner | Likely FM | Likely FM (10.50 FM, 0.30 tape points) |
| Aswad African Children (FM to cassette) | Undetermined | Undetermined |
| Kiss FM remaster | Undetermined | Undetermined |
| Disconnection cassette | Tentative tape | Tentative tape |
| Monkey Paw cassette | Possible tape | Possible tape |
| Disconnection vinyl | Possible vinyl | Possible vinyl |
| Monkey Paw vinyl | Tentative vinyl | Tentative vinyl |
| Old Memories WAV | Undetermined | Undetermined |
| Always Together MP3 | Undetermined | Undetermined |
| WKTU FM | Undetermined | Undetermined |
| CKFH AM | Undetermined | Undetermined |

All 12 completed without reported optional errors. Kiss FM was trimmed to 240 seconds with stream copy (no re-encoding). The unchanged baseline was freshly run on the two tuners and Aire FM; other previous results are from prior tests. Aire FM remained undetermined on the initial revised scoring pass because a compatible encoder reference was found. Initial revised Tivoli had stationary upper-band evidence in 3/3 excerpts. Final tuner timings were 6.31 and 5.96 seconds locally; prior fresh baseline values and machine load differ, so no speedup is claimed. These are development controls rather than independent validation. Deep-mode retest, complete historical corpus, and graph-enabled/live deployment remain outstanding. The main unresolved issues are reception detection without pilot/filter separation, historical FM-to-tape transfers, and digital-source recognition. Do not treat heuristic points as probabilities.
