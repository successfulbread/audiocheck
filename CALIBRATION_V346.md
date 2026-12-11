# v3.4.6 BETA — stricter 10 kHz dip and confidence labels

## Changes
- Tentative local dip depth 2.30 -> 3.25 dB; both shoulders 1.25 -> 1.85 dB; advantage over comparison dips .85 -> 1.40 dB. Strong local dip depth 3.0 -> 4.5 dB; both shoulders 1.65 -> 2.5 dB; advantage 1.2 -> 2.0 dB.
- Five-second checks require 1.85 dB local depth and 1.10 dB bilateral depth, versus 1.10 and .55 dB. Local occurrence 65% -> 75%. Across excerpts require at least two and at least half, with centre spread <=90 Hz. One-excerpt recordings need a strong dip and at least three 5-second checks with >=90% occurrence. Local candidates that fail cross-excerpt agreement are diagnostic only. Strong synthetic shifted, broad and narrow filter controls continue to pass.
- Rejected dips no longer receive weak FM fallback points, including the old 1.8 dB path; the 10 kHz suppression-notch route into AM also requires qualification. Genuine 9/10 kHz whistle tones are not changed.
- Visible confidence badges: Tentative, Likely, Clear finding; unconfirmed grey. Eligible origin index threshold for Likely reduced from 48 to 44, while 70 and the existing independent/specific corroboration requirement for Clear are retained. Tentative-only findings and unverified FM cannot be promoted by this change. Internal Possible/High enums remain for compatibility, with user-visible stage labels mapped separately. Other individual detector thresholds are unchanged except the 10 kHz notch. The index is heuristic, not a probability.
- Dark theme and upload workflow unchanged; engine version and report rerun prompt updated.

## Actual recordings (Standard, charts off)
Four local analyses were run in parallel before the final tighter complete-link consensus adjustment (which can only narrow the set of qualifying dips). All four completed. Baseline from saved v3.4.5 reports. These recordings are development controls, not a blind accuracy evaluation; they are not proof that any particular dip is absent from the original source.

| Recording | Old dip certainty | Revised dip certainty | Revised origin | Seconds (parallel) |
|---|---|---|---|---:|
| Old Memories (digital) | Possible | Not detected | Tentative Digital | 4.74 |
| Rock On (vinyl) | Possible | Not detected | Likely Vinyl / Record (4.00) | 9.45 |
| BBC broadcast original FLAC | Tentative | Not detected | Clear FM (12.40) | 9.46 |
| TkBckCrCsh | Not detected | Not detected | Tentative Digital (0.65) | 10.76 |

## Tests and limits
26 targeted tests passed (confidence/notch, prior pilot, periodic click, theme and FM tests); 5 additional synthetic notch tests passed. An older light-theme assertion fails because the current theme is dark; this was already incompatible with v3.4.5. No live Streamlit deployment, Deep or full regression suite run. Narrow or heavily damaged genuine notches may be missed more often. Further independent confirmed-notch recordings would be valuable. No new dependencies.
