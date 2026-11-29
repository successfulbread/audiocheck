# AudioCheQ v2.7.6 — Broadcast reference priority

## Installation

For an existing v2.7.5 installation, extract the update ZIP and replace the four included Python files in the repository root. Commit and reboot Streamlit. The header and fresh analysis engine should both report v2.7.6. The mobile uploader folder does not need to be replaced. If upgrading from an older version, use the complete package. No new dependencies are required.

## Uploading

The compatibility file picker is now the sole upload interface on desktop and mobile. The old standard Streamlit uploader and Archive.org link input were removed from the web interface. Select a file, then press Upload & analyze. The existing 12 MiB transfer limit and five-minute duration limit remain. Compress a larger recording to a supported format or select a shorter excerpt. Reset upload / clear results clears the selected file and report. Uploads are validated, staged on disk temporarily, decoded in bounded excerpts and removed after analysis. The transfer still relies on Streamlit's session connection; it is not a guarantee against every Android or connection failure.

## Recording origins

- Reliable FM pilots now contribute 18 points rather than 9, with a qualifying FM-compatible cutoff. Possible pilots contribute 9 rather than 5; tentative pilots remain at 2.3. Decoded RDS contributes 20 rather than 11. The FM cutoff and broad high-band exclusion remain unchanged.
- Reliable NTSC or PAL/SECAM scan-line findings contribute 16 points rather than 4; possible findings contribute 7.5 rather than 2.4, and tentative findings remain at 2.4. The TV evidence confidence ceiling rises from 64 to 82 for reliable detections, without claiming that nearby-screen interference proves a television broadcast. Independent strong FM and TV-related signals can both appear alongside a physical recording medium.

- The origin card contains the prior analog-wear and transport measurements (crackle, hiss, wow and flutter, whole-signal and treble-specific dropouts, head-alignment candidates, rumble, print-through and reversed-copy similarity), as well as RPM click timestamps and frequency-response measurements. The separate analog-wear card is no longer displayed. Other specialist cards remain available.
- All origin scoring uses these measured data. Head-alignment evidence still outweighs uncorroborated disc-like noise. Physical media and broadcast transmission are compared within their respective groups, so multiple stages can be reported with separate heuristic evidence confidence estimates. Percentages are not calibrated probabilities and do not have to sum to 100%; chronology is not established.
- FM: adaptive local filter-edge search around 13–17.5 kHz, rather than a fixed 15 kHz comparator. A consistent steep edge can support possible FM on its own; pilot/RDS and compatible broadcast filters add support. Broad surviving high-band energy at 18–20 kHz weighs against FM; a narrow isolated pilot and a weak residual noise floor do not by themselves imply wide programme audio. Low-bitrate lossy codec cutoffs are not accepted as an FM filter. The measured edge, local decline, upper-band level, raw spectral reach, excerpt consistency and sample-rate ceiling are reported separately.
- AM: screen for mono or near-mono sound, a repeatable narrow receiver-like edge around 2–10.5 kHz and sufficient recorded bandwidth above that edge. Low-bitrate compression reduces the evidence weight. A cutoff imposed by the stored sample rate is not accepted. AM can overlap with cassette or disc evidence. Narrow mono sound alone is not a unique broadcast fingerprint.
- The origin spectrogram can now display AM-range as well as FM-range transitions. The previous detailed analog and RPM measurements remain accessible. The separate bandwidth card includes the same measured spectral response.

## Limits and validation

All source scores are heuristics, not authentication or proof of the original recording medium. Tape head alignment, stereo processing, noise, edits, digital filtering, telephone-like filters and multiple copying stages can mimic recording characteristics. AM detection is not a direct RF carrier measurement. Controlled low-pass tests validate the measurement logic, not real-world classification accuracy. The following real AM aircheck collection was located but could not be downloaded for local tests because this environment could not resolve archive.org: https://swling.com/blog/2025/04/pure-am-radio-nostalgia-vintage-aircheck-recordings-from-the-1970s-by-dan-greenall/ . A short, locally saved excerpt is appropriate for live app testing. See VALIDATION.md.

Run locally with FFmpeg, the packages in packages.txt, and `pip install -r requirements.txt`, then `streamlit run app.py`. Run regression tests with `PYTHONPATH=. python -m pytest`. The source and update ZIPs do not include any user audio or reference airchecks.
