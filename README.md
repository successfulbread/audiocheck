# AudioCheQ v2.7.4 — Mobile upload compatibility

This is a web interface update for the v2.7.3 engine. All analysis modules, detection thresholds, evidence, graphs and prior native validation are unchanged.

## Install the mobile update

Extract the update ZIP. Replace `app.py` at the repository root, add `mobile_upload.py`, and create the folder `mobile_uploader` containing `index.html`. Preserve that folder structure. The README and VALIDATION files are optional documentation. Commit the changes and reboot Streamlit. The header should say v2.7.4; fresh reports should still say engine 2.7.3 (intentional). If upgrading from an older release, use the full ZIP instead.

## Android / mobile browsers

On the Upload audio tab, select **Mobile compatibility upload**. Choose a file (preferably stored in Downloads). The compatibility picker shows its filename locally before sending anything. Press **Upload & analyze** inside that picker. It reads the file in the browser, sends a bounded JSON component value to Streamlit rather than using the native file-upload HTTP endpoint, then starts the same analysis after validation. The normal native uploader remains available, with the browser extension filter removed but the existing server checks retained. Mobile mode supports up to 12 MiB; standard mode supports 100 MiB. Both retain the 5-minute limit. No new dependencies or external upload services are needed.

The picker has separate statuses for file selection, local file reading and awaiting server confirmation. The server shows a confirmation when it receives a valid file. If no confirmation appears, wait for an active analysis to complete, or use Reset mobile upload and retry. The alternative still uses Streamlit's session WebSocket. It is not a fix for all connection failures; actual Android Chrome/Firefox and Community Cloud testing is required. The compatibility transport temporarily holds encoded bytes in Streamlit widget state until the widget key is reset. The file is written in bounded blocks to a temporary directory that is removed after analysis. No audio payload is put in the report. The server checks filename, extension, size, base64 integrity and format signature, followed by existing decoder/duration checks; these checks do not make untrusted media inherently safe.


---

## Existing v2.7.3 analysis features


- One combined Analog wear, tape & disc measurements card: surface clicks/crackle, quiet-band hiss and variation, wow/flutter by modulation band, whole-signal interruptions, treble-only dropouts, changing stereo-delay/azimuth candidates, rumble and faint-copy similarity screening. Open **Why?** to see actual measurements and time locations.
- Actual matched RPM click times, unmatched click candidates, channel, fitted period and fit error. All timestamps are relative to the uploaded file.
- Tape-like evidence contributes directly to source scoring. Credible alignment evidence prevents weakly corroborated vinyl signatures from winning over tape. Strong independent disc clues can still win; the report notes possible mixed transfer chains. Origin and analog cards show the exact same weighted scores and individual contributions.
- More numerical observations throughout the existing cards, including measured frequencies, harmonic observations, notch depth, candidate prominence, range/cutoff and pitch data. No new source categories or hosting dependencies.
- Preserves bounded excerpt-based processing and releases temporary upload/plot files. Audio itself is not retained in the report.

## Interpretation limits

A recording may pass through several media. Delay is compatible with tape-head azimuth, not a physical head measurement; mixing and digital processing can imitate it. Wow/flutter needs a reliable technical tone; faster modulation requires a sufficiently high and prominent reference. These are unweighted estimates, not calibrated industry wow/flutter measurements. A lack of a usable reference is reported as not measurable. A faint-copy similarity screen only compares content present in sampled excerpts; it cannot verify unknown audio from the opposite side of a cassette. Echo candidates are not scored as decisive medium evidence. All scores are heuristic evidence weights, not statistical probabilities. Results cover selected excerpts rather than every second of longer recordings.

## Additional existing limitations

- Source-origin percentages are **not calibrated statistical probabilities**. Multiple formats can appear along one recording chain. Hiss or lost treble may result from a later copy rather than an original cassette or broadcast.
- The historical 10 kHz dip is **not unique to NDR**. 50/60 Hz hum and 15,625/15,734 Hz scan lines do not by themselves identify a country or a television broadcast.
- Detecting wow/flutter requires a trustworthy pitch reference. Without a quiet passage, hiss measurement is often unavailable rather than truly negative. Spectral cutoffs caused by MP3 compression are not broadcast evidence.
- Raw broadcast RDS decoding requires the optional redsea executable and a suitable high-rate FM multiplex capture; ordinary music files generally cannot preserve 57 kHz RDS.
- Streamlit Cloud / optional redsea compilation have not been tested live in this environment.

## Running locally

Install FFmpeg and the Linux requirements in `packages.txt`, then `pip install -r requirements.txt` and `streamlit run app.py`. Run `PYTHONPATH=. pytest -q tests/` for the regression suite. The user's audio is used only for local verification and is **not bundled**.
