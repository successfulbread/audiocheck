# AudioCheQ v3.3.7 BETA — shifted FM pilot and nested filtering

## Installation
Extract the update ZIP at the repository root, retaining relative paths. Commit the files together and reboot Streamlit. The full package is a complete replacement source tree. No audio samples or dependencies are added. Upload, report saving and file limits are unchanged.

## Changes and provisional rules
- A standard-screen shifted pilot candidate 4–180 Hz from 19 kHz must have at least two strong matching excerpts, median prominence >=18 dB, and relative level >=-85 dB. Exclude residual-only and unqualified traces. Require tape-compatible coherent alignment or fast tracked flutter (not a validated record rotation), or a separate agreeing selected mains-hum speed reference. Four and a half raw pilot points with tape-compatible evidence; six with a closely agreeing hum reference. The hum offset must be non-nominal (at least 0.10%), same direction and within 0.06 percentage points of the pilot offset, in at least two excerpts or one excerpt with tape evidence. No credit for agreement with musical tuning alone, the consensus speed estimate (which includes the pilot), or the pilot itself. Flutter may be measured on the candidate line, so tape-compatible modulation is not independent proof of FM. Shifted findings remain tentative, never verified FM/RDS. The previous wide-search pathway remains unchanged.
- The existing stationary upper-band penalty reduction now also applies to a qualified shifted pilot, not just a strong nominal pilot. The full wideband contradiction remains if enough excerpts still contain nonstationary broad energy. No bonus for upper-band noise alone. Existing tape-stage selection and strong nominal-pilot rules retained.
- A persistent 14.5–16.5 kHz FM-compatible edge with adequate measurement headroom can be reported prominently as **FM-compatible filtering — reception unconfirmed** when origin gates do not support an FM stage. This is a diagnostic label, not a new stage or extra points. MP3 scalefactor/reference matches remain an alternative explanation.
- Within the existing Welch spectrum, inspect an inner 14–15.5 kHz shoulder at least 1 kHz below an outer 15.5–17.5 kHz edge. Require at least a 6 dB local decline in adjacent 500 Hz bands, wholly below the outer cutoff, lower-side level >=-55 dB relative to midrange, and agreement within 0.5 kHz in at least two-thirds of excerpts (minimum two). Report median inner edge, local decline, residual relative level, persistence in the bandwidth explanation. No extra FFT pass, no separate origin points. A local spectral shoulder is not proof of previous broadcast filtering; music, equalization and encoding may imitate it. No dedicated sub-edge reception-noise classifier is claimed.

## Recording validation
Standard mode, local, charts disabled, one BLAS thread. Baseline v3.3.6 freshly retested on the three shifted pilot examples and FLAC/MP3 pair. Remaining control baseline results come from previous validation.

| Recording | v3.3.6 | v3.3.7 | FM points before / after | Seconds |
|---|---|---|---:|---:|
| Baton Rouge (FM cassette) | Tentative tape | Tentative tape + FM | -6 / 3 | 6.56 |
| Blue Skies (FM cassette) | Tentative tape | Tentative tape + FM | 0.35 / 4.85 | 6.27 |
| Steppin' Out (FM reel-to-reel) | Possible tape | Tentative tape + FM | 2.25 / 8.25 | 6.19 |
| BBC Track 10 MP3 | Undetermined | Undetermined; FM-compatible filter unconfirmed | 3.75 / 3.75 | 6.10 |
| BBC Track 10 FLAC | Likely FM | Likely FM | 12.4 / 12.4 | 5.78 |
| Silicon Chip tuner | Tentative FM | Tentative FM | 3.5 / 3.5 | 6.27 |
| Tivoli tuner | Likely FM | Likely FM | 10.5 / 10.5 | 5.74 |
| Old Memories (digital WAV) | Undetermined | Undetermined | 0 / 0 | 3.85 |
| Always Together (digital MP3) | Undetermined | Undetermined | 0 / 0 | 5.11 |

Nine successful Standard analyses, mean 5.76 seconds, no reported optional issues. The BBC MP3 has a secondary shoulder at 15.00 kHz, 11.8 dB local decline, residual -37.8 dB relative to midrange, in 2/3 excerpts. Its lossless counterpart retains a near-nominal pilot and 15.25 kHz edge. The MP3 remains ambiguous: the 16 kHz primary edge matches codec references. Steppin' Out has a 15.00 kHz inner shoulder (7.7 dB, 3/3 excerpts) and a 19 kHz candidate offset -0.192%, agreeing with a 50 Hz hum offset -0.167% (one excerpt with tape support). Baton Rouge and Blue Skies are tentative shifted leads supported by tape-compatible flutter or alignment, not independent speed confirmation. All three preserve their tape scores; no claim to distinguish cassette from reel-to-reel in these examples.

## Automated validation and limitations
70 targeted tests run: 69 passed and one pre-existing rotation test failed (test_standard_preference_not_forced in test_v300_speed_fm_rotation.py; reproduced unchanged on v3.3.6). Five new regression tests passed, covering shifted-pilot gates, hum independence, broad-band contradictions, codec ambiguity and unchanged strong-pilot scoring. Engine copies identical; modified Python modules compile. Deep Steppin' Out retest did not complete within the execution timeout. The wider corpus, graph-enabled results and live Streamlit deployment were not retested. Samples are development controls, not independent blind validation. Pilot-related speed-estimation behavior outside origin fusion remains unchanged. Thresholds are provisional and points are heuristic, not probabilities. Other unresolved issues include pilot-free FM, remastered broadcasts, AM reception, positive digital identification, and independent validation of shifted-line false positives.
