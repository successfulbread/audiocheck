# AudioCheQ v3.5.5 BETA — origin confidence calibration

## Changes
- Global heuristic Likely threshold 44 -> 36 and Clear threshold 70 -> 65 for eligible origin stages; existing source-specific eligibility, competing-medium safeguards, and TV special case remain. Tentative eligibility is unchanged. These are not calibrated probabilities.
- Confirmed irregular crackle across independent quiet passages, with no contradictory tape-alignment or corroborated transport evidence, can qualify for Likely disc even without measured rotation. The generic uncorroborated crackle discount remains; qualified crackle receives up to 5.5 raw points before existing family scaling, rather than up to 2.5. Crackle alone cannot become Clear. No extra points for mono alone.
- Confirmed nominal click rotation raw weight 8.5 -> 9.5 (existing 7-point mechanical cap); repeated varying two-band channel alignment 6 -> 7 (existing 3-point channel cap); corroborated vertical groove-compatible resonance 1.5/2 -> 1.8/2.5. Generic rumble, fixed delay, weak crackle, hiss and generic dropouts remain unchanged.
- Confirmed direct FM pilot raw weight 18 -> 20 with qualifying bandwidth, 12 -> 14 without. Existing contradiction penalties, cap and shifted-pilot rules remain; unverified FM is kept tentative (confidence capped at 35) so the lower global threshold does not upgrade weak traces or filtering. RDS scoring unchanged.
- RPM detector, electrical hum detector and speed-reference validation unchanged. No new assumptions about LP speed; a mono LP does not by itself establish 33 1/3 RPM. Application and required/loaded engine version synchronized at 3.5.5 BETA.

## Actual standard-mode controls
| Recording | v3.5.4 | v3.5.5 |
|---|---|---|
| 1949 Philco LP (33 1/3 RPM reference) | Tentative Vinyl; 1.80 vs tape 0.72 | Likely Vinyl; 3.60 vs tape 0.72; index 51 |
| Rock On 7-inch single | Likely Vinyl; 4.00 | Likely Vinyl; 4.00 |
| Blue Skies FM-to-cassette | Tentative combined Tape + FM; 2.08 / 4.50 | Tentative combined; Tape stage Likely, FM stage Tentative; scores unchanged |
| Tivoli direct FM | Clear FM; 10.50 | Clear FM; 12.50 |
| Old Memories digital | Tentative Digital; 0.65 | Tentative Digital; 0.65 |

The prior results are from the v3.5.4 calibration report and saved reference outputs. All five were reanalyzed in v3.5.5 with no nonfatal analysis issues. All five still have no reliable RPM clue. This is a small reference set, not an accuracy estimate.

## Tests
86 targeted tests: 78 passed, 8 failed. Same test set without the seven new tests: 71 passed, 8 failed on unchanged v3.5.4. All eight failure IDs match. Existing intentional expectations were updated for version, qualified crackle classification and the new confirmed pilot weight. All seven new tests passed, including qualified quiet crackle, music-dominated rejection, generic hiss/filter rejection, verified signatures, unverified FM, competing alignment and no crackle-only Clear. Startup compatibility tests passed. Live deployment and Deep mode were not tested.
