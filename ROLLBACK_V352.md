# v3.5.2 BETA - deployment

Upload the update ZIP contents to the existing repository root, replacing app.py, README.md and requirements.txt. Reboot Streamlit. No new folders needed. The app shows 3.5.2 BETA; its unchanged engine reports 3.4.6 BETA intentionally.

To remove inactive experimental files from an existing repository, delete these paths manually (ZIP overlays cannot delete files):

- wzs_import.py
- wzs_browser.py
- wzs_download.py
- wzs_browser_component/ (entire directory)
- tests/test_wzs_import.py
- tests/test_wzs_browser.py
- tests/test_wzs_browser.js
- tests/test_wzs_download.py

Historical calibration notes may remain. Do not delete mobile_uploader/, report_store.py, analyzer.py or audiocheq_engine_v270.py. The older archive_source.py module is retained for historical tests but is no longer imported by the app. Optional source URLs in shared reports are hyperlinks only. No external audio fetch or source extraction is exposed.

The full ZIP is a clean upload-only tree. It does not delete old files already in GitHub. Existing report storage behavior is unchanged; temporary links may expire on reboot as before.

Validation: app and both engine files compile. 39 targeted tests passed; six failures reproduced on the unmodified v3.4.6 baseline (older mobile/upload mocks and cassette scoring expectations). No live Streamlit test; Streamlit is not installed in this runtime. All root Python modules except app.py match v3.5.1 byte-for-byte.
