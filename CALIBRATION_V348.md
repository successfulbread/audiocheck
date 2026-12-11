# v3.4.8 BETA - WatZatSong URL compatibility

The supplied real page HTML for sample 38262 contains a playback sample URL under `/cloud/media/samples/` with a 32-hex-character MP3 filename and a bare numeric query string. v3.4.7 only accepted `/uploads/samples/` and rejected all query strings.

Updated validation accepts the observed cloud path with or without a bare numeric query of 1-15 digits; the exact query is preserved. Existing HTTPS host allowlist, redirect validation, size/time limits, authorization prompt, rate limit and stop-on-403 behavior remain. No detection-engine changes. No arbitrary query parameters, external hosts or access-control bypasses.

Validation: 35 importer tests passed, including the exact supplied URL and player HTML, query preservation, negative cases, and stopping on HTTP 403. Both modified Python modules compiled. Live retrieval is not verified; the previous HTTP 403 was on a page request, not this media endpoint. Streamlit deployment is not tested.
