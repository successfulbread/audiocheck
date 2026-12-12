# AudioCheQ 3.5.6 BETA — localized rotation recovery

Adds a fallback scan when conventional rotation is unconfirmed and disc-like crackle is present. Overlapping 36-second blocks (18-second steps) cover the recording up to 300 seconds. Local high-frequency impulse peaks are timed at sample resolution and grouped into measured 0.6–2.4 second trains. Missing turns are allowed. Waveform similarity, timing residuals, musical onset and rhythm checks, independent runs and surface-noise corroboration constrain promotion. Nonstandard patterns remain diagnostic timing clues rather than physical RPM claims. Established conflicting timing is not overridden. The details and click-alignment graph expose observed timestamps, fitted period, RMS residual, waveform correlation and missing turns. Local fits do not feed automatic speed correction or shifted-reference searches.

## Actual standard-mode retests
| Recording | Measured RPM | RPM finding | Origin |
|---|---:|---|---|
| Philco LP | 33.337 | Clear 33 1/3 | Clear Vinyl / Record |
| VF Jack and the Bean Stalk | 45.070 | Likely 45 | Clear Vinyl / Record |
| Old Memories | — | No reliable RPM clue | Tentative Digital |

Philco: 3 disjoint runs, 21 displayed events; best run 6 clicks with one missing turn, 1.799787 s, 0.0097 ms fit residual and 0.843 median waveform correlation. VF: 2 disjoint runs, 14 clicks, periods 1.331272 and 1.330605 s, 2.49 and 0.98 ms RMS respectively. Residuals describe the measured click fit, not absolute turntable calibration accuracy. Neither file had nonfatal analyzer issues. HTML details and click graphs were generated. Standalone scan of the earlier clock-like sample retained a 30 RPM-equivalent candidate but selected no standard physical RPM.

## Tests and limitations
36 targeted tests passed; eight failures reproduced on unchanged v3.5.5 (30 pass / 8 fail), with all six new tests passing. Standard-mode scan added 19.15 s for Philco and 4.52 s for VF in this environment. These are limited reference checks, not a calibrated false-positive rate. Clean records or sparse/nonrecurring defects may still have no reliable RPM clue. Live Streamlit deployment and Deep mode were not tested.
