# AudioCheQ 3.7.4 BETA — groove echo and rotational noise

Install all files from the update over v3.7.3, or use the full package. Restart Streamlit. No new runtime dependencies. Previous saved reports retain their original findings.

## Changes

- Groove pre-echo: search for faint waveform copies preceding louder, broadband audio rather than relying on periodic thuds alone. Report the measured delay, equivalent RPM, separated waveform matches, copy level relative to the later sound, polarity and match locations. Search 0.68–2.15 seconds, near 33⅓, 45, 78 and 80 RPM (±7% speed). Suppress isolated matches, competing delay clusters and inconsistent polarity. A fixed sample-exact offset across widely separated sections is explicitly flagged as possible processing.
- Rotational swish: measure the 30th spectral power percentile in 3.9–5.2 and 5.6–7.1 kHz as a noise-floor proxy. Detrend and regress out music-band energy. Select a candidate using the first half; require both bands to reproduce the frequency, phase and adequate modulation depth in the second half. Reject close competitors and prominent musical-band modulation. At least 32 seconds and adequate upper-band audio are needed. Peak-to-peak depth is shown separately by band and half.
- Surface noise profile: summarize existing granular-crackle measurements as impulse rates in measured passages, quiet-passage rates, and distribution across sections. Reuse full-file blocks or existing excerpts. No duplicate crackle scoring or extra waveform analysis.
- Qualified clues appear below the existing RPM result and in RPM and Origins → Why? Positive and negative diagnostics and measured details are saved with new reports. The headline still uses the existing timing test. No additional origin points, physical speed correction or click-chance percentage. These tests cannot establish lacquer/acetate vs. pressed vinyl. They are heuristic, not calibrated statistical probabilities.

A single bounded mono 16 kHz decode (up to 300 seconds) supplies both new checks; the pre-echo test downsamples to 8 kHz. FFTs for the swish test are computed in batches. The surface profile reuses measurements already collected. A filtered, narrow-band or noisy transfer can obscure either test. Full-file processing artifacts, periodic machinery, tape print-through and music can imitate a groove effect; an exact synthetic copy is not proof of a disc.

## Development calibration — 23 real recordings

These are standalone diagnostic tests on existing uploads and previously sourced reference clips, not a blinded accuracy estimate. Recorded files may contain multiple media or undocumented restoration. The 1949 Philco processed transfer is not ground truth for physical pre-echo.

| Recording | Pre-echo | Rotational noise | Additional scan time (s) |
|---|---|---|---:|
| The_Love_Of_Life.mp3.mpeg | No qualifying result | No qualifying result | 0.53 |
| CIA.mp3.mpeg | No qualifying result | No qualifying result | 1.15 |
| STQWCOWSnippet.mp3.mpeg | No qualifying result | No qualifying result | 0.28 |
| ckfm-banas-aug7-79(1).mp3 | No qualifying result | Unavailable | 0.76 |
| DAB-FM-capture-4SC(2).mp3 | No qualifying result | No qualifying result | 0.46 |
| cfny-marsden-80(1).mp3 | No qualifying result | No qualifying result | 1.20 |
| 01-Homme Tout Petit.mp3 | No qualifying result | No qualifying result | 0.60 |
| 02.04. Today.mp3 | No qualifying result | No qualifying result | 0.64 |
| Superstudio - Calibro 35 Cassette Tape.mp3 | No qualifying result | No qualifying result | 0.98 |
| Superstudio - Calibro 35 Vinyl 45rpm.mp3 | No qualifying result | No qualifying result | 0.77 |
| 1949 Philco 33 Demonstration Album (processed mono transfer) | Tentative 1.80000 s (33.333 RPM eq.) — processing warning | No qualifying result | 1.42 |
| Superstudio - Calibro 35 Vinyl 33rpm.mp3 | No qualifying result | No qualifying result | 1.01 |
| 'Superstudio - Calibro 35 CD.mp3 | No qualifying result | No qualifying result | 0.97 |
| test-audio-flac-16bit-44khz(1).flac | No qualifying result | Unavailable | 0.18 |
| philco_alt.mp3 | No qualifying result | No qualifying result | 1.03 |
| happy_acetate.mp3 | No qualifying result | No qualifying result | 0.95 |
| happy_pressed78.mp3 | No qualifying result | No qualifying result | 1.09 |
| garage_acetate_a.mp3 | No qualifying result | Tentative 1.33238 s (45.032 RPM eq.) | 0.98 |
| pretty_sue_acetate.mp3 | No qualifying result | No qualifying result | 0.98 |
| untitled_78_acetate.mp3 | No qualifying result | No qualifying result | 0.24 |
| acetatealltherain.mp3 | No qualifying result | No qualifying result | 0.69 |
| acetatethesilenttreat.mp3 | No qualifying result | No qualifying result | 0.68 |
| vinyl.mp3 | No qualifying result | No qualifying result | 0.61 |

Standalone test elapsed time: median 0.77 s, maximum 1.42 s on the development host; deployment performance may differ.

### Two useful observations

- Philco: 20 separated matches at approximately 1.80000 s (33.333 RPM equivalent), median correlation 0.328, estimated copy −51.4 dB, 90% polarity consistency, 80% at the identical 8 kHz sample delay. The fixed delay is suspicious for prior digital processing. The alternate transfer did not qualify. Do not promote this to a verified disc speed.
- Garage acetate reference (Internet Archive item https://archive.org/details/setmefree-rain): 1.33238 s (45.032 RPM equivalent); cross-band/half phase agreement 0.945 (not a probability), modulation depth 1.50/1.66 dB in the first half, 2.48/2.26 dB in the second. This is a tentative recurring-noise clue consistent with a 45 RPM disc. The specific medium cannot be established by this test.
- The matched Happy Feet lacquer/acetate and pressed shellac 78 transfers did not produce a qualifying result. Neither test discriminates acetate from other disc materials. No qualifying new result on STQ; v3.7.3's supported 32.15 RPM rumble result remains intact.
- No qualifying new results on the matched Calibro 35 digital, cassette, pressed 33 and 45 controls. This supports conservative reporting, not proven sensitivity or specificity.

## Regression validation

41 selected automated tests passed, including new synthetic positive controls for 33⅓-class shifted, 45 and 78 RPM pre-echo, post-echo and no-echo negatives, stable swish, random noise, changing rate, musical gain modulation, short/low-rate recordings, surface profile, and live/saved-report HTML parity. Existing startup, timing gauge, adaptive, motion and origin-layout tests passed. Full-engine checks of STQ and Homme Tout Petit retained Likely Vinyl / Record and 32.15 RPM and 45.21 RPM timing respectively. No live deployment or full historical-suite run. The examples were used during development; no independent held-out material classification validation.
