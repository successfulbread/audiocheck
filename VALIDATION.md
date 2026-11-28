# AudioCheQ v2.7.4 validation

- Python compilation: passed for app.py and mobile_upload.py.
- 36 targeted pytest tests passed: mobile round trip and invalid payload rejection, simulated mobile app success/rejection/busy/decoder failure/reset, standard upload lifecycle, native upload UI, engine startup and memory lifecycle.
- Chromium mobile viewport (390 x 844) using an iframe and simulated Streamlit parent: handshake, unfiltered file selection, unsupported-extension rejection, local filename display, explicit upload, and exact JSON/base64 byte round trip passed. This is not an Android-device or live Streamlit deployment test.
- Compared engine, analyzer, analog evidence, origin fusion, forensics, spectrograms, observations, evidence UI, native validation and requirements against the v2.7.3 full ZIP: byte-for-byte unchanged.
- Full regression suite not rerun. Streamlit is not installed in the local test environment; live Streamlit Cloud and Android Chrome/Firefox remain unverified. HTTP navigation by the browser test harness was blocked, so the successful frontend test used a simulated parent iframe instead of a live server.
