# AudioCheQ 3.8.0 BETA — results layout and physical-first playback speed

Install the complete update over 3.7.9, or use the full package. Restart Streamlit and reanalyse the audio. Previously published reports are frozen snapshots and retain their original results/layout. No dependency changes.

## Results layout

Origins appears first, followed conditionally by **Vinyl / acetate tests (BETA)**, then Mechanical repetition, Electrical fingerprints, Broadcast fingerprints, Playback speed, Musical characteristics, Stereo characteristics, Other findings, Digital file history, and complete file details/tags/diagnostics.

- The material section appears only for a selected disc origin or explicit tentative disc alternative, not a minor positive background score. A tentative lacquer or pressed-vinyl resemblance and its explanation remain visible. Expand measurements to see actual RPM (if suitable), midrange/treble loudness changes, cross-section stability, flatness, correlation, and the existing calibrated thresholds. The original material decision gates and thresholds are unchanged; a tentative record alternative cannot establish its material. The prior test is explicitly marked BETA and cannot prove acetate, vinyl or shellac. The spectrogram and frequency guide remain first inside Origins → Why?.
- Other findings combines level, exact decoded silence, bass stereo balance, unidentified tones/dips and low-frequency lines. Each reading is described in ordinary language, with an explicit unavailable state. The spectral fold preserves measured frequency, channel, frame persistence, prominence/depth, level and span. These are descriptive checks, not origin points.
- Both live and newly saved public reports use the same section builder. All file tags and existing diagnostics are preserved.

## Playback speed

FM pilot, selected qualified electrical hum, qualifying TV scan-frequency references and validated record timing retain their existing physical evidence weights. Musical tuning is removed entirely from physical cluster selection, numerical correction, and confidence. It is a tentative fallback only if no qualifying physical reference can be used. If a physical reference exists, the tuning offset remains visible as a comparison with zero applied weight, whether consistent or different. A display-only RPM guess is not a qualified reference. Conflicting independent physical references are kept separate and reduce confidence. Unverified shifted frequency lines still require independent corroboration.

A strong, selected stereo-rumble repetition can replace tuning when a disc is independently supported at likely/clear strength and nominal speed is plausible. This stays tentative because nominal speed is conditional. If an established physical estimate exists, stereo rumble is comparison-only to avoid double-counting the same rotation. A disagreement reduces confidence but does not average the two estimates. Unconfirmed rumble, cassette roller dimensions and wow/flutter alone do not establish absolute speed. An electrical or broadcast tone could have entered later in the copy chain.

## Validation performed

- 14 focused standard-library regression tests passed, including FM, hum, mechanical timing, disagreement, tuning-only fallback, conditional shifted reference, rumble, tentative material gate, HTML safety, mobile-friendly grouped readings and serialized saved-report round trips.
- 17 selected existing speed, motion and material tests passed directly using their actual assertions. Several historical test expectations were updated to reflect the intentionally changed tuning policy and material section placement.
- Replayed 149 stored reference profiles using their measured reference lists, click fits and tuning offsets (rather than decoding each file again). 38 selected physical references, 88 selected tuning-only fallback, 23 had no estimate. In 24 profiles tuning previously voted in a physical cluster. 25 reference selections and 23 numerical speed estimates changed. For all 38 physical estimates, replaying with tuning removed entirely produced the same selected references, numeric correction and certainty. These are verification counts, not measured speed accuracy on a new ground-truth corpus.
- Python compilation and both ZIP contents verified. Full end-to-end Streamlit and complete pytest suite were not run in this workspace: Streamlit, pytest, and mutagen were unavailable and dependency installation timed out. HTML section generation and public report serialization were exercised without a live server; visual browser rendering was unavailable.

Origin fusion rule weights, RPM detection, material classification thresholds and other decoding algorithms intentionally remain unchanged. Speed is used for certain downstream spectral checks, so a changed physical estimate may indirectly affect origin findings on a new analysis; a full origin recalibration was not performed.
