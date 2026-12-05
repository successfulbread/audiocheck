# v3.2.0 — musical characteristics and lightweight signal measurements

- New Musical characteristics group: estimated BPM, local tempo stability and measured beat-grid timing scatter; tentative interpretation of steady timing, not a drum-machine identification.
- BPM is compared with measured RPM candidates at common beat ratios. No timing relationship alone changes origin points.
- Musical key estimated from tonal pitch classes, with alternative key and cross-excerpt support. Tuning uses the existing semitone-grid estimate and displays the equivalent A reference in Hz.
- Additional signal checks show near-full-scale sample percentage, exact decoded silence in 20 ms frames, and bass side/mid ratio (40–150 Hz) when stereo is available.
- All additions are descriptive, appear in new shared reports, use existing sampled audio, and add no package dependencies. Sparse attacks or unclear tonal content can remain unmeasurable. Update from v3.1.9 by replacing the four runtime files, including the new musical_features.py module.

# v3.1.9 — sensitive FM pilot detection

Matching strong and weaker 19 kHz detections now corroborate one another. Persistent near-standard lines no longer face an extra -90 dB relative-level cutoff for high certainty. Isolated low-level residuals can earn limited points, including a sufficiently persistent single excerpt; ultra-faint traces remain visible but unscored. The pilot plot selects a matching excerpt and targets the measured frequency, and the main card shows residual level and stable-frame counts when available. Existing saved reports are snapshots; reanalyze and republish.

# v3.1.1 — tentative cassette mechanism graphic

This update adds a small **fun, clearly tentative cassette graphic** to the Mechanical repetition section when a non-standard RPM result is treated as possible cassette transport noise.

## What changed
- For **non-standard RPM** results that qualify as **possible cassette mechanism** evidence, the report now shows a small cassette illustration.
- **Roller-like** rates (for example roughly 60–110 RPM) highlight the **pinch-roller / capstan area** and show an approximate equivalent diameter.
- **Spool-like** rates (for example roughly 18–45 RPM) highlight the **reel / spool area** and show an approximate effective spool diameter.
- The wording is explicitly **tentative** and states that the graphic is a **fun visual aid only**.
- For spool-like rates, the report now states that **tape position cannot be determined reliably from a single RPM reading**.

## Notes
- This is a **presentation-layer feature** only. It does **not** change the underlying scoring or origin logic.
- Saved/public report compatibility is preserved because the illustration uses the existing safe HTML/CSS reporting path.

# v3.1.2
Main RPM card now shows the tentative cassette diagram, scaled candidate tape-pack diameter, roller/capstan highlight, and available drift, pitch and treble-loss evidence. No scoring change.

# v3.1.3
Concise actual-figure diameter calculation beneath the cassette diagram; verified public report serialization. No scoring changes.

# v3.1.4
Cassette diagrams now use embedded PNG images in live and shared reports, avoiding reliance on SVG rendering. Publish a new report after updating. No scoring changes.

# v3.1.5 — balanced origin evidence
- Conventional AM requires mono or near-mono channels; distinct stereo with AM-like bandwidth earns a -3 point channel conflict. An isolated low-frequency ID-like tone is insufficient to establish AM stereo.
- Weak persistent near-19 kHz lines now have a more sensitive detection tier. Qualified weak pilot evidence earns 1.5–2.5 FM points; strong pilot and validated RDS remain higher weight. No pilot is required for the existing steep FM-compatible bandwidth points.
- Qualifying nonstandard cassette-compatible noise receives 1.5 points (texture) or 2.5 (matched bursts). Competing measurements earn 0.5–1 when otherwise qualified; simple ratios reduce credit. Mechanical tape evidence is capped at 5 points. Known rhythm and clear disc crackle still restrict scoring.
- Cassette diagrams are independent of scoring and depict a plausible nonstandard noise candidate even with a competing RPM fit or weak evidence, using an embedded PNG in main and saved results. Existing saved reports do not change automatically.
- All weights are heuristic; actual accuracy needs a labeled reference corpus.

# v3.1.6 — evidence-family budgets
- Rank from seven explicitly classified evidence families, not the sum of unconstrained individual tests. Six positive evidence families plus consistency adjustments. Each origin has 12 ordinary positive points allocated according to relevance. These are ceilings, not expected scores, and unused capacity is never reassigned. Strong verified FM technical signals can use a larger broadcast fingerprint budget (20 in that family); a strong TV scan tone is limited to 9 points because equipment interference is also possible.
- Individual raw detector weights are retained for explanation; selected raw ranges are rescaled to maintain certainty distinctions and related positives are capped per source/family. Existing limited corroboration bonuses remain within the corresponding family cap. Negative evidence is not normalized away. Evidence totals and confidence use the applied family weights. No points for missing tests or storage codec alone.
- Digital has a 12-point budget: frequency response 4, measured quiet noise 4, pitch stability 2, channel behaviour 2. A single qualifying clue earns quarter credit; full weights require independent corroboration including programme-like high frequencies or measured low quiet-band noise. Digital findings are retained in the presence of other source evidence; explicit deductions account for strong conflicting disc, tape or broadcast signatures. Digital origin is not established by digital storage.
- Main origin card lists all six signed totals; Why includes each family’s applied points / budget, raw versus applied weights and negative deductions. Public snapshots use the same rendering path. Cassette graphics, RPM detection and weak-pilot detection remain unchanged. Previously saved reports are not recalculated.
- These are heuristic weights, not calibrated probabilities. Equal ceilings address detector-count imbalance but do not guarantee equal accuracy or equal positive evidence on every recording.

# v3.1.7 - fractional clues and concise results
- Retain weak measured evidence at fractional weights across record, tape, broadcast and digital families. Examples: weak nonstandard RPM 0.3-0.5 points; weak FM-compatible edge 0.25-0.75; weak stable pilot 0.75; digital near-misses 0.35-0.65. Family scaling and caps still apply. Strong results are unchanged by the weak tier; quality failures, absent measurements, random rhythm and unvalidated RDS are not rewarded. An isolated very small clue may leave origin undetermined.
- Preserve near-miss notch measurements and weak 8-12 dB treble-loss events separately from confirmed events. Weak evidence is not promoted to a playback-speed reference. The ordinary 12-point family budgets and strong FM exception are unchanged.
- Origin test sections show measurements first, then a short interpretation, finding and applied score. Remove long generic test introductions and the frequency guide. Individual cards use concise interpretations and actual associated scores. Live and newly shared reports use the same rendering path.
- Existing tests that intentionally expected zero for qualifying weak evidence have revised expectations. Scoring remains heuristic; increased sensitivity can increase false positives. Previously saved snapshots are not recalculated.

# v3.1.8 — consolidated frequency results and compatible origins
- Restored the frequency interpretation guide. All measured bandwidth, excerpt, filter-step, temporal, upper-band and speed-adjusted readings are in one results table.
- Compatible secondary recording/broadcast stages can appear tentatively at 1.5 net points (previously 2.5), with meaningful supporting evidence. Digital-compatible and broadcast stages can coexist; digital storage alone does not qualify, and digital requires measured clues from at least two families.
- Detected encoder/software is displayed in the main digital file history card; public reports retain the existing metadata privacy policy.
- Evidence weights, family budgets, cassette images and report storage are unchanged.
