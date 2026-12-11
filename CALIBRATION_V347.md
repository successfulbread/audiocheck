# v3.4.7 BETA validation

- Unchanged v3.4.6 analyzer and engine, app version raised to v3.4.7. Standard and Deep selections passed through to the bytes API. The regular mobile upload path, dark styling and saved report route are retained.
- 25 targeted tests passed: 22 importer tests (including original 20, analysis handoff and failure isolation) and 3 v3.4.6 confidence/notch tests.
- Real analyzer integration using a simulated retrieval of an 18-second MP3 fixture (32 kHz, 96 kbps, excerpt of an existing test recording). The fixture was encoded solely for this local test, not by the importer. Real engine returned 23 rows, six chart groups and four source warnings; native rate and SHA-256 matched. Standard mode completed in about five seconds. Deep mode routing was tested with a mock analyzer, not a real Deep run.
- Live request to https://www.watzatsong.com/en/name-that-tune/36112.html failed with ConnectionError before an HTTP status. No successful live download or deployed Streamlit rendering verified. Streamlit not installed in local Python environment. No bypass attempted. Test on the actual hosted app and use HTTP diagnostics to assess feasibility.
- Imported reports retain original v3.4.6 scoring; site-specific limitations are annotations, not adjusted evidence scores. A served file is not guaranteed to equal the original upload.
