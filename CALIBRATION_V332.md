# AudioCheQ 3.3.2 BETA — analog/digital calibration

Replace all eight Python files from the update archive together in the repository root. The full archive includes the existing uploader, dependencies, documentation and regression tests. No dependency or upload-limit changes. The engine and analyzer compatibility copy are identical.

## Changes
- Digital origin eligibility requires a production-compatible precision/rhythm/waveform measurement AND another independent evidence family. The displayed weak cleanliness points are retained but cannot alone establish a digital source. Low-frequency rumble alone below 0.6 applied points also cannot establish a disc.
- Possible crackle without qualified rotation gets a 25% raw reduction. Distinct tape-compatible effects reduce unvalidated crackle further by 40%, unless separate qualified disc evidence exists. Two independent tape-defect families now earn up to 2 raw corroboration points (three: up to 3), subject to the original family caps. Coherent fixed alignment plus repeated losses can qualify; hiss alone cannot. Repeated 50–75 ms treble losses and flat-band noise modulation are limited corroborating clues; they do not independently establish tape.
- 250 ms alignment fallback (only when the existing 500 ms detector is not qualified and the shorter-window variable pattern is supported); retain the measured delay in each band. Short treble candidate windows use 25 ms frames and conservative flank tests; overlap with existing candidates is excluded.
- Historical-speed granular rotation search accepts a slightly smaller event pool only with additional quiet-event and autocorrelation evidence. A tentative surface result can retain a tentative fit. This did not recover the 78 RPM reference's speed. No fabricated nominal RPMs.
- Lossless-file history reports a substantial measured cutoff below Nyquist as possible previous lossy encoding or deliberate filtering. This is not proof of encoding ancestry, FM, or digital origin. Single-excerpt evidence requires at least 12 seconds and 30 dB drop.
- Describe four upper-band shelves by relative level, flatness, IQR and midband correlation, distinguishing noise-like, programme-like, mixed and very weak bands. No extra origin points. Original broadcast bandwidth scoring unchanged.
- Mains peak screening additionally checks narrowness against nearby shoulders. Persistent low-frequency lines (16–90 Hz) are measured and displayed as possible equipment features, without assigning equipment identity. Screen 25/30 Hz odd-harmonic families, requiring fundamental and third harmonic; report conditional half-rate possibilities, not an automatic speed correction. Actual half-speed example does not qualify. More robust motor attribution and larger speed estimates require independent references.

## Local testing
29 current targeted tests passed (v327–v332). An additional broader historical run produced 48 passes and five failures before stopping at the failure limit. Four failures reproduce unchanged on v3.3.1; the fifth is a deliberately changed digital-original gate (wide response and a quiet floor do not establish digital). One v3.3.0 test was updated to expect the new corroboration rule. No claim of full historical-suite success. HTML report functions rendered from the six final calibration files; live Streamlit deployment was not tested.

Real-file comparisons (standard, charts disabled, local only; five-minute length limit temporarily relaxed in the calibration harness for long clips):

| Sample | 3.3.1 | 3.3.2 |
|---|---|---|
| Reel-to-reel original-clip | Digital | Undetermined |
| Half-speed original | Tape | Tape, speed unestablished |
| 78-raw | Record | Record, RPM unestablished |
| Digital original FLAC | Digital | Digital |
| Digital MP3 | Digital | Digital |
| Converted FLAC | Digital | Digital + possible prior lossy/filter warning (13.25 kHz, 30.4 dB) |
| Vinyl-Before | Vinyl | Vinyl |
| Little Richard | Vinyl | Vinyl |
| Why | Vinyl | Vinyl (known cassette; unresolved) |
| Freak City Rappin' | Vinyl | Tape |
| Crucified by Love | Digital + FM | FM (known cassette; unresolved) |
| KFDI | AM | AM |
| WGR | AM | AM |
| CKLG | AM | AM |
| CFNY | FM + vinyl | FM + vinyl |

The cassette cases and shellac RPM still need improved discrimination. Origin weights remain heuristics. The additional screens modestly increase processing time. No calibration audio bundled.
