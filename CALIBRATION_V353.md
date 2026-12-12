# v3.5.3 BETA — electrical hum validation

Based on v3.5.2 upload-only. No external audio retrieval or origin weighting changes other than stricter hum qualification affecting technical speed references and any downstream corroboration. Engine and compatibility mirror are identical.

## Detection
- Independent 4–8 second periodograms, 6–8 seconds for ordinary excerpts; no overlapping blocks counted as independent. Weak candidates must repeat in >=60% of blocks (at least two where possible). Short single-block excerpts can provide tentative clues only.
- Weak narrow peaks: >=7 dB local prominence and isolation. For verified harmonic families, >=12 dB prominence and >=10 dB isolation; at least two simultaneous harmonics imply a common fundamental within 0.10 Hz of a seed. Require at least two independent blocks and consistent frequency. At least two separate excerpts with a common base are required for Likely; three and limited rival evidence for Clear. Neither proves the signal was mains electricity.
- Prefer the better-supported family at Tentative when no coherent family is established. Extremely close ties (difference <0.05 or <1.5% of top index), or no eligible peaks, are Uncertain. Indices are relative heuristics, not percentages or probabilities. Tentative cannot feed hum-derived playback speed.
- Europe / Asia is an illustrative label, not geography inference: both regions include exceptions, 50 Hz is used elsewhere, and later copying may introduce interference.
- Dedicated 40–310 Hz heatmap uses actual selected-channel audio and right-edge markers at measured frequencies, not drawn synthetic spectral lines. Longer parent excerpts may be cropped to central 18 s. Old peak plots retained but no unsupported boxes in mains graphs.

## Actual files
| File | Mode | Result | 50 index | 60 index | Coherent sections (50) |
|---|---|---|---:|---:|---:|
| The Fall of the King | Standard, charts | Tentative 50 Hz | 3.95 | 1.25 | 0/3 |
| The Fall of the King | Deep, no charts | Tentative 50 Hz | 10.89 | 1.25 | 0/6 |
| Joe Jackson Steppin' Out | Standard, no charts | Tentative 50 Hz | 4.22 | 4.16 | 0/3 |
| Old Memories | Standard, no charts | Tentative 50 Hz | 1.33 | 0 | 0/1 |

Fall Standard peaks 50.22, 199.63, 200.40 Hz; no hum used in playback speed. Standard full analysis with charts completed in 9.26 s; no optional issues. Deep completed in 16.35 s. Old Memories has only one weak peak at 200.01 Hz, not evidence of actual mains. Joe Jackson has near-tied weak evidence, so stricter screening can lose a genuine hum speed clue and associated FM corroboration. Stable musical tones can still resemble hum; results are not geographic identification.

## Tests
8 existing hum-focused tests passed (including white noise, digital music, 50/60 Hz injected hum, opposite polarity and MP3 tests). 6 new tests passed (shifted coherent harmonics, incoherent harmonics, single tone, equal tie, real chart). 35 of 39 tests in selected additional regression suites passed; four failures reproduced on v3.5.2 (legacy RPM selected-speed key, obsolete light CSS, shifted FM text, old 38 kHz card explanation). No live Streamlit deployment test or full test suite. No external media retrieval restored.
