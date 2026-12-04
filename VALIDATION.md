# Validation — v3.1.1

## Summary
- Added a presentation-only cassette mechanism illustration for qualifying non-standard cassette-like RPM results.
- No analysis, weighting or scoring logic was changed.

## Checks performed
- Added targeted tests for:
  - roller-style non-standard RPM producing a tentative cassette roller graphic; and
  - spool-style non-standard RPM producing a tentative cassette spool graphic with the tape-position caution.
- Existing report sanitization remains compatible because the new markup uses only allowed tags and class attributes.

# v3.1.2 validation
34 targeted tests passed, including main-card placement and saved-report round trip. Live Streamlit rendering not verified; full suite not run.

# v3.1.3 validation
16 targeted tests passed, including the public result_sections snapshot round trip and roller/spool calculation. Live deployment and full historical suite not tested.

# v3.1.4 validation
17 targeted tests passed, including PNG decoding for four mechanism classes, public snapshot round trip, main card placement and report safety. Python compilation passed; engine copies match. Live hosted rendering not verified.
