# AudioCheQ v3.2.4 BETA - source review

## Scope
Reviewed the v3.2.3 source used by the Streamlit app: excerpt decoding and consolidation, full-file fingerprints, click/rotation recovery and rhythm screening, analogue measurements, codec/broadcast gating, tuning/speed references, evidence aggregation, display and shared report compatibility. Retained the existing dependencies and upload policy. This is a targeted implementation review, not a formal security audit or a scientific validation study.

## Findings and changes

| Issue | Resolution |
|---|---|
| A single winning score can obscure a compatible recording stage | Independent category eligibility; show every eligible category and retain weaker measurements in the score table. |
| Scan-frequency evidence confused with recording origin | TV-related scan signal belongs to electrical/equipment interference. TV broadcast remains possible but unproven. Hum is descriptive and may help speed estimation; it earns no origin points. |
| Stored format / broadcast treated as an opposing digital original | Storage is a separate category; positive digital-origin findings require multiple measured families. FM/TV alone is not a digital-origin penalty. Strong analogue measurements still weaken an exclusively digital interpretation. |
| Uncorroborated narrow bandwidth is not tape evidence | At most 0.5 applied points for a measured steep restricted edge with separate transport evidence, subject to the codec and Nyquist limits. |
| Out-of-band notch or ultra-faint unqualified pilot | Preserve measured values but withhold FM points. Strong pilot/RDS rules remain. |
| Only the leading noise repetition survived | Preserve actual measured, screened harmonic alternatives. Do not invent a harmonic based on multiplication. Cap their contribution within the existing mechanical family. |
| Dense-click pair counts and musical rhythm can produce false record-speed references | Existing density-adjusted fitting retained; separate gate uses nonoverlapping intervals or a strong single physically impulsive fit. Unvalidated timing cannot supply record-origin or playback-speed evidence. Noise repetition remains a separate weak clue. |
| Hiss band can be above the usable programme band | Adapt the noise floor measurement to the local spectral reach and native Nyquist, show the measured band, exclude adaptive readings from fixed-band digital floor tests. |
| Weaker crackle verdict can hide more credible granular evidence | Evaluate corroborated granular and upper-band quiet noise before weak early returns. |
| Numeric confidence can be mistaken for probability | Display weighted points and categorical evidence strength, not percentages; retain legacy numeric fields for compatibility. |

## Scoring policy
The pre-existing 12-point ordinary positive budget is retained for each hypothesis. Correlated measurements are grouped into mechanical, transport/pitch, surface/quiet noise, response, broadcast and channel families. Missing tests do not redistribute unused weight. The FM fingerprint family may reach 20 points for specific pilot/RDS evidence; this is an explicit specificity exception, not a larger number of tests. A strong scan-frequency clue gives 9 points to TV-related equipment. The independent category gates determine what can actually appear in the path assessment; raw ordering of scores alone does not determine the path. Negative adjustments are retained. The displayed totals reconcile to the individual applied contributions and family nets.

The narrow-band tape clue is capped at 0.5 applied points. A measured nonstandard harmonic alternative can earn 0.5 or 0.65 points, only in the absence of stronger record evidence or a matching rhythmic subdivision; duplicate alternatives are not added together. Generic interruptions alone and shared hiss do not establish a second physical medium. Distinct evidence is required for a combined vinyl/tape path. These thresholds are heuristics, not empirically fitted likelihood ratios.

## Efficiency and structure
- Share the exact rolling median between detectors. A sorted sliding window replaces repeated neighborhood sorting for finite, odd-width input; fallback to SciPy preserves edge cases. A local microbenchmark (three 50,000-sample arrays) measured approximately 0.19 s versus 0.05 s with identical outputs. This is a primitive-level speedup, not a claim of 3.5x faster overall analysis.
- Calculate local bandwidth before the hiss measurement and reuse it. Reuse the consolidated musical tempo for mechanical screening; avoid the redundant speed-estimation pass. Reconstruct reasons and totals from one applied-contribution ledger rather than maintaining parallel score accumulators.
- Keep measurement, evidence policy, evidence rendering, and storage separately testable. The original large engine modules are still duplicated for compatibility; both are byte-identical. A larger split of the engine and legacy scoring helper is deferred to avoid a risky rewrite during calibration. The full-recording scan remains the main cost, followed by excerpt-level spectral and crackle analyses. Further optimization should use profiling and equivalence tests rather than lowering detection quality.

## Remaining limitations
- Some earlier assertions explicitly encode retired scoring rules. Compare the complete test run against the unchanged v3.2.3 baseline rather than claiming that the whole suite is green. Baseline failures are not all diagnosed individually and may include genuine defects.
- Available recordings are a small, user-labelled corpus with potentially multiple historic copying stages. No independent corpus of labelled clean digital, AM, FM and cassette recordings has been established. Exact RPM remains unconfirmed for several supplied records. The CIA radio recording has no qualifying FM pilot or RDS; its radio history remains undetermined even though the user reports it.
- Independent intervals are a conservative screening gate, not a blinded statistical validation. Future work: held-out phase prediction, density-matched randomization, a labelled multi-medium corpus, and calibrated operating thresholds. A noise harmonic can reflect multiple defects or earlier transfers and does not prove tape.
- Narrow-band audio with no usable quiet sections can remain unmeasurable. A television scan line cannot separate nearby CRT pickup from a broadcast source. A codec-compatible edge is not proof of a specific encoder filter.
- Deployment and the actual mobile browser have not been tested here; the existing five-minute limit remains in the shipped engine. The longer Relativity file was analyzed using a temporary local duration override, not a release change.
- No uploaded audio is distributed in the packages. Existing saved public snapshots remain immutable; reanalyze and save again for new findings.
