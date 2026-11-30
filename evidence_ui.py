"""Safe HTML for the measured-data areas of the existing Streamlit cards."""
import html
import math


def esc(value):
    return html.escape(str(value))


def f(value,digits=2):
    return f'{value:.{digits}f}' if isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value) else 'Unavailable'


def timestamp(s):
    if not isinstance(s,(int,float)) or not math.isfinite(s):return 'Unavailable'
    # Integer millisecond formatting avoids rollover to 00:60.000.
    ms=max(0,round(s*1000)); return f'{ms//60000:02d}:{ms//1000%60:02d}.{ms%1000:03d}'


def table(head, rows):
    if not rows:return ''
    return ('<div class="ac-data-scroll"><table class="ac-data-table"><thead><tr>'+''.join('<th>'+esc(v)+'</th>' for v in head)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+esc(v)+'</td>' for v in row)+'</tr>' for row in rows)+'</tbody></table></div>')


def heading(title,body,contents=''):
    return '<div class="ac-data-section"><div class="ac-measure-head">'+esc(title)+'</div><p>'+esc(body)+'</p>'+contents+'</div>'


def score_table(contributions,only=None):
    rows=[]
    for source, entries in contributions.items():
        if only and source not in only:continue
        for e in entries:
            rows.append((source, f(e.get('points'),2), e.get('reason','')))
    if not rows:return ''
    return heading('Evidence used in the source ranking','Positive and negative points are heuristic weights, not probabilities. Each line is a clue or an explicit conflict adjustment.',table(('Source','Points','Reason'),rows))


def rotation_html(item, compact=False):
    matches=item.get('click_matches') or []
    raw=item.get('click_candidates_by_excerpt') or []
    trials=item.get('speed_trials') or []
    output=heading('Actual click positions and rotation patterns','Recurring click intervals support vinyl when they fit one or more positions per revolution, allowing missing turns and ±12% speed shifts.' if compact else 'All eligible clicks in each continuous sampled excerpt are compared in pairs against 33⅓, 45 and 78 RPM. The search allows speed shifts up to ±12%, using click timing alone, not pitch or technical reference estimates. The fitted RPM is measured from the intervals; the nominal RPM is an interpretation. The difference and conditional rate correction refer only to that nominal disc speed, not the independent playback-speed assessment. Clicks separated by whole numbers of turns can share a phase group. Several defects can recur at different points around the same disc, start later, or skip turns. Separate excerpts are tested independently because gaps or edits can shift phase. Timing alone cannot distinguish a scratch from a repeated musical transient.')
    if item.get('display_only_guess'):
        output+=heading('Tentative RPM best guess','These fits were not used to score the recording origin.' if compact else item.get('detail','These fits were not used to score the recording origin.'))
    if matches:
        rows=[]; groups=[]; links=[]
        for v in matches:
            rows.append((timestamp(v.get('start_seconds')),v.get('channel') or 'Unknown',f(v.get('rpm'),3),f(v.get('measured_rpm'),3),f(v.get('speed_error_percent'),2),f(v.get('correction_percent'),2),f(v.get('period_s'),4),f(v.get('fit_error_ms'),2),'Tentative only' if v.get('tentative_fit') else 'Wide' if v.get('wide_search') else 'Strict' if v.get('strict') else 'Relaxed',len(v.get('phase_groups') or []),len(v.get('click_times_s',[])),v.get('linked_pairs','Unavailable'),', '.join(timestamp(t) for t in v.get('click_times_s',[]))))
            period=v.get('period_s') or 0
            for i,g in enumerate(v.get('phase_groups') or [],1):
                ts=g.get('click_times_s') or []; revs=g.get('revolutions') or []
                phase=g.get('phase_s')
                angle=phase/period*360 if isinstance(phase,(int,float)) and period>0 else None
                groups.append((timestamp(v.get('start_seconds')),i,f(angle,1),len(ts),g.get('missing_turns'),f(100*g['coverage'],1) if isinstance(g.get('coverage'),(int,float)) else 'Unavailable',f(g.get('fit_ms'),2),g.get('linked_pairs'),', '.join(timestamp(t) for t in ts)))
                for j,(left,right) in enumerate(zip(ts,ts[1:])):
                    n=revs[j+1]-revs[j] if len(revs)==len(ts) else None
                    residual=(right-left-n*period)*1000 if n is not None and period else None
                    links.append((timestamp(v.get('start_seconds')),i,timestamp(left),timestamp(right),f(right-left,4),n if n is not None else 'Unavailable',max(0,n-1) if n is not None else 'Unavailable',f(residual,2)))
        columns=('Excerpt start','Channel','Nominal RPM','Fitted RPM','Speed deviation (%)','Rate correction (%)','Period (s)','RMS error (ms)','Fit','Groups','Matched clicks','Linked pairs','Matched click locations')
        if compact:
            columns=columns[:5]+columns[6:]
            rows=[row[:5]+row[6:] for row in rows]
        output+=table(columns,rows)
        if groups:
            output+=heading('Recurring positions within a revolution','Phase is relative to each excerpt; counts and missing turns refer to the observed span.' if compact else 'Phase in degrees is relative to the beginning of each excerpt, not a physical mark on the record. The click count and skipped turns refer only to each group’s observed span. A defect can begin or disappear partway through the excerpt.',table(('Excerpt','Group','Phase (°)','Clicks','Missing turns','Coverage (%)','RMS error (ms)','All linked pairs','Actual timestamps'),groups))
        if links:
            output+=heading('Successive observed click connections','Turns include skipped revolutions; residual is timing error relative to the fitted period.' if compact else 'Each row connects real detected clicks in the same group. The number of turns is the fitted integer gap, including missed revolutions; the residual is the difference from the fitted rotation timing. All within-group pairs contributed to the search, not just these successive links.',table(('Excerpt','Group','From','To','Gap (s)','Turns','Missed turns','Residual (ms)'),links))
    else:output+='<p>No unique click pattern passed the rotational fitting test. Individual impulses and competing speed fits can still occur.</p>'
    if trials:
        output+=heading('Competing RPM fits','Competing nominal speeds and relative fit scores; ambiguous or sparse fits are tentative.' if compact else 'These are the strongest candidates at each tested nominal speed, including tentative sparse fits. Close competing fits prevent a unique conclusion; if vinyl is otherwise supported, a tentative best guess may still be displayed. Weighted timing scores are relative ranking values, not probabilities. When two periods explain the same clicks, extra redundant phase groups or alternate-turn gaps can reduce the rank of a harmonic alias.',table(('Excerpt','Nominal RPM','Fitted RPM','Speed deviation (%)','Channel','Groups','Matched clicks','Rank score','Fit type','Possible alias of RPM','Ambiguous excerpt'),[(timestamp(v.get('start_seconds')),f(v.get('rpm'),3),f(v.get('measured_rpm'),3),f(v.get('speed_error_percent'),2),v.get('channel'),len(v.get('phase_groups') or []),len(v.get('click_times_s') or []),f(v.get('rank_score',v.get('score')),2),'Tentative only' if v.get('tentative_fit') else 'Wide' if v.get('wide_search') else 'Strict' if v.get('strict') else 'Relaxed',f(v.get('alias_of_nominal_rpm'),3),'Yes' if v.get('ambiguous') else 'No') for v in trials]))
    if raw:
        output+=heading('Individual click candidates (not necessarily periodic)','All candidates, including unmatched impulses; coincident L/R clicks within 8 ms are merged.' if compact else 'These are the actual inputs to the rotation search, including unmatched clicks. L/R combined merges coincident impulses within 8 ms so the same event is not counted twice. Percussion and other transients can be included. Extremely dense streams above 600 candidates per excerpt/channel are excluded from periodic fitting to bound runtime.',table(('Excerpt start','Channel','Count','Candidate locations'),[(timestamp(v.get('start_seconds')),v.get('channel') or 'Unknown',len(v.get('click_times_s',[])),', '.join(timestamp(t) for t in v.get('click_times_s',[])) or 'None') for v in raw]))
    return output


def analog_html(item,include_scores=True, origin=None):
    d=item.get('analog_measurements') or {}; out=''
    if not d:return ''
    components=item.get('component_results') or {}
    def section(group,title,body,contents,conclusion):
        if origin is None:return heading(title,body,contents)
        return origin_section(origin,group,title,contents,conclusion)
    surf=(d.get('surface') or {}).get('sections',[])
    out+=section('crackle','1. Surface crackle and pops',f'{components.get("crackle") or "Unavailable"}. Sharp, irregular clicks and crackly quiet passages favour disc surface wear; percussion, clipping and digital glitches can imitate them. Counts below use the stronger channel in each excerpt.',table(('Excerpt start','Channel','Active 0.5 s frames','Crackly frames','Quiet crackly frames','Click candidates','Quiet clicks','Irregular'),[(timestamp(v.get('start')),v.get('channel') or 'Unknown',v.get('frames'),v.get('crackly_frames'),v.get('quiet_frames'),v.get('clicks'),v.get('quiet_clicks'),'Yes' if v.get('irregular') else 'No') for v in surf]),components.get('crackle') or 'Not measurable')
    hs=(d.get('hiss') or {}).get('sections',[])
    readings=[r for v in hs for r in v.get('quiet_readings',[])]
    out+=section('hiss','2. Hiss and noise-floor variation',f'{components.get("hiss") or "Unavailable"}. Measured in quieter one-second passages in the 4.8–7.4 kHz band. dBFS is decibels relative to maximum digital level; flatter broadband noise resembles hiss. IQR is the middle 50% spread, not a diagnosis of Dolby noise reduction. Varying hiss may accompany tape copying, but music and processing also affect it.' if hs else 'Not measurable: too few suitably quiet passages, or insufficient source bandwidth. This does not mean there is no hiss.',table(('Excerpt start','Quiet frames','Median (dBFS)','Flatness (0–1)','Hiss-like frames (%)','IQR (dB)'),[(timestamp(v.get('start')),v.get('quiet_frames'),f(v.get('noise_dbfs'),1),f(v.get('flatness'),3),f(100*v['persistent'],1) if isinstance(v.get('persistent'),(float,int)) else 'Unavailable',f(v.get('spread_db'),1)) for v in hs])+table(('Quiet-frame midpoint','Level (dBFS)','Flatness'),[(timestamp(v.get('time')),f(v.get('noise_dbfs'),1),f(v.get('flatness'),3)) for v in readings]),components.get('hiss') or 'No usable quiet passages')
    wow=(d.get('wow') or {}).get('sections',[])
    out+=section('wow','3. Wow and flutter (speed instability)',f'{components.get("wow") or "Unavailable"}. Slow wow = 0.3–6 Hz modulation; faster flutter = 6–25 Hz in a sufficiently strong high-frequency reference. One cent is 1/100 of a semitone; RMS is typical variation. Regular wobble near 0.556, 0.750 or 1.300 Hz may match 33⅓, 45 or 78 RPM. Faster or irregular wobble supports tape transport more than an off-centre disc; motors and later electrical interference can also cause it.' if wow else 'Not measurable: no sufficiently stable technical reference tone to track. Ordinary musical vibrato is not a reliable substitute. No conclusion about the absence of wow or flutter.',table(('Excerpt start','Reference (Hz)','Overall RMS (cents)','Peak rate (Hz)','Peak prominence (dB)','Slow RMS (cents)','Slow peak (Hz)','Fast RMS (cents)','Fast peak (Hz)','Fast prominence (dB)'),[(timestamp(v.get('start')),f(v.get('tone_hz'),3),f(v.get('rms_cents')),f(v.get('rate_hz'),3),f(v.get('prominence_db'),1),f(v.get('slow_rms_cents'),3),f(v.get('slow_peak_hz'),3),f(v.get('fast_rms_cents'),3),f(v.get('fast_peak_hz'),3),f(v.get('fast_prominence_db'),1)) for v in wow]),components.get('wow') if wow else 'Not measurable: no sufficiently stable reference tone')
    dp=d.get('dropouts') or {}; tr=d.get('treble') or {}
    out+=section('dropouts','4. Whole-sound interruptions',f'{len(dp.get("events",[]))} candidate(s) in {dp.get("tested_frames",0)} 50 ms frames. Brief losses of the whole signal may reflect a defect in tape, editing, intentional silence or digital glitches.',table(('Start','End','Duration (ms)','Level loss (dB)'),[(timestamp(v.get('start')),timestamp(v.get('end')),f((v['end']-v['start'])*1000,0),f(v.get('loss_db'),1)) for v in dp.get('events',[])]),f"{len(dp.get('events',[]))} candidates in {dp.get('tested_frames',0)} tested 50 ms frames")
    out+=section('treble','5. Frequency-specific treble dropouts',f'{len(tr.get("events",[]))} candidate(s) in {tr.get("tested_frames",0)} eligible 50 ms frames across {tr.get("sections",0)} excerpt(s) with candidates. Treble loss is relative to 250–2,200 Hz sound, which must remain approximately steady. This pattern may indicate worn tape or poor tape-to-head contact. Zero eligible frames means not measurable; an instrument change can still mimic the pattern.',table(('Start','End','Duration (ms)','4–7 kHz relative loss (dB)','Mid-band change (dB)'),[(timestamp(v.get('start')),timestamp(v.get('end')),f((v['end']-v['start'])*1000,0),f(v.get('loss_db'),1),f(v.get('mid_change_db'),1)) for v in tr.get('events',[])]),f"{len(tr.get('events',[]))} candidates in {tr.get('tested_frames',0)} eligible 50 ms frames across {tr.get('sections',0)} affected excerpts")
    al=d.get('alignment') or {}; aframes=al.get('frames',[])
    out+=section('alignment','6. Tape-head alignment / azimuth candidates',f'{len(aframes)} shared-signal frames accepted out of {al.get("tested_frames",0)} tested. {al.get("variable_sections",0)} varying-delay excerpt(s), {al.get("fixed_sections",0)} fixed-delay excerpt(s). The test compares two frequency bands (350–1,800 Hz and 2.2–6 kHz); a consistent timing shift that restores high-band correlation is compatible with head alignment. Changing delay is more discriminating. A physical tape head cannot be inspected from sound alone; microphones, mixing and stereo processing can create delay. No accepted frames means no reliable measurement.',table(('Excerpt start','Frames tested','Accepted','Median L/R delay (ms)','10th–90th percentile span (ms)','Shifted frames','Pattern'),[(timestamp(v.get('start')),v.get('tested'),v.get('accepted'),f(v.get('median_ms'),4),f(v.get('span_ms'),4),v.get('shifted') if v.get('shifted') is not None else 'Unavailable','Varying' if v.get('variable') else 'Fixed' if v.get('fixed') else 'Not confirmed') for v in al.get('sections',[])])+table(('Frame midpoint','L/R delay (ms)','Mid correlation after alignment','High correlation after alignment','High correlation before alignment'),[(timestamp(v.get('time')),f(v.get('delay_ms'),4),f(v.get('mid_corr'),3),f(v.get('high_corr'),3),f(v.get('high_zero_corr'),3)) for v in aframes]),f"{len(aframes)} accepted of {al.get('tested_frames',0)} frames; {al.get('variable_sections',0)} varying, {al.get('fixed_sections',0)} fixed-delay excerpts")
    ru=(d.get('rumble') or {}).get('sections',[])
    out+=section('rumble','7. Low-frequency rumble',f'{sum(bool(v.get("candidate")) for v in ru)} excerpt(s) with persistent low-frequency candidates. The measured 10–35 Hz level is compared with 80–300 Hz bass. Mechanical turntable noise and warps can cause rumble; music, handling, mains-related equipment, tape machinery and filters make it weak evidence.',table(('Excerpt start','2 s frames','10–35 Hz (dBFS)','Relative to bass (dB)','Elevated frames','Persistent candidate'),[(timestamp(v.get('start')),v.get('tested'),f(v.get('low_dbfs'),1),f(v.get('relative_db'),1),v.get('persistent'),'Yes' if v.get('candidate') else 'No') for v in ru]),f"{sum(bool(v.get('candidate')) for v in ru)} excerpts with persistent rumble candidates")
    if origin is None:out+=echo_diagnostics_html(item)
    return out+(score_table(item.get('score_contributions') or {},('Vinyl / Record','Cassette / Tape')) if include_scores else '')


def echo_diagnostics_html(item):
    e=(item.get('analog_measurements') or {}).get('echo') or {}
    if not e:return ''
    events=e.get('events',[])
    return heading('Experimental echo / reverse-copy screening',f'{e.get("tested_templates",0)} suitable loud templates compared with substantially quieter passages within 0.8–7 seconds; {len(events)} similarity candidate(s). A faint forward copy before/after a loud passage can resemble tape print-through. A reversed copy can be consistent with bleed, but intentional echoes, repeated music and production effects can mimic either. Unknown audio from the opposite cassette side cannot be verified without a matching reference. Not used in origin scoring.',table(('Quiet passage','Loud passage','Offset (s)','Relative level (dB)','Similarity (0–1)','Direction'),[(timestamp(v.get('quiet_time')),timestamp(v.get('loud_time')),f(v.get('offset_s'),3),f(v.get('level_db'),1),f(v.get('correlation'),3),'Reversed' if v.get('reversed') else 'Forward') for v in events]))


def stage_html(item):
    stages=item.get('supported_stages') or []
    if not stages:return ''
    sections=[]
    for stage in stages:
        label=esc(stage.get('stage')); source=esc(stage.get('source'))
        confidence=esc(stage.get('confidence')); points=esc(f(stage.get('score'),2))
        sections.append('<div class="ac-origin-stage"><div class="ac-stage-label">'+label+'</div><div class="ac-stage-title">'+source+' <strong>'+confidence+'%</strong></div><div class="ac-stage-reason">'+points+' weighted points.'+'</div></div>')
    return heading('Supported recording stages','Independent evidence estimates, not probabilities; stages may coexist and their sequence is unknown.','<div class="ac-origin-stages">'+''.join(sections)+'</div>')


def bandwidth_html(item,source=None,compact=False):
    m=item.get('metrics') or {}; rows=[]
    for i,v in enumerate(m.get('excerpt_measurements') or [],1):
        rows.append((str(i)+' / '+timestamp(v.get('start_seconds')),f(v.get('range_khz'),2),f(v.get('raw_reach_khz'),2),f(v.get('fm_edge_khz'),2),f(v.get('fm_edge_drop_db'),1),f(v.get('am_edge_khz'),2),f(v.get('am_edge_drop_db'),1),f(v.get('upper_band_db_relative'),1),'Yes' if v.get('broad_high_content') else 'No'))
    source=source or {}; gates=source.get('metrics') or {}; n=m.get('tested_sections') or 0
    summary=[('Measured response',m.get('response_kind') or item.get('result') or 'Unavailable'),('Filter edge / spectral reach (kHz)',f(m.get('estimated_cutoff_khz'))),('Raw reach incl. noise (kHz)',f(m.get('raw_reach_khz'))),('File Nyquist ceiling (kHz)',f(m.get('nyquist_khz'))),('Analysis ceiling (kHz)',f(m.get('frequency_scan_ceiling_khz'))),('FM-compatible edge (kHz)',f(m.get('fm_edge_khz'))),('FM edge drop (dB)',f(m.get('fm_edge_drop_db'),1)),('FM edge persistence',f"{m.get('sharp_sections',0)}/{n}" if n else 'Unavailable'),('AM-compatible edge (kHz)',f(m.get('am_edge_khz'))),('AM edge drop (dB)',f(m.get('am_edge_drop_db'),1)),('AM edge persistence',f"{m.get('am_sharp_sections',0)}/{n}" if n else 'Unavailable'),('Broad 18–20 kHz excerpts',f"{m.get('broad_high_sections',0)}/{n}" if n else 'Unavailable'),('Stored codec',m.get('stored_codec') or 'Unavailable'),('Codec bitrate (kbps)',f(m.get('codec_bitrate_kbps'),0))]
    if 'fm_cutoff_qualifies' in gates:summary.append(('FM origin bandwidth test','Passed' if gates['fm_cutoff_qualifies'] else 'Not established'))
    if 'am_cutoff_qualifies' in gates:summary.append(('AM origin bandwidth and mono test','Passed' if gates['am_cutoff_qualifies'] else 'Not established'))
    text=(str(item.get('detail') or '')+' The edge is the first persistent steep decline in spectral energy, not the last detectable frequency or a calibrated −3 dB filter specification. Raw reach includes residual hiss and noise. An isolated pilot or TV line is not broad high-frequency content. FM programme audio is nominally limited around 15 kHz; a steep 13–17.5 kHz edge is compatible, but also possible from codec filtering. Significant broad high-band energy weighs against conventional FM, not necessarily every earlier radio stage. Narrow mono audio can support AM; a sharp edge alone cannot distinguish AM from a later filter. Gradual treble loss is weak evidence of tape wear or copying, not proof. Vinyl and digital audio can also have narrow or wide responses. A sample-rate ceiling is a digital storage limit, not evidence of the original medium.').strip()
    data=table(('Measurement','Result'),summary)+table(('Excerpt','Edge / reach (kHz)','Raw reach (kHz)','FM edge (kHz)','FM drop (dB)','AM edge (kHz)','AM drop (dB)','Upper-band level (dB rel.)','Broad high band'),rows)
    if compact:
        conclusion=(str(item.get('result') or 'Unavailable')+(f"; estimated edge/reach {m['estimated_cutoff_khz']:.1f} kHz" if isinstance(m.get('estimated_cutoff_khz'),(int,float)) else '')+'; FM bandwidth '+('qualifies' if gates.get('fm_cutoff_qualifies') else 'not established')+'; AM bandwidth/mono '+('qualifies' if gates.get('am_cutoff_qualifies') else 'not established'))
        return origin_section(source,'bandwidth','Measured frequency response and broadcast assessment',data,conclusion)
    return heading('Measured frequency response and broadcast assessment',text,data)


# These explanations describe the actual scoring rules, not an independent model.
TESTS={
 'bandwidth':('Frequency response / channel bandwidth','A persistent 13–17.5 kHz edge supports FM; narrow mono 2–10.5 kHz supports AM, while gradual treble loss weakly supports tape. Raw reach includes hiss; broad 18–20 kHz audio weighs against FM, and a Nyquist (sample-rate) ceiling or codec filter does not identify the source.'),
 'pilot':('FM stereo pilot','A persistent 19 kHz pilot is strong FM evidence (up to 18 points), provided the FM bandwidth test passes; its absence does not rule out FM.'),
 'tv':('TV scanning signals','A stable 15,625 or 15,734.26 Hz scan tone strongly supports TV-related equipment (up to 16 points), but can be nearby-screen interference.'),
 'notch':('10 kHz broadcast-filter dip','A repeatable notch can support broadcast filtering (up to 3.2 FM points if bandwidth qualifies), not a particular station.'),
 'rds':('Decoded RDS signal','Validated radio multiplex groups strongly support FM (20 points if bandwidth qualifies); ordinary audio without the multiplex cannot be tested.'),
 'rotation':('Record rotation','Recurring clicks at consistent positions support vinyl (up to 6.5 points); missing turns and off-speed patterns are allowed. Musical rhythm or a display-only tentative RPM guess does not establish a record.'),
 'crackle':('Surface crackle','Irregular clicks in quiet passages favour vinyl (up to 7.2 points); percussion and clipping can imitate them.'),
 'hiss':('Hiss and noise-floor variation','Persistent 4.8–7.4 kHz broadband hiss favours tape (up to 4.8 points, plus 0.7 for corroborated variation); vinyl can also hiss. dBFS means decibels below digital full scale; IQR measures the middle 50% spread.'),
 'wow':('Wow and flutter','Slow cyclic wow near 0.556, 0.750 or 1.300 Hz favours vinyl; faster or irregular flutter favours tape (0.3–6 Hz slow, 6–25 Hz fast). RMS cents measure typical pitch variation; one cent is 1/100 semitone.'),
 'dropouts':('Whole-sound interruptions','Repeated 50 ms signal losses moderately favour tape (up to 5.4 points), but edits and glitches can imitate them.'),
 'treble':('Treble dropouts','Brief high-band loss while 250–2,200 Hz sound remains steady favours tape contact problems (up to 5.8 points); music changes can imitate them.'),
 'alignment':('Tape-head alignment','Coherent L/R delay across 350–1,800 Hz and 2.2–6 kHz favours tape (up to 8.5 points for variable delay); mixing and stereo processing can imitate it.'),
 'rumble':('Rumble','Persistent 10–35 Hz energy relative to bass weakly favours vinyl (up to 1.2 points); other machinery or handling may cause it.'),
 'phase':('Stereo phase and channel format','Timing or polarity differences provide weak tape support (0.4 points). Mono is assessed with bandwidth for AM, not scored twice.'),
 'conflict':('Head alignment conflict adjustment','Credible tape-head alignment outweighs uncorroborated record-like noise; strong independent disc evidence can preserve both origins.'),
 'fallback':('Digital fallback','Digital is a weak fallback (0.7–1.5 points) only when distinctive analog/broadcast evidence is absent, not proof of a digital master.'),
}
SOURCES=('Vinyl / Record','Cassette / Tape','FM radio','AM radio','TV / Video signal','Digital source')
SHORT=('Vinyl','Tape','FM','AM','TV','Digital')
def test_points(item,test):
    return {name:round(sum(e.get('points',0) for e in entries if e.get('test')==test),2) for name,entries in (item.get('score_contributions') or {}).items()}

def origin_section(item,test,title,data,conclusion):
    points=test_points(item,test)
    applied='; '.join(f'{name} {v:+.2f}' for name,v in points.items() if v) or '0 points'
    supported=[name for name,v in sorted(points.items(),key=lambda x:-x[1]) if v>0]
    if supported: conclusion=str(conclusion or 'Measured candidate')+'. Supports '+', '.join(supported)
    elif test in ('pilot','notch','rds') and not (item.get('metrics') or {}).get('fm_cutoff_qualifies'):
        conclusion=str(conclusion or 'Not established')+'. No FM points because the bandwidth requirement was not met'
    else:
        conclusion=str(conclusion or 'Not measurable')+'. No qualifying support from this test'
    return ('<div class="ac-data-section"><div class="ac-measure-head">'+esc(title)+'</div><p>'+esc(TESTS[test][1])+' <strong>Applied weight: '+esc(applied)+'.</strong></p>'+data+'<p><strong>Conclusion:</strong> '+esc(conclusion or 'Not measurable')+'.</p></div>')

def finding_data(item):
    notes=item.get('observations') or []
    # Scalar readings not captured in the per-excerpt observations stay visible.
    metrics=item.get('metrics') or {}
    vals=[(k.replace('_',' '),f(v,3) if isinstance(v,(float,int)) and not isinstance(v,bool) else str(v)) for k,v in metrics.items() if isinstance(v,(str,int,float,bool)) and v is not None]
    return table(('Measurement','Value'),vals)+table(('Measured observations',),[(n,) for n in notes])

def origin_details(item):
    out=bandwidth_html(item.get('frequency_clue') or {},source=item,compact=True)
    findings=item.get('test_findings') or {}
    for test,key in [('pilot','FM stereo pilot'),('tv','Radio / TV signals'),('notch','NDR-style 10 kHz dip'),('rds','RDS / RadioText')]:
        measured=findings.get(key) or {}
        if test=='rds':
            # Metadata tags and decoded programme text are available in the RDS card.
            # Only the actual multiplex measurements discriminate an FM stage.
            metrics={k:v for k,v in (measured.get('metrics') or {}).items() if k!='tagged_rds_fields'}
            groups=metrics.get('rds_groups',0)
            result=(f'{groups} validated RDS groups decoded' if groups and measured.get('decoded') else
                    'Multiplex not measurable' if measured.get('certainty')=='Not measurable' or measured.get('result')=='RDS tags only' else
                    'No validated RDS groups decoded')
            out+=origin_section(item,test,TESTS[test][0],finding_data({'metrics':metrics}),result)
        else:
            out+=origin_section(item,test,TESTS[test][0],finding_data(measured),str(measured.get('result') or 'No detailed measurement saved')+' ('+str(measured.get('certainty') or 'unavailable')+')')
    if item.get('analog_wear'):out+=analog_html(item['analog_wear'],include_scores=False,origin=item)
    rot=item.get('rotation_evidence') or {}
    if rot:out+=origin_section(item,'rotation','Record rotation',rotation_html(rot,compact=True),str(rot.get('result') or 'No pattern')+(' — tentative fit, not scored' if rot.get('display_only_guess') else ''))
    phase=findings.get('Stereo phase / delay') or {}; stereo=findings.get('Stereo format') or item.get('channel_format') or {}
    out+=origin_section(item,'phase',TESTS['phase'][0],finding_data(stereo)+finding_data(phase),str(stereo.get('result') or 'Unavailable')+'; '+str(phase.get('result') or 'no phase reading'))
    return out

def origin_totals(item):
    contrib=item.get('score_contributions') or {}; totals=(item.get('metrics') or {}).get('clue_scores') or {}
    if not totals:return score_table(contrib)
    rows=[]
    for test,(label,_) in TESTS.items():
        pts=test_points(item,test)
        if test in ('conflict','fallback') and not any(pts.values()):continue
        rows.append((label,*[f'{pts.get(name,0):+.2f}' if pts.get(name,0) else '0' for name in SOURCES]))
    rows.append(('TOTAL',*[f'{totals.get(name,0):.2f}' for name in SOURCES]))
    rank=sorted(totals,key=lambda name:-totals[name]); winning=rank[0] if rank else 'Unresolved'
    stages=item.get('supported_stages') or []
    result='; '.join(f"{v['source']} {v['confidence']}% ({v['score']:.2f} points)" for v in stages) or winning
    # Explicitly surface score adjustments and fallback when active.
    adjustments=[]
    for name,entries in contrib.items():
        for e in entries:
            if e.get('test') in ('conflict','fallback'):
                adjustments.append((name,e.get('test'),f"{e['points']:+.2f}",e.get('reason','')))
    return heading('Final weightings and conclusion','Independent clues means different evidence types, not repeated measurements. Points are heuristic weights, not probabilities; zero means no score awarded, not exclusion.',table(('Test',*SHORT),rows)+table(('Source','Adjustment','Points','Reason'),adjustments)+'<p><strong>Conclusion:</strong> '+esc(result)+'. '+esc('Stages can coexist; their order is unknown.' if len(stages)>1 else 'Highest weighted interpretation: '+winning+'.')+'</p>')

def speed_html(item):
    tests=item.get('speed_tests') or []
    rows=[]
    for t in tests:
        rows.append((t['kind'],t['evidence'],f"{t['speed_error_percent']:+.3f}%",f"{t['correction_percent']:+.3f}%",item.get('certainty',t['certainty']) if t['kind']==item.get('selected_speed_test') else t['certainty'], 'Selected estimate' if t['kind']==item.get('selected_speed_test') else 'Comparison only'))
    for basis,label in [('technical_reference','Technical frequency references'),('record_rotation','Record rotation'),('musical_pitch','Musical tuning (A440)')]:
        if not any(t.get('basis')==basis for t in tests):rows.append((label,'No qualifying measurement','—','—','Unavailable','Not used'))
    return heading('Independent playback-speed tests','Positive deviation = faster than the assumed reference; negative = slower. Corrections are conditional. Technical references are preferred, then reliable rotation, then pitch; weak rotation is a last resort. Estimates are not averaged.',table(('Test','Measured evidence','Speed deviation','Rate correction','Confidence','Use'),rows))
