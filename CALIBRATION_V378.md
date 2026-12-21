# AudioCheQ 3.7.8 BETA | Experimental disc material comparison

Install the update over 3.7.7 or use the full package. Keep disc type tentative. This measures resemblance to transfers in a reference collection. It cannot establish the composition of the original disc, prove wear, distinguish a dub from the original, or establish provenance.

## What changes

Origins can show a tentative acetate / lacquer or pressed vinyl finding. Why? preserves the spectrogram and frequency guide first, then gives measurements, caveats or a reason for withholding a finding. The saved HTML includes this section. No change to origin points, RPM, click probability or speed correction.

A supported Vinyl / Record stage must be Likely or Clear with at least 4 points. A measured speed must fall within 30–36 or 41–49 RPM. Conflicting, clock-like and display-only guesses are excluded, as are supported tape, AM, FM or TV stages. A rotation estimate can itself be tentative. Speed is a safeguard against other formats, never evidence for one material over the other. This excludes many genuine acetates including 78s.

## Calibration observations

The CSV lists 124 transfer profiles, including 62 new examples. Archive descriptions and prior labels are provisional. Some share uploaders, repertoire, transfer chains or discs. Excluded four archive candidates for duplication, ambiguity or wrong medium. The examples informed the rules and are not an independent validation set.

The following are **raw acoustic patterns before any origin or RPM checks**. Each row sums to its sample count. A pattern in the opposite column is a disagreement with the label.

| Reference | Acetate pattern | Vinyl pattern | Unresolved | Total |
|---|---:|---:|---:|---:|
| Earlier acetate | 19 | 1 | 6 | 26 |
| Earlier vinyl | 2 | 8 | 15 | 25 |
| New acetate | 2 | 2 | 14 | 18 |
| New vinyl | 1 | 6 | 13 | 20 |
| Earlier shellac | 3 | 2 | 6 | 11 |

Across 89 acetate and vinyl examples, 35 agreed, 6 disagreed and 48 were unresolved. On the 38 additions alone those figures were 8, 3 and 27. The new acetate group was especially difficult. Mustang Sally and All The Kings Men resembled pressed vinyl. The vinyl-labelled Horny Vs Eminem resembled lacquer. The new groups differed in median treble contrast by only 1.49 dB, compared with 4.05 dB earlier. Do not infer end-to-end accuracy from those counts.

In a separate exploratory comparison of matching musical passages from six songs (seven comparisons, including two Helter Skelter candidates), neither side of any pair was jointly distinguished in the expected directions. Both A Day in the Life clips showed the acetate pattern. Across the Universe's acetate candidate showed the vinyl pattern. Passage timing was matched approximately. Mixes and transfers may differ and some candidate media lack confirmation. These comparisons are outside the tally above.

## Other origins

For each new control the unchanged 3.7.7 origin engine analysed up to the first 55 seconds decoded as PCM. A match means the expected stage appeared anywhere, including tentative results. Different stages may legitimately coexist. DAW descriptions indicate digital production, without guaranteeing an entirely digital recording chain.

| Reference | Expected stage present | Other stages only | Undetermined | Total |
|---|---:|---:|---:|---:|
| AM | 3 | 0 | 0 | 3 |
| FM | 3 | 3 | 1 | 7 |
| Cassette | 1 | 3 | 1 | 5 |
| Digital production | 3 | 6 | 0 | 9 |
| Total | 10 | 12 | 2 | 24 |

Seven longer control profiles resembled lacquer in isolation (2 AM, 3 FM, 2 digital). On the short clips, three record findings occurred on cass0, daw2 and daw5. All scored below 4. Replaying the material rule on all 24 stage lists with an assumed eligible speed ruled out a named material in every case even before checking actual speed. This does not correct the underlying origin errors. These small groups do not justify retuning all origin weights.

## Reproducing the measurements

Use the source and file columns of AudioCheQ_v378_calibration_results.csv where public. No audio is bundled. Decode the first 300 seconds or less as FFmpeg mono 16 kHz float32 and call disc_material.profile and lean. The app uses the existing groove decode only for suspected records and skips material analysis below 18 kHz native rate. Minimum length is 24 seconds. Frames are 64 ms long every 16 ms. Within active frames, compare the loudest quarter to percentiles 15–30 by midrange power. Repeat in thirds, requiring at least two usable sections.

- mid is the increase in midrange power in dB. delta and lower are the 6–7.5 and 4–6 kHz increases minus mid. thirds repeats delta by section.
- floor is median quiet treble relative to the midrange reference. tilt is loud treble relative to midrange, both in dB. flat is quiet treble spectral flatness. corr measures framewise midrange and treble correlation in dB.
- end compares loud treble tilt in last versus first usable section. bursts counts the share of quieter frames more than 12 dB above median quiet treble. change is loud minus quiet flatness. These exploratory features did not separate the groups consistently enough to score. Earlier median end was −1.39 dB for acetate and −1.37 dB for vinyl. New median burst rates were 1.5% and 2.9% respectively.
- Raw rules and cutoffs are in disc_material.py. No isolated distortion measurement was established. Noise reduction, instrumentation, bandwidth, stylus, mastering, wear and lossy encoding can dominate these differences.

## Release checks

25 targeted tests passed (3.7.2 and 3.7.4–3.7.8 test files). Includes synthetic signals, score and speed restrictions, ambiguity, report display and saved HTML round-trip. No hosted deployment or interactive browser test.

Homme Tout Petit returned tentative pressed vinyl at 45.21 RPM in a full engine run. For the Joe Bataan lacquer, the original exceeded the time limit. Recomputing the profile on the 299-second calibration cut and replaying the saved 3.7.7 stages and 44.96 RPM yielded tentative acetate. This second example is a replay, not a full engine run. Both 85-second excerpts were unresolved (speed outside the range for Homme, weak record evidence for Bataan). These examples illustrate duration sensitivity.
