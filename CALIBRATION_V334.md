# v3.3.4 BETA — discrimination and validation

## Changes
- Preserve bandwidth-only FM points and descriptions; withhold the broadcast headline without an independent qualifying pilot, RDS, pilot suppression notch, or reception signature. Shallow 10 kHz dips do not establish FM. Strong pilots retain priority. This intentionally reduces sensitivity on FM transfers without surviving signatures.
- Reduce uncorroborated crackle weights and require independent record evidence before promoting a vinyl finding. Credit near-standard, repeated noise rotation only with a separate crackle observation, measured second-turn recurrence and limited correlation with music. Keep noise-only rotation separate from a validated click-based absolute speed reference.
- Cap nonstandard noise timing at a weak clue when transport measurements do not independently corroborate it. A single weak treble loss is not enough to resolve conflicting nonstandard timing and generic hiss.
- Suppress record RPM headlines and speed references for click patterns that fail physical validation and fit measured musical subdivisions with high rhythm score, little concentrated impulse energy and no quiet-passage support. Retain actual detected transients in detailed results. No special file names or labels enter classification.
- Short recordings can earn limited sequenced-production evidence from at least 14 measured attacks, a populated grid, and <=7 ms timing jitter. The digital headline still requires independent evidence, such as stable musical spectral lines. Neither precise music nor digital storage alone identifies the carrier.
- Deep mode reuses the exact standard excerpts, then adds disjoint spans, capped at 100 seconds of detailed audio; the independent full-file scan is retained. Preserve a strong standard click result when deeper consolidation would otherwise lose it and report standard texture evidence as a cross-check. Competing texture rates are marked ambiguous; repeated use of the same excerpt never adds independent evidence. Deep results can legitimately change with added or conflicting information.
- Add diagnostic-only 5–15 Hz subsonic L−R / L+R power comparison, relative to 80–300 Hz bass and absolute level, with frame counts. A vertical groove/tonearm movement may be stronger in the difference channel. Other mechanical noise, stereo processing and vibration can mimic it; mono/dual mono is not measurable. The test is deliberately unweighted.

## Verification
39 targeted tests passed after updating two historical expectations that explicitly contradicted the new headline rules. The six new tests cover ambiguous FM cutoffs and confirmed pilot evidence, crackle-only weighting, corroborated rotation, disjoint sampling, short rhythm and stereo subsonic differential versus common-mode and mono controls. All seven modified runtime modules compile and the two engine files match byte-for-byte. The full historical test suite and live Streamlit deployment were not tested. A longer final deep batch timed out; the six latest validation files were completed in the final build (the last separately), and the two strong record controls were completed in the preceding revised build. Standard-mode results below are from the revised scoring run before the final deep-display/mono-report refinements. Local tests used a relaxed duration limit for long reference recordings only; deployment upload policy remains unchanged.

| New reference | Standard | Deep (final) |
|---|---|---|
| Mississippi Blues (cassette) | Undetermined | Undetermined |
| Audio-Tape-1 (cassette) | Undetermined | Undetermined |
| American Dharma (presumed digital) | Undetermined | Undetermined |
| Generated 10 s FLAC | Tentative digital | Tentative digital |
| Have a Cigar (record) | Possible record, 33.04 RPM noise timing | Possible record, 33.04 RPM noise timing |
| Ode to Billy Joe (record) | Undetermined | Undetermined |

All six are development/retest examples, not independent held-out validation after adjustment. Four unsupported FM headline results were removed. This is a precision/sensitivity trade-off: Check It Out, CFNY and CHFI retain FM-compatible bandwidth points, but no longer identify FM in the headline. CKFM still has insufficient broadcast evidence. CFNY and CKFM may show tentative tape; that stage is unverified. KFDI still identifies AM, Freak City Rappin' and Cassette-Tape-Before identify tape, original digital piano identifies digital, and Vinyl-Before and Local-Before retain strong nominal record rotation in the revised standard run. Strong record controls retained their fits in the preceding revised deep run. The revised source rules do not resolve clean tape, the presumed digital studio example, or the clean vinyl example. The subsonic difference test passed controlled cases but did not produce a qualifying candidate in the nine inspected opening excerpts; do not raise its weight without additional validation.

## Missing measurements and validation
- Paired known direct transfers of identical material from cassette (with and without Dolby, different deck alignment) and vinyl, plus a digital master: control for music and separate physical transfer effects from content. Prefer lossless, unprocessed samples and include lead-in/out.
- Real FM stereo captures retaining pilot, weak-signal captures, same content recorded mono, and direct MP3 controls at matching encoder settings. A pilot removed by filtering cannot be reconstructed from the file. Add validated reception measurements rather than give bandwidth extra points.
- Mono tape: shared pitch motion across separately tracked musical partials and background-noise modulation remain promising, but must be validated against instrumental vibrato, digital effects and deliberately equalized records. A clean tape can have little detectable distortion.
- Test stereo groove subsonic difference across different turntables, tape transports and synthesized stereo bass. Assess record impulse shape, onset association and actual matched second turns separately from tempo. Include known off-speed transfers, scratched discs and rhythmic digital originals.
- A balanced, reserved validation set (never used to set weights) with counts of correct stage, incorrect extra stage, missed stage and unknown; do not collapse multi-stage evidence into a single label. Measure latency with charts and mobile deployment before removing BETA. These are heuristic evidence weights, not calibrated probabilities.

No source audio is bundled.
