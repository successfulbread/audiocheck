# AudioCheQ v3.7.2 BETA — Origins disclosure layout

Presentation-only release based on v3.7.1. No changes to audio algorithms, scoring weights, analysis coverage, upload limits, or RDS decoding. Both engine copies changed only in their release version strings to satisfy the existing version gate; all other non-UI Python modules are byte-identical.

- Remove the two explanatory captions immediately above the upload controls. Upload error messages still state the limits.
- Keep the Origins outcome indicators, confidence, headline and score chart visible when Why? is closed. Move the spectrogram, its existing measured caption, frequency interpretation and frequency reference guide to the top of Why?, without additional disclosure.
- Group detailed evidence by applied result (positive, contrary, zero-point), and allow individual tests to expand independently. Each collapsed test label displays its net applied score per source. Shared clues remain in one group, not duplicated by source. Complete score accounting and additional signal checks have their own disclosures. Existing test measurements and explanations remain available. New saved reports use the same markup as live results; previously published snapshots remain as originally saved.

## Verification
- 53 passed, 4 failed in the selected 57-test suite. All four failures reproduce in unmodified v3.7.1: two old tape scoring assertions in test_v307_report_and_tape, one old FM score assertion in test_v306_rhythm_origin_order, and one obsolete multiple-selected-indicator assertion in test_v338_origins_ui. No new failures. Existing layout assertion in test_v371_report_ui updated for the requested move. Two new layout tests passed.
- Actual chart-enabled Homme Tout Petit recording rendered and saved/reloaded with all 13 readable tags; snapshot validated using unchanged report validator. New Origins disclosure and nested tests opened and closed correctly in static Chromium checks at 390 and 1100 pixels, without horizontal page overflow. No live Streamlit server test.
- Python compilation and matching engine-version-only diff checked. No new application dependencies. New layout tests use BeautifulSoup (test environment only).
