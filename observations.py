"""Numerical, file-specific observation notes for every AudioCheQ finding.

Only summarizes measurements already made by the signal analyzer. The data
below are never created from reference ticks or classifier expectations.
"""
from __future__ import annotations

from collections import Counter
from math import isfinite
import logging

LOGGER = logging.getLogger("audiocheq.observations")

def _field_text(value, maximum=200):
    """Preserve readable content from irregular but valid MP3/FLAC tag values."""
    if value is None:
        return "(empty)"
    if isinstance(value, (bytes, bytearray)):
        return f"({len(value)} binary bytes)"
    try:
        text = str(value).replace("\x00", " ").replace("\r", " ").replace("\n", " ")
    except Exception:
        return f"({type(value).__name__})"
    return text[:maximum]+("…" if len(text)>maximum else "")

def _safe_number(value, fallback=0.0):
    try:
        number=float(value)
        return number if isfinite(number) else fallback
    except (TypeError, ValueError, OverflowError):
        return fallback

def _safe_tag(entry):
    if not isinstance(entry,dict):
        return {"field":"Unlabelled tag", "source":"unknown", "value":_field_text(entry)}
    return {"field":_field_text(entry.get("field", "Unlabelled tag"),90),
            "source":_field_text(entry.get("source", "unknown"),70),
            "value":_field_text(entry.get("value", ""),300)}


from forensics import reference_candidates


def _enrich_findings_inner(rows, windows, metadata, intervals):
    found = dict(rows)
    count = len(windows)
    analyzed = round(sum(float(s) for _, s in intervals), 1)
    window_times = ', '.join(f'{start:.1f}–{start+length:.1f}s' for start, length in intervals)
    fs = int(metadata.get('input_rate') or 0)
    bitrate = ((metadata.get('file_history') or {}).get('facts') or {}).get('bitrate_kbps')
    clipped = [_safe_number(w.get('clipped', 0)) for w in windows]

    def add(key, *notes, **metrics):
        item = found.get(key)
        if item is None:
            return
        saved = item.setdefault('observations', [])
        saved.extend(str(s) for s in notes if s is not None and str(s))
        current = item.setdefault('metrics', {})
        for name, value in metrics.items():
            if isinstance(value, (float, int)) and not isinstance(value, bool):
                try:
                    if isfinite(value):
                        current.setdefault(name, value)
                except (TypeError, ValueError, OverflowError):
                    pass

    common = (f'File: {metadata.get("codec", "unknown")} codec; {fs:,} Hz sampling; '
              f'{metadata.get("channels", "?")} channel(s); original Nyquist {fs/2:,.0f} Hz.')
    spans = f'Examined {count} decoded excerpt(s) ({analyzed:.1f} s total); locations: {window_times}.'
    add('Likely audio source', common, spans,
        f'Clipping at ≥99.8% full-scale: {100*sum(clipped)/len(clipped):.3f}% of decoded samples across excerpts.' if clipped else None,
        f'Brief-level interruptions detected: {sum(w.get("dropouts", 0) for w in windows)}.',
        f'Codec bitrate in this digital file: {bitrate} kbps.' if bitrate else None,
        sampled_sections=count, analyzed_seconds=analyzed,
        possible_interruptions=sum(w.get('dropouts', 0) for w in windows))

    rotations = [w['vinyl'] for w in windows if w.get('vinyl')]
    nominal=(found.get('Vinyl rotation') or {}).get('nominal_rpm')
    if nominal is not None: rotations=[v for v in rotations if v.get('rpm')==nominal]
    periodic=(found.get('Vinyl rotation') or {}).get('periodic_click_family') or {}
    from periodic_clicks import blocks_physical_timing
    low=(found.get("Vinyl rotation") or {}).get("low_rotation") or {}
    if low.get("selected"):
        add("Vinyl rotation",f"Stereo rumble measured at {low['rpm']:.2f} RPM. Other click and noise fits are separate candidates.",rumble_rpm=low['rpm'])
    elif periodic and blocks_physical_timing(found.get('Vinyl rotation') or {}):
        add('Vinyl rotation', f"{periodic['matched_clicks']} detected clicks follow precise local {periodic['period_s']:.6f} s timing; physical RPM and percussion origin remain unconfirmed. No timing-based media points.")
    elif rotations:
        top = max(rotations, key=lambda x: x.get('score', 0))
        add('Vinyl rotation',
            f'Accepted click-period matches in {len(rotations)}/{count} excerpts; '
            f'best nominal: {top["rpm"]:.2f} RPM (measured {60/top["period"]:.3f} RPM) from {top["events"]} aligned click events, '
            f'{top["pairs"]} consecutive-revolution pairs, {top.get("linked_pairs",top["pairs"])} total within-group click connections, '
            f'{len(top.get("phase_groups") or [])} recurring phase group(s), {top.get("missing_turns",0)} skipped turns within group spans.',
            f'Fitted rotation period {top["period"]:.4f} s; RMS fit error {top["fit_ms"]:.2f} ms; '
            f'coverage span {top["span"]:.1f} s; ' + ('relaxed' if top['relaxed'] else 'strict') + ' interval gate.',
            matched_sections=len(rotations), click_events=top['events'],
            fitted_rotation_period_s=round(top['period'], 4), click_fit_error_ms=round(top['fit_ms'], 2))
    elif (found.get('Vinyl rotation') or {}).get('display_only_guess'):
        add('Vinyl rotation','Tentative best guess from the candidate table, based on independent vinyl evidence; this guess was not used to score the origin.')
    else:
        add('Vinyl rotation', f'0 of {count} excerpts yielded a qualifying 33⅓, 45 or 78 RPM click-train fit.',
            'Nominal revolution periods tested: 1.800, 1.333 and 0.769 s, with playback-speed deviations up to ±12%. This does not mean that zero individual clicks occurred.',
            matched_sections=0)

    texture=(found.get('Vinyl rotation') or {}).get('surface_rotation') or {}
    if texture:
        add('Vinyl rotation',f"Surface-noise period {texture['period_s']:.4f} s, {texture['measured_rpm']:.2f} RPM in {texture['matched_sections']}/{texture['tested_sections']} excerpts; no nominal speed assumed.",surface_noise_matched_sections=texture['matched_sections'],surface_noise_measured_rpm=texture['measured_rpm'])

    surf = [w.get('surface') or {} for w in windows]
    quiet = sum(x.get('quiet_frames', 0) for x in surf)
    broad = sum(x.get('crackly_frames', 0) for x in surf)
    click_count = sum(x.get('clicks', 0) for x in surf)
    active = sum(x.get('frames', 0) for x in surf)
    add('Likely audio source',
        f'High-frequency surface-noise screen: {broad} crackly 0.5-second frames, '
        f'{quiet} qualifying quiet frames and {click_count} isolated click candidates in {active} active frames.')

    hiss=[w.get('hiss') or {} for w in windows]
    measured_hiss=[x for x in hiss if x.get('usable')]
    if measured_hiss:
        quiet_count=sum(int(x.get('quiet_frames',0)) for x in measured_hiss)
        summary=(found.get('Background hiss') or {}).get('metrics') or {}
        median_noise=float(summary.get('quiet_hiss_dbfs',-100))
        add('Background hiss',
            f'{summary.get("floor_frames",0)} of {quiet_count} quieter one-second frames formed stable floor groups; measured high-band level near '
            f'{median_noise:.1f} dBFS in {summary.get("band_description","the measured upper band")}. ',
            f'{sum(int(bool(x.get("possible"))) for x in measured_hiss)}/{len(measured_hiss)} sections '
            'showed a possible sustained broadband noise bed rather than only loud instrumental passages.')
    else:
        add('Background hiss',
            'Insufficient quiet passages for a defensible noise-floor measurement; '
            'do not interpret music or cymbals as tape hiss.')

    for base in (50, 60):
        tested = [w.get('mains', {}).get(base) or {} for w in windows]
        accepted = sum(int(x.get('count', 0)) for x in tested)
        weak = sum(int(x.get('weak', 0)) for x in tested)
        framecount = sum(int(x.get('frames', 0)) for x in tested)
        frequencies = [(harm, hz) for x in tested for harm, hz in x.get('freqs', [])]
        freqs_text = ', '.join(f'{f:.2f} Hz (×{harm})' for harm, f in frequencies[:7]) or 'none passed persistence gates'
        add('Likely power system',
            f'Excerpt-only comparison, {base} Hz family: {accepted} accepted / {weak} weak distinct harmonic tests '
            f'across {framecount} independent FFT blocks; measured candidate lines: {freqs_text}.')
    add('Likely power system', spans,
        'The older excerpt-based comparison is retained as a separate check. Within an excerpt, strong peaks require 12 dB prominence, 10 dB isolation, and a common implied fundamental in at least two independent blocks. The new whole-file harmonic comb, when available, determines the hum headline. Shared harmonics do not distinguish the two families.',
        sampled_sections=count)

    for name, target in [('525-line TV', 15734.26), ('625-line TV', 15625.0)]:
        candidates = [w.get('broadcast', {}).get(name) for w in windows]
        strong = [x for x in candidates if x and x.get('pass')]
        weak = [x for x in candidates if x and x.get('tentative') and not x.get('pass')]
        if strong or weak:
            best = max(strong or weak, key=lambda x:x.get('snr', 0))
            note = (f'{name}, reference {target:,.2f} Hz: observed {best["freq"]:,.2f} Hz '
                    f'(offset {best["freq"]-target:+.2f} Hz); prominence {best["snr"]:+.1f} dB; '
                    f'{len(strong)} strong / {len(weak)} tentative excerpt(s).')
        else:
            note = f'{name}, reference {target:,.2f} Hz: 0 qualifying peaks out of {count} excerpt(s).'
        add('Radio / TV signals', note)
    add('Radio / TV signals', f'Original Nyquist {fs/2:,.0f} Hz; search around 15,625 ±30 Hz and 15,734.26 ±30 Hz.',
        sampled_sections=count)

    pil = [w.get('broadcast', {}).get('FM stereo pilot') for w in windows]
    passed = [r for r in pil if r and r.get('pass')]
    maybe = [r for r in pil if r and r.get('tentative') and not r.get('pass')]
    add('FM stereo pilot', f'19,000 Hz reference: {len(passed)} strong and {len(maybe)} tentative '
        f'standard-screen peak observations across {count} excerpt(s); original Nyquist {fs/2:,.0f} Hz.',
        'The standard screen searches ±180 Hz of 19,000; the residual screen also tests stable two-second frames, isolation from neighbouring lines and cross-excerpt agreement.',
        sampled_sections=count, pilot_hits=len(passed), pilot_possible=len(maybe))

    whole = (metadata.get('extended_spectral_screen') or {}).get('notch') or {}
    if whole.get('frequency_hz') is not None:
        add('NDR-style 10 kHz dip', f"Whole-recording power-spectrum screen: {whole['frequency_hz']:,.1f} Hz, {whole['depth_db']:.2f} dB deep, {whole['matching_blocks']}/{whole['usable_blocks']} usable five-second blocks matched; {'qualified tentative observation' if whole.get('qualified') else 'did not qualify'}. Sampled excerpts below use the older independent detector.")
    shelf=(metadata.get('extended_spectral_screen') or {}).get('stationary_upper') or {}
    if shelf.get('level_spread_db') is not None:
        add('Audio bandwidth',f"Whole-recording 13–15 kHz shelf: {shelf['level_spread_db']:.2f} dB level spread, flatness {shelf['flatness']:.3f}, {shelf['matching_blocks']}/{shelf['usable_blocks']} usable blocks; mid-band spread {shelf['mid_spread_db']:.2f} dB. {'Stationary noise-like shelf' if shelf.get('qualified') else 'No qualifying stationary shelf'}. Not a measured musical bandwidth or reception-specific signature.")
    dips = [w.get('ndr') for w in windows if w.get('ndr') and w['ndr'].get('freq') is not None]
    detected = [d for d in dips if d.get('supported') or d.get('possible')]
    if dips:
        strongest = max(detected or dips, key=lambda r:r['depth_db']-r['control95'])
        centers = [float(d['freq']) for d in detected]
        add('NDR-style 10 kHz dip',
            f'Strongest candidate {strongest["freq"]:,.1f} Hz: sound level is '
            f'{strongest["depth_db"]:.2f} dB below the surrounding frequency bands; '
            f'comparison dips reach {strongest["control95"]:.2f} dB.',
            f'Dip seen in {strongest["occurrence"]*100:.1f}% of {strongest["frames"]} '
            f'five-second checks in the strongest section. '
            f'Neighbourhood tested: approximately {strongest["width_hz"]:.0f} Hz scale; '
            f'the weaker shoulder still rises by {strongest["bilateral_db"]:.2f} dB.',
            f'Locally qualifying dip candidates in {len(detected)}/{count} independent song excerpts before cross-excerpt consensus; '
            + (f'centre positions {min(centers):,.0f}–{max(centers):,.0f} Hz.'
               if centers else 'no excerpt met the repeatability and depth checks.'),
            notch_candidate_hz=round(strongest['freq'],2),
            notch_median_hz=round(float(sorted(centers)[len(centers)//2]) if len(centers)%2 else float((sorted(centers)[len(centers)//2-1]+sorted(centers)[len(centers)//2])/2) if centers else strongest['freq'],2),
            notch_depth_db=round(strongest['depth_db'],2),
            notch_occurrence_percent=round(strongest['occurrence']*100,1),
            notch_control_db=round(strongest['control95'],2),
            notch_width_hz=round(strongest['width_hz'],0),
            notch_sections=len(detected),
            notch_tested_sections=count)
    else:
        add('NDR-style 10 kHz dip',
            f'0 of {count} excerpts contained a qualifying two-sided 9.55–10.48 kHz dip. '
            f'Original maximum measurable frequency: {fs/2:,.0f} Hz.',
            notch_sections=0, notch_tested_sections=count)

    stereo = [w['stereo_corr'] for w in windows if w.get('stereo_corr') is not None]
    if stereo:
        import numpy as np
        median = float(np.median(stereo))
        add('Stereo format',
            f'Decoded {metadata.get("channels")} source channel(s). Across {len(stereo)} excerpt(s), '
            f'left/right Pearson correlation median r={median:+.4f}, range [{min(stereo):+.4f}, {max(stereo):+.4f}].',
            stereo_median_corr=round(median, 4), stereo_min_corr=round(min(stereo), 4),
            stereo_max_corr=round(max(stereo), 4))
    else:
        add('Stereo format', f'{metadata.get("channels")} source channel(s); '
            f'no valid cross-channel Pearson correlation in {count} excerpt(s).')

    phase = found.get('Stereo phase / delay', {})
    band = phase.get('metrics', {}).get('band_corr', {})
    if isinstance(band, dict) and band:
        add('Stereo phase / delay',
            'Phase-band L/R zero-lag correlations: ' + ', '.join(
                f'{name} {value:+.3f}' if isinstance(value, (float, int)) else f'{name} unavailable'
                for name, value in band.items()) + '.',
            f'Stereo analysis is computed at 11,025 Hz with ±4 ms lag search (0.091 ms sample resolution).')
    else:
        add('Stereo phase / delay', f'{count} excerpt(s); source channels: {metadata.get("channels")}; '
            'no measured band-by-band cross-channel phase was accepted.')

    periods = [w['wow'] for w in windows if w.get('wow')]
    if periods:
        best = max(periods, key=lambda x: x.get('prominence_db', 0))
        add('Wow and flutter',
            f'{len(periods)}/{count} excerpts had a trackable reference; strongest reported '
            f'{best["rate_hz"]:.3f} Hz pitch-modulation rate, RMS wobble {best["rms_cents"]:.2f} cents; '
            f'peak modulation {best["modulation_amplitude_cents"]:.2f} cents.',
            f'Wobble spectrum tests 0.3–30 Hz, with 0.556 / 0.750 / 1.300 Hz rotation benchmarks.')
    else:
        add('Wow and flutter', f'0/{count} excerpts provided a confirmed, stable reference tone '
            '(power hum / TV scanning / FM pilot) suitable for phase tracking.',
            'A lack of a reference prevents measurement; it is not evidence that the recording has zero flutter.')

    tunes = [w.get('tuning') or {} for w in windows]
    tuned = [t for t in tunes if _safe_number((t.get('metrics') or {}).get('votes', 0)) > 0]
    if tuned:
        best = max(tuned, key=lambda x:x['metrics']['votes'])
        m = best['metrics']
        add('Pitch / musical tuning',
            f'Tuning test: {m.get("votes", "?")} spectral-peak votes over {m.get("frames", "?")} pitched STFT frames '
            f'from {m.get("notes", "?")} note bins; best ±13-cent cluster contains {_safe_number(m.get("fraction"))*100:.1f}% of votes.',
            'Reference convention A=440 Hz, 12-tone equal temperament; this is not a guaranteed original pitch.')
    else:
        detail = ', '.join(t.get('detail', '')[:100] for t in tunes[:2] if t.get('detail'))
        add('Pitch / musical tuning', f'{count} excerpts examined for stable pitches between 145 and 1,800 Hz; '
            f'no accepted multi-note pitch cluster. {detail}')

    references = reference_candidates(windows)
    if references:
        add('Playback speed',
            f'{len(references)} distinct reference family/families qualified: ' + ', '.join(
                f'{x["kind"]} observed {x["observed"]:,.3f} Hz / nominal {x["nominal"]:,.3f} Hz '
                f'({x["sections"]} supporting excerpt(s))' for x in references[:5]) + '.',
            'Frequency references are weighted alongside available rotation and tuning measurements.',
            reference_families=len(references))
    else:
        add('Playback speed',
            f'0 confirmed frequency-reference families in {count} excerpts. '
            'Checked 50/60 Hz hum harmonics, 15,625/15,734.26 Hz TV lines and 19,000 Hz FM pilot.',
            'Available rotation and tuning measurements are weighted together when they agree.',
            reference_families=0)

    bands = [w['bandwidth_feature'] for w in windows if w.get('bandwidth_feature')]
    if bands:
        limits = [x['range_khz'] for x in bands]
        drops = [x['drop_db'] for x in bands if x.get('drop_db') is not None]
        add('Likely audio source',
            f'Estimated filter edge or spectral reach {min(limits):.1f}–{max(limits):.1f} kHz '
            f'across {len(bands)} sections; ' +
            (f'FM-filter comparator median {sorted(drops)[len(drops)//2]:+.1f} dB.' if drops else 'FM-filter comparator unavailable.'),
            bandwidth_min_khz=round(min(limits), 1), bandwidth_max_khz=round(max(limits), 1))

    # One line per sampled excerpt: actual observations and test availability.
    for i,(w,(start,length)) in enumerate(zip(windows,intervals),1):
        loc=f'Excerpt {i}, {start:.2f}–{start+length:.2f} s'
        for base in (50,60):
            r=(w.get('mains') or {}).get(base) or {}
            freqs=', '.join(f'{hz:.3f} Hz (×{h})' for h,hz in r.get('freqs',[])) or 'none accepted'
            add('Likely power system',f'{loc}: {base} Hz family, {r.get("count",0)} coherent and {r.get("weak",0)} weak candidates; measured lines {freqs}.')
        for name,key in [('525-line TV','Radio / TV signals'),('625-line TV','Radio / TV signals'),('FM stereo pilot','FM stereo pilot')]:
            r=(w.get('broadcast') or {}).get(name)
            if r:
                add(key,f'{loc}: {name} candidate {r["freq"]:,.2f} Hz; {r["snr"]:.1f} dB above nearby spectrum; {r["relative"]:.1f} dB relative to signal power; persistence {"yes" if r.get("persistent") else "no"}; passed {"yes" if r.get("pass") else "no"}.')
            elif name=='FM stereo pilot' and (w.get('broadcast') or {}).get('FM residual screen'):
                q=w['broadcast']['FM residual screen']
                add(key,f'{loc}: sensitive screen {q["freq"]:,.2f} Hz, {q["level_dbfs"]:.1f} dBFS, {q["snr"]:.1f} dB prominence, {q.get("isolation_db",0):.1f} dB isolation, {q["matching_frames"]}/{q["frames"]} frames; {"qualified locally" if q["residual_qualified"] else "unqualified trace"}.')
            else:
                add(key,f'{loc}: {name}, no qualifying candidate retained (or insufficient original bandwidth).')
        r=w.get('ndr') or {}
        if r.get('freq') is not None:
            add('NDR-style 10 kHz dip',f'{loc}: candidate {r["freq"]:.2f} Hz; depth {r["depth_db"]:.2f} dB; occurrence {100*r["occurrence"]:.0f}%; two-sided depth {r["bilateral_db"]:.2f} dB; comparator {r["control95"]:.2f} dB; qualifying {"yes" if r.get("possible") or r.get("supported") else "no"}.')
        else: add('NDR-style 10 kHz dip',f'{loc}: no measurable dip retained.')
        b=w.get('bandwidth_feature') or {}
        if b:
            delta=b.get('drop_db'); delta_text=f'{delta:.1f} dB' if delta is not None else 'unavailable'
            fm=b.get('fm_edge_khz'); am=b.get('am_edge_khz'); high=b.get('upper_band_db_relative')
            fmt=lambda v: 'unavailable' if v is None else f'{v:.2f}'
            add('Audio bandwidth',f'{loc}: edge/reach {b["range_khz"]:.2f} kHz; FM edge {fmt(fm)} kHz ({fmt(b.get("fm_edge_drop_db"))} dB decline); AM edge {fmt(am)} kHz ({fmt(b.get("am_edge_drop_db"))} dB decline); broad high-band energy {fmt(high)} dB relative to mid-band, broad content {"yes" if b.get("broad_high_content") else "no"}.')
        else: add('Audio bandwidth',f'{loc}: range not measurable.')
        ph=(w.get('phase') or {}).get('metrics') or {}
        if ph.get('delay_ms') is not None:
            add('Stereo phase / delay',f'{loc}: L/R delay {ph["delay_ms"]:+.4f} ms; zero-lag correlation {ph.get("zero_corr")}; aligned correlation {ph.get("aligned_corr")}; level difference {ph.get("level_difference_db")} dB.')
        tu=(w.get('tuning') or {}).get('metrics') or {}
        if tu.get('deviation_cents') is not None:
            add('Pitch / musical tuning',f'{loc}: {tu["deviation_cents"]:+.1f} cents; {tu.get("votes")} peaks, {tu.get("notes")} note bins, {100*tu.get("fraction",0):.1f}% of votes in the cluster; conditional correction {tu.get("hypothetical_correction_percent"):+.2f}%.')
        else: add('Pitch / musical tuning',f'{loc}: {(w.get("tuning") or {}).get("detail","No accepted tuning estimate.")}')

    age = found.get('Digital file history', {})
    facts = age.get('facts', {})
    add('Digital file history', common, spans,
        f'Digital-file rate: {bitrate} kbps; encoder: {facts.get("encoder") or "not tagged"}; '
        f'encode date tag: {facts.get("encoding_date") or "not found"}; '
        f'tagging date: {facts.get("tagging_date") or "not found"}.',
        'Song release/year tags are not file creation timestamps.',
        sampled_sections=count)

    embedded = found.get('Embedded metadata') or {}
    entries = [_safe_tag(e) for e in (embedded.get('tags') or []) if e is not None]
    add('Embedded metadata',
        f'{len(entries)} readable, distinct text fields; Mutagen parser: {embedded.get("parser", "unknown")}; '
        f'{embedded.get("artwork_items",0)} artwork attachments skipped.',
        *[f'{e["field"]} [{e["source"]}]: {e["value"][:200]}' for e in entries[:14]],
        'Tags may be added or changed after recording; none is an authenticated artist match.')

    rds = found.get('RDS / RadioText') or {}
    m = rds.get('metrics') or {}
    add('RDS / RadioText',
        f'Original sample rate {fs:,} Hz; Nyquist {fs/2:,.1f} Hz. On-air RDS subcarrier nominal 57,000 Hz; '
        'a complete MPX capture needs at least 128,000 samples/s.',
        f"RDS text fields embedded as file tags: {m.get('tagged_rds_fields',0)}; "
        f"validated RDS decoder groups: {m.get('rds_groups',0)}.",
        *[f'Decoded {_field_text(k,70)}: {_field_text(v)}' for k,v in ((rds.get('decoded') or {}) if isinstance(rds.get('decoded'), dict) else {}).items()],
        'An ordinary audio file, even one with a 19 kHz pilot trace, does not contain decodable 57 kHz RDS.')
    return rows


def enrich_findings(rows, windows, metadata, intervals):
    """Extra descriptions must never be a reason to lose measured results.

    Known irregular tag representations (numbers/dates/missing labels) are
    normalized above. An unexpected remaining problem is logged and only the
    optional explanatory notes, never the actual signal measurements, degrade.
    """
    try:
        return _enrich_findings_inner(rows, windows, metadata, intervals)
    except (TypeError, ValueError, KeyError, AttributeError, OverflowError) as exc:
        LOGGER.exception("Enriching descriptions failed (%s)",type(exc).__name__)
        # Keep useful file-specific baseline measurements on any result that
        # reached this point before an unusual metadata structure intervened.
        count=len(windows)
        length=sum(_safe_number(d) for _,d in intervals)
        for _,item in rows:
            if not isinstance(item,dict):
                continue
            notes=item.setdefault('observations',[])
            if not notes:
                notes.append(f'{count} excerpts, {length:.1f} s analyzed; ' +
                             f'{metadata.get("input_rate", "?")} Hz file sample rate; ' +
                             f'{metadata.get("channels", "?")} file channel(s).')
        return rows
