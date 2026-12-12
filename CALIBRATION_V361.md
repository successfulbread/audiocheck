# AudioCheQ 3.6.1 BETA - corroborated tape and dual origins

## Scoring and presentation changes
- Repeated small, coherent, same-polarity two-band delays (0.025 to 0.10 ms), qualifying diffuse inter-partial noise in multiple excerpts, and separate repeated nonstandard noise timing can jointly support a Likely tape-compatible path. Require a repeated timing fit, reject tempo-related/conflicting timing, and avoid duplicating existing alignment/hiss points or the weak composite bonus. These are heuristic clues, not confirmed azimuth, magnetic hiss, or a calibrated probability.
- Separately supported tape candidates may coexist with qualified FM candidates. A particularly steep, persistent 14.5-16 kHz edge at least 2 kHz below the declared encoder low-pass may appear as Tentative FM alongside the corroborated tape cluster or stronger alignment/transport evidence, even if an earlier codec pattern also matches. Adaptive codec matches and matching current encoder low-pass remain excluded. This route cannot confirm FM reception, the pilot, or a playback speed reference. Noise and stereo effects can also arise in radio reception; multiple stages remain an interpretation, not proven history.
- Direct digital-only path: the corroborated small-delay/noise/timing cluster earns -0.75. Sustained qualified hiss plus technical pitch variation and repeated interruptions earns -1.5. The existing single strongest applicable deduction remains in force, so this is not stacked on verified disc, tape, or FM penalties. Noise alone, file codec, and missing evidence earn no deduction.
- The main Origins card shows a common-scale diverging bar chart of actual applied positive and negative points, signed net totals, and a zero line. Numerical support and deductions remain visible even when they cancel. Older net-only reports are marked accordingly if their contributions cannot be reconciled. Existing origin indicators and detailed Why sections remain in place. Snapshot validation tested without widening its HTML allowlist.
- Likely/Clear thresholds and underlying RPM, power hum, and FM pilot detectors are unchanged. No dependencies added.

## Actual full-file retest: 2007 _TMS_Check_It_Out.mp3
Standard baseline v3.6.0: Tentative Cassette / Tape; tape +1.25, FM +3.50 unselected, digital 0. No penalty was applied to digital (not a display error).

Final v3.6.1 Standard and Deep both: Likely Cassette / Tape; Tentative FM radio. Applied points:
- Tape +0.25 recurring texture near 87.47 RPM (mechanism unconfirmed), +1.20 small channel delays across three excerpts (-0.047 to -0.035 ms), +0.75 diffuse inter-partial noise across two excerpts = +2.20.
- FM +3.50 (16 kHz edge, 60.9 dB drop, all 3 Standard excerpts; declared low-pass 18.5 kHz). Codec scalefactor/reference matches remain a confounder. No verified FM pilot or RDS. Tape/FM order is not proven.
- Digital-only -0.75; all other categories zero. No nonfatal issues. Standard and Deep both completed with charts disabled.

Final Standard reference retests: Old Memories Tentative Digital (+0.65), Dedheart Tentative FM (+2.35), VF 45 RPM Clear Vinyl (+9.20), all retained their earlier headline. TkBckCrCsh batch timed out before completion; other references were not rerun.

## Tests and limits
50 targeted tests passed, including six new tests (dual origins, controls, deductions, exact score reconciliation, chart and saved snapshot, UI placement). An additional legacy subset passed 20 tests and failed four, all four reproduced on v3.6.0. An old theme assertion was also seen failing because it expects the obsolete light theme; no theme changes made. Full test suite and live Streamlit deployment not tested; HTML markup and report validation tested, not browser screenshot. New weights require further diverse calibration. Install all matching update files. Keep prior counter_evidence.py and local_rotation.py.
