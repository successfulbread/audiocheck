# AudioCheQ 3.5.7 BETA — origin confidence and competing hypotheses

## Changes

- A difference of 0.25 weighted points or less is effectively tied for weak, measured medium alternatives. A tape alternative requires two measured families including a timing/transport clue; generic hiss or bandwidth alone cannot qualify. Alternatives are shown with **or**, not as independent stages or confirmed RPM evidence. Strong verified findings retain priority.
- Likely origin support is assessed by category and evidence families. About 1.8 applied points can suffice for eligible corroborated physical findings, not a universal raw-score threshold. Tape can use distinct transport clues across families; vinyl retains validated motion or repeated irregular quiet crackle. FM can qualify as Likely from a persistent near-nominal pilot-like line and independently measured steep non-codec-compatible FM edge; weak residual/shifted/faint pilots and filtering alone remain tentative. AM still needs independent reception evidence; coherent persistent near-standard TV line can be Likely equipment interference, not proof of a TV broadcast. Digital production precision alone remains tentative as a carrier, and separate digital-compatible signal/path evidence can qualify a stronger digital finding.
- Individually grade simultaneous medium and broadcast/equipment findings. A weak additional stage no longer downgrades a stronger origin headline. Evidence indices remain heuristic and are constrained to their grade (Tentative below 36; Likely 36–64; Clear 65+). No detector threshold changes, rotation/hum algorithm changes, or new dependencies. Applied origin point weights remain unchanged.

## Audio retests (Standard, charts disabled)

| Recording | Result | Weighted evidence |
|---|---|---|
| TkBckCrCsh | Tentative Cassette / Tape or Digital source | Tape 0.67, digital 0.65, faint FM 0.50 |
| Blue Skies | Likely Cassette / Tape; Tentative FM radio | Tape 2.08, FM 4.50 |
| Old Memories | Tentative Digital source | Digital 0.65 |
| BBC direct FM reference (nma2006-07-06_bbc_bdcast_t10.flac) | Clear FM radio | FM 14.40 |
| VF single | Clear Vinyl / Record | Vinyl 9.20 |
| Philco LP | Clear Vinyl / Record | Vinyl 10.45 |

Six reference recordings were analyzed during implementation. TkBckCrCsh and Blue Skies were rerun with the final engine and the result/weighting HTML rendered after final refinements. The other four were run before the last policy/UI refinements; their reported classifications are from those runs. Actual labels are not used as classifier inputs.

## Validation

52 passed, 4 failed, 1 skipped in the targeted suite, including 7 new passing regression tests. The same four failing legacy tests are reproduced on the unchanged v3.5.6 baseline (45 passed, 4 failed, 1 skipped). They concern an obsolete light-theme assertion, old combined-origin expectations, generic interruption and TV selection, and an old AM+vinyl expectation. The existing TV confidence-index assertion has been updated to reflect the intended Likely equipment grade rather than a Clear-tier index. Startup compatibility tested, app and engine both 3.5.7 BETA. Analyzer mirror identical. Deep mode and live Streamlit deployment not tested. Evidence weights are heuristic and the small reference set does not establish a real-world false-positive rate.
