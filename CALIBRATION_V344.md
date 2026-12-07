# AudioCheQ v3.4.4 BETA — periodic click families

## Changes
- Fit local click grids directly from observed timestamps. Require at least 12 events, 8 seconds, 80% coverage, 70% consecutive pairs, RMS residual no greater than 4 ms, and maximum residual no greater than 10 ms. Permit up to two missing cycles. Do not bridge long gaps.
- Group measured related noise rates (including 2x, 3x and 6x); do not synthesize extra measured candidates or count them independently as recording stages.
- Display the measured repeat rate as an RPM equivalent, phase changes, missing cycles, and per-run musical onset overlap / sharp-impulse screening where waveforms are available. Do not infer a specific cassette roller or playback-speed correction from an ambiguous timing family.
- Separate the scoring view from the raw evidence. Independent non-timing origin clues remain eligible. Unrelated supported RPM fits remain eligible. Exceptionally stable percussion, a drum machine, mechanical transport, and digital interference may all produce this pattern.

## Submitted report — timestamp replay, not a waveform retest
93 distinct reported clicks, 361 screened noise bursts. Recovered 74 observed clicks in two runs:

| Start | End | Clicks | Missing cycles | Fitted interval | RMS residual |
|---|---|---:|---:|---:|---:|
| 00:34.670 | 01:05.668 | 31 | 1 | 0.999999 s | 0.875 ms |
| 01:38.888 | 02:24.888 | 43 | 4 | 1.000007 s | 1.459 ms |

Median period 1.000003 s; 59.99984 RPM equivalent. Phase shift 219.09 ms. Measured related rates: 29.99 RPM (standard noise), 60.14 RPM (surface noise), about 181.82 and 363.64 RPM (screened burst intervals). These are potentially related timing observations, not independent evidence of a physical mechanism. The original audio associated with this exact report was not established, so percussion cannot be excluded; the supplied fast-drumming transition near 01:06 follows the first run closely and may be musically relevant. Timing precision is limited by the reported timestamp resolution and the detector.

## Validation
Five new automated tests passed. A selected 29-test run had 24 passes and five failures, all five reproduced on unchanged v3.4.3 (legacy weighting or theme expectations). Both engine files match and compile, as do the modified modules. Real-file smoke test: David Essex – Rock On, Standard mode, graphs disabled, 8.07 seconds, possible Vinyl / Record. No comprehensive audio regression, live Streamlit rendering or original-song waveform verification was performed. New thresholds are heuristic and conservative; some genuinely mechanical clock-like patterns may require other evidence before receiving physical timing credit. No changes to the colour theme or non-timing origin measurements.
