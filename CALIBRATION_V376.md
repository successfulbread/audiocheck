# AudioCheQ v3.7.6 BETA — tentative origin recovery (20 December 2026)

Install the full update over v3.7.5 BETA or use the full package. Restart Streamlit. Existing reports retain their original results. This is a targeted scoring calibration, not a general accuracy estimate or probability of a source.

## Calibration results

The same 62 reference recordings as v3.7.5 were rescored, using the exact same captured audio-detector inputs. Before and after count the highest-ranked recording origin, including tentative results. Incorrect means the highest-ranked origin differs from the labelled reference stage. Undetermined is a separate category. Secondary stages can be wrong; the headline metric does not test them. Records of all materials are scored together as Vinyl / Record; acetate/shellac/vinyl source labels are reference metadata, not predictions.

| Reference label | Count | v3.7.5 Correct / Incorrect / Undetermined | v3.7.6 Correct / Incorrect / Undetermined |
|---|---:|---:|---:|
| Acetate / lacquer | 15 | 10 / 1 / 4 | 14 / 0 / 1 |
| Shellac / historical 78 | 13 | 13 / 0 / 0 | 13 / 0 / 0 |
| Vinyl / pressing | 11 | 7 / 1 / 3 | 9 / 0 / 2 |
| Cassette | 6 | 5 / 0 / 1 | 5 / 0 / 1 |
| FM radio | 8 | 5 / 2 / 1 | 5 / 2 / 1 |
| AM radio | 3 | 2 / 0 / 1 | 2 / 0 / 1 |
| Digital | 6 | 3 / 0 / 3 | 5 / 0 / 1 |
| Total | 62 | 45 / 4 / 13 | 53 / 2 / 7 |

Overall correct headlines including tentative: 45/62 (72.6%) → 53/62 (85.5%); incorrect 4/62 → 2/62; undetermined 13/62 → 7/62. Six unresolved recordings gained correct leads; two incorrect leading results became correct. Eight changed, no other leading origins changed. All eight are Tentative — no artificially confident promotions. The 55 files with findings include 53 correct and 2 incorrect, but that conditional statistic excludes undetermined files and is not an overall accuracy rate.

### Changed recordings
| Key | v3.7.5 | v3.7.6 | Score |
|---|---|---|---:|
| ac_doo | Origin undetermined | Tentative Vinyl / Record | 1.65 |
| ac_harpsi | Origin undetermined | Tentative Vinyl / Record | 1.65 |
| ac_mable | Origin undetermined | Tentative Vinyl / Record | 1.65 |
| ac_producer | Tentative AM radio | Tentative Vinyl / Record | 1.65 |
| dig_acid | Origin undetermined | Tentative Digital source | 2.13 |
| dig_wilco | Origin undetermined | Tentative Digital source | 2.13 |
| vi_haydn_music | Origin undetermined | Tentative Vinyl / Record | 1.65 |
| vi_purcell | Tentative Cassette / Tape | Tentative Vinyl / Record | 1.65 |

## What changed

1. Sparse off-onset surface events. Existing full-recording scan uses nonoverlapping blocks. Accept at least two blocks with at least two short off-onset quiet impulses each, at least six total, at least 0.35 seconds of quiet coverage in each, and measured quiet level from −84 to −15 dBFS. Alternatively accept one cluster of at least 24 off-onset impulses, three granular frames and a full second of quiet coverage. These are measured features from the existing detector, not a new click extractor. This adds a single capped 1.65-point surface contribution *in place of* weaker overlapping crackle evidence, not an extra vote. No RPM score is awarded. Music-dominated clicks, verified FM and substantial tape timing/AM stereo evidence inhibit the route. Independent stronger physical evidence is needed for a higher confidence grade.
2. Structured upper-band programme. High-frequency instruments need not share the midrange envelope. At least two, and at least half of sampled excerpts, must exhibit substantial broad high-frequency content, no stationary/noise-like classification, flatness at most 0.35 and at least 10 dB variation, with separate measured musical precision. Limited 0.85-point compatible-path clue, not another full wide-band award. A clean analogue recording can meet this rule.
3. Very low broadband quiet energy. Two usable sections separated by at least 25 seconds, each with at least two quiet frames, floor at or below −80 dBFS but above −120, and a separately measured interpartial floor at or below −78 dBFS (at least five matching blocks and 6 dB programme variation). Require broadband flatness of at least 0.65 on both measurements and no adaptive band, plus musical precision. A low observed absolute level can reflect gain, distance, noise reduction or a quiet mastered analogue source; the 0.85 points are tentative corroboration and not proof of direct digital origin. The two floor measurements do not receive separate carrier points.
4. If the new digital support is the only qualified path support alongside musical precision, cap the result at Tentative. Do not give a stable note by itself medium points. No broad relaxation of the existing FM, AM, tape, physical RPM or groove material checks.
5. A trial broadband-waveform loop matching investigation on 73 existing recordings did not recover the unknown samples and also found a repeating musical waveform on a real record. Not included in the engine.

No extra audio passes or dependencies; the added scoring work is limited to already computed section summaries. Physical RPM estimation, click-chance gauge, metadata saving and layout remain unchanged.

## Seven additional non-disc checks (not used to choose or tune thresholds)

The source archive descriptions document two cassette transfers, two DAW tracks, two FM masters (including a direct tuner/CD recorder lineage), and one AM SDR recording. This small holdout contains no new disc transfers and is therefore not independent evidence of improved disc recall. All seven results and net score tables were unchanged in the revised scoring.
| Sample | Reference | v3.7.5 | v3.7.6 |
|---|---|---|---|
| [UNID (RU) 1616 AM 1533 UTC 20 JAN 2023](https://archive.org/details/unid-ru-1616-am-1533.39-utc-20-jan-2023) | AM | Likely Vinyl / Record | Likely Vinyl / Record |
| [Da Bush Babees - Ambushed - 4-45449-A](https://archive.org/details/da-bush-babees-ambushed-adv-4-45449-a) | Cassette / Tape | Tentative Cassette / Tape | Tentative Cassette / Tape |
| [Holy Ghost People - Ain't No Sin (EP)](https://archive.org/details/HolyGhostPeople-AintNoSinep_964) | Cassette / Tape | Origin undetermined | Origin undetermined |
| [AZALI - BATTLE UNDER A BROKEN SKY](https://archive.org/details/azali-battle-under-a-broken-sky) | Digital | Origin undetermined | Origin undetermined |
| [Bla Bla Bla](https://archive.org/details/acidplanet-audio-01483073) | Digital | Origin undetermined | Origin undetermined |
| [Band Of Horses 2008-08-03 Melbourne, Australia](https://archive.org/details/bandofhorses2008-08-03fm) | FM | Clear finding: FM radio | Clear finding: FM radio |
| [The Charlatans - 2002‐07‐06 Finsbury Park, London, England](https://archive.org/details/thecharlatans2002-07-06finsbury-parklondonengland) | FM | Clear finding: FM radio | Clear finding: FM radio |

Holdout totals: 3 correct / 1 incorrect / 3 undetermined before; 3 / 1 / 3 after. The AM SDR is incorrectly labelled Likely Vinyl / Record by both versions; its impulsive interference is an important future confounder. Both DAW tracks remain undetermined despite known digital production. Therefore the 85.5% development calibration result must not be read as general accuracy. Obtained recordings and analysis excerpt details are recorded in the CSV. Archive source labels are not independently physical-verified. No archival audio is redistributed in either package.

## Earlier project references and remaining gaps

All 11 prior project reference headlines and RPM displays unchanged. STQ remains Likely Vinyl / Record, 32.15 RPM (33⅓ class); true provenance remains unknown, so exclude STQ from accuracy calculations. Among the ten other references, counts are 8 correct / 1 incorrect / 1 undetermined in both versions. CIA still does not establish the cassette layer; the known radio copy DAB remains a digital lead, and the Calibro CD is unresolved.

Seven unresolved on the 62-file set: ac_roberts, vi_elgart, vi_hannes, tape_mom, fm_pop, am_wi, dig_beat. The two incorrect headlines are fm_green and fm_man, both cassette/tape leads on FM reference recordings. Further priorities: document receiver interference vs real surface noise; discriminate tape from radio via repeatable channel timing/pitch behavior; obtain new, independently documented direct vinyl, lacquer and cassette transfers; test cleaner digitally produced and CD-source files with no clear timing artifact. No evidence justifies changing the RPM calculation or attempting three-way disc-material classification.

## Regression validation

The new scoring tests cover sparse/repeated and localized surface impulses, rejection of isolated, silent, music-confounded and verified FM cases, wideband programme and quiet-floor corroboration; no new source weight for missing input. A broad selected regression group returned 129 passed and one failure, a pre-existing v3.7.5 expectation in test_v357_origin_confidence concerning an unsupported weak tape/digital tie. That specific test fails the same way on v3.7.5; it is not a new failure. All five new tests passed. Sixteen startup, version, subthreshold-tape and new recovery checks passed after the version bump. Three complete re-analyses using the candidate fusion (ac_doo, dig_acid, dig_wilco) reproduced both revised headline and complete origin score table exactly. The CSV preserves the dataset partitions, outcomes, reference URLs, scores and confidence grades for all 80 analyzed files. Development cases informed the thresholds; the holdout is small and limited in scope. No live deployment.
