# AudioCheQ v3.5.8 BETA

## Changes
- Weak pilot search widened to 19,000 ±25 Hz, with four-second non-overlapping native-rate frames across the analyzed recording (up to 300 seconds), decoded in 24-second batches. Qualification requires a stable channel/frequency cluster in at least 67% of frames, local prominence and superiority over neighboring comparison bands. Extremely faint numerical/codec traces remain weak evidence only. No change to verified-pilot or playback-speed rules.
- A repeated 14.5–16 kHz cutoff dropping at least 45 dB with a qualified notch at least 5 dB deep can support Tentative FM if there is no conflicting bandwidth evidence or matched encoder/adaptive-codec signature. These correlated filtering clues cannot by themselves establish Likely/Clear reception. No extra points are awarded merely for combining them.
- Origins card top contains result and all origin scores only (plus card title/confidence); options, explanation, interpretation, measurements and detailed scoring are under Why. Electrical hum Why includes a table of example countries/regions using 50 and 60 Hz, including the Japan split and copying caveat.
- App and engine versions synchronized; analyzer mirror unchanged except version. No new dependencies or folders.

## Actual Standard-mode retests (charts disabled)

| Audio | Result | Notes |
|---|---|---|
| Dedheart | Tentative FM radio | 2.35 FM points (2.00 cutoff + 0.35 notch); 15.50 kHz edge, 69.3 dB drop, 3/3 excerpts; notch near 9665.72 Hz. 31/64 frames passed expanded trace checks; 59/64 locally prominent; pilot unqualified. FM remains a filtering lead, not verified reception. |
| TkBckCrCsh | Tentative Cassette / Tape or Digital source | Tape 0.67, digital 0.65; previous 0.50 FM point removed by stricter competing-peak/full-duration check (26/51 frames pass, 48/51 locally prominent). |
| BBC direct FM reference | Clear FM radio | 14.40 FM points, verified pilot retained. |

33 targeted tests passed, including four new tests, existing faint-pilot, confidence, hum, localized RPM, origin-layout and startup checks. Two initial startup assertions expected the old release string; updated to 3.5.8 and rerun successfully. Tests cover synthetic shifted weak line, competing stronger line, brief transient line, cutoff/notch qualification and shallow/rejected controls, result layout and country table. Full legacy suite, Deep mode, and live Streamlit deployment not tested. The real recordings were tested before/after the final diagnostic-text-only refinement as applicable. The reference set does not estimate general false-positive rates.
