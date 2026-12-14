# AudioCheQ v3.6.5 BETA — subthreshold tape evidence

## Changes
- Add a guarded low-weight tape lead for repeatedly measured small channel offsets and diffuse inter-partial noise. The offset range is 0.012–0.065 ms; require at least two non-overlapping excerpts with same-sign offsets, at least eight accepted frames and 40% excerpt coverage, stable local delay spread, and at least six qualifying frames per excerpt (at least 40% of accepted frames). Each qualifying frame has measured mid/high band correlations >=0.85, band-delay disagreement <=0.012 ms, and high-band correlation improvement >=0.025 after alignment. A median alone is insufficient.
- Require the existing repeated diffuse noise check. Add 0.90 raw alignment and 0.75 raw hiss points (0.45 applied each). Do not duplicate existing alignment or hiss points; keep existing stronger tape cluster and disc safeguards. No bandwidth points or digital penalty added from this weak rule. Do not infer tape-head azimuth, RPM, speed correction or a stronger confidence tier from the new combination alone. Stereo mixing and processing can imitate the observations.
- Allow the tentative lead alongside independently supported broadcast evidence, without promoting it to a separate confirmed stage. Existing origin thresholds and strong physical evidence rules retained. Author credit moved to version line at bottom of introductory panel. Both engine versions and app version synchronized. No new dependencies.

## Actual Standard-mode checks (charts disabled)
| File | Result | Selected scores |
|---|---|---|
| TMS from Compilation A, baseline 3.6.4 | Origin undetermined | Tape 0, FM 0.75 |
| TMS from Compilation A, revised | Tentative Cassette / Tape | Tape 0.90, FM 0.75, digital 0 |
| Old Memories | Tentative Digital source | Digital 0.65, tape 0 |
| VF Jack and the Bean Stalk | Clear Vinyl / Record | Vinyl 9.20, tape 0.30 |
| Check It Out | Likely Cassette / Tape; Tentative FM | Tape 2.20, FM 3.50, digital -0.75 |

Compilation A: two qualifying excerpts at 0 and 58.05 seconds; measured median +0.0224 and +0.0215 ms; 14 and 11 qualifying half-second frames. Diffuse noise in two excerpts. No nonfatal issues on the four revised actual file runs.

## Validation
38 targeted automated tests passed (8 new cases including score reconciliation, missing clues, correlation improvement, independent excerpts, disc protection, combined FM and credit placement). Full legacy suite, Deep-mode audio, browser rendering and live deployment not tested. This is a conservative heuristic calibrated on a small reference set, not a validated probability of tape origin. Install all update files together.
