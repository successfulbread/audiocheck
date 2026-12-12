# AudioCheQ 3.6.0 BETA — balanced counter-evidence

## Policy
- Missing measurements remain neutral. No penalty from missing clicks, pilot, flutter or hum; file codec and exact silence are not proof of a digital original.
- Full-band quiet-tail screen uses the louder channel, 100 ms RMS frames, at least 0.6 s at -75 to -105 dBFS and at least 50 dB below the active level, with gradual entry and no hard mute. Requires separate excerpts with nonoverlapping qualifying tails. Weak deduction of 0.5 per analogue hypothesis (0.75 when technical stability and qualifying wide programme also exist). No quiet-tail deduction for a medium with independent physical support. This is measured quiet signal level, not a definitive noise-floor or dynamic-range specification. Noise reduction and restoration remain alternative explanations.
- Confirmed disc rotation without independent tape evidence: up to -1 tape. Repeated variable tape-head timing plus corroborating transport effects: up to -1.5 vinyl without independent disc support. All soft analogue deductions together are limited to 40% of applied positive points (after family budgets), maximum 2 points; a category with no support can become negative.
- Digital source is interpreted as a direct digital-only path. One maximum deduction, not an additive stack: validated disc rotation or corroborated tape transport -4, verified FM with compatible filtering or decoded RDS -3, corroborated technical wow -3, disc-like crackle or variable tape-compatible timing -2. Earlier digital production and later digitization remain possible. Positive production evidence is retained separately.
- Conventional broadcast bandwidth contradictions retain -4/-6 FM and -6 AM for repeated evidence; one measured excerpt uses half those deductions. Distinct stereo deduction for conventional AM reduced from -3 to -1.5 (or -0.75 with a candidate AM stereo ID line; not confirmation). No new TV bandwidth exclusion because television standards and audio chains vary.
- Relaxed tentative routes: measured quiet irregular impulses with non-musical crackle; two clean digital-compatible families (wide programme and quiet-band energy) receive bounded weight without requiring precise musical production; repeatably steep AM-range filtering in lossless, non-codec-limited mono recordings can support a tentative AM-compatible lead, not confirmed reception. Near ties remain alternatives. Existing Likely/Clear index thresholds (36/65) and independent specific evidence gates retained. A final positive-evidence fallback is tentative only, not a forced best guess. Generic hiss alone does not qualify.
- Why shows supporting subtotal, deduction subtotal and net, plus all actual negative reasons. Main Origins layout, RPM and hum algorithms unchanged.

## Technical references
- https://www.law.cornell.edu/cfr/text/47/73.322 (FM stereo transmission standard; 19 kHz pilot and programme/subcarrier distinction).
- https://www.law.cornell.edu/cfr/text/47/73.44 (AM RF emission mask, not an absolute decoded-audio cutoff).
- https://www.iasa-web.org/tc04/magnetic-tapes-noise-reduction (Dolby/dbx and other noise-reduction techniques can mask inherent tape noise).
- https://www.iasa-web.org/tc03/9-improvements-transfer-technologies (secondary analogue information can be lost during transfer; technical pitch traces may contain wow/flutter information).
The numerical weights are heuristic starting values, not derived probabilities or standard specifications.

## Verification
45 targeted tests passed (including 8 new counter-evidence tests and amended AM stereo/version assertions). A broader 43-test legacy subset initially had 13 failures versus 12 on v3.5.9; the additional failure was the intentionally changed AM stereo deduction expectation. That expectation was revised and passed in the targeted run. The 12 baseline failures are not resolved. No full-suite or Deep mode/live deployment test.

Completed actual Standard analysis (charts off) before final minor wording/clean-tail adjustment: Roy Orbison (Tentative Vinyl 1.50), VF (Clear Vinyl 9.20; direct digital-only -4), Old Memories (Tentative Digital 0.65), Dedheart (Tentative FM 2.35), TkBckCrCsh (Tentative Tape 0.67 or Digital 0.65). All retained prior headline classifications, no nonfatal issues in these runs. The longer batch timed out before Philco and BBC completed; synthetic verified disc/FM controls pass. Not all five files were rerun after final changes.

## Limits
No new bit-exact repetition or acoustic room re-recording detector; neither is reliable contradictory medium evidence without further validation. Existing repeated-waveform checks remain production clues. Clean-tail detection is conservative and may miss legitimate quiet passages. Further calibration of the new negative rules on known clean vinyl, Dolby tape, AM stereo, and TV recordings is needed. No new dependencies. Install all update files including counter_evidence.py.
