# AudioCheQ v2.7.6 validation

- Syntax compilation passed for the updated application, both engine entry points and origin scorer.
- 42 targeted regression tests passed in 22.84 seconds, one historical reference-audio test deselected. Suites: v2.7.6 broadcast priority, v2.7.5 combined origins, v2.7.0 source scoring and hiss/NDR, v2.6.0 layout/origin/spectrograms, v2.5.0 features.
- Nine new cases cover reliable FM or TV references versus cassette or record artifacts, retained independent physical stages, the FM gate with missing cutoff or sustained broad high-band audio, tentative TV, relative pilot weights, and coexistence of both reliable broadcast signatures. Two old assertions were intentionally revised for the new priority and TV confidence ceiling.
- Existing signal detectors, cutoff criteria, audio sampling, upload component and dependencies have not changed. No live Streamlit or real-world calibration testing was performed for this release; the weights are heuristic, not calibrated probabilities. The full historical suite was not rerun.
