"""Bounded, evidence-first audio-forensic measurements for AudioCheQ.

A playback-speed *offset* requires a calibrated reference at the correct point
in the signal chain. Musical tuning and mechanical pitch variation are clues,
not proof that a recording was transferred at the wrong speed.
"""
from __future__ import annotations

import math
import numpy as np
from scipy import signal
from spectral_fingerprints import matching_cluster
from origin_fusion import record_speed_reference

FS = 44100


def _safe_corr(a, b):
    a = np.asarray(a, np.float64)
    b = np.asarray(b, np.float64)
    aa = a - np.mean(a)
    bb = b - np.mean(b)
    norm = float(np.linalg.norm(aa) * np.linalg.norm(bb))
    return float(np.dot(aa, bb) / norm) if norm > 1e-10 else None


def stereo_phase(audio, channels=2):
    """Channel correlation, polarity, and short fixed interchannel offset.

    Does not purport to identify tape azimuth from a single file: fixed delay,
    polarity, stereo mixing and codec processing have many possible causes.
    """
    if channels == 1 or audio.ndim != 2 or audio.shape[1] < 2:
        return {'result': 'Single-channel file', 'certainty': 'Not measurable',
                'detail': 'The uploaded file is mono; interchannel phase or delay cannot be measured.'}
    x = np.asarray(audio[:FS*9], np.float64)
    a = signal.resample_poly(x[:, 0], 1, 4)
    b = signal.resample_poly(x[:, 1], 1, 4)
    fs = FS/4
    rms_a = float(np.sqrt(np.mean(a*a)))
    rms_b = float(np.sqrt(np.mean(b*b)))
    if min(rms_a, rms_b) < 2e-6:
        return {'result': 'Channel too quiet', 'certainty': 'Not measurable',
                'detail': 'At least one channel was too quiet for meaningful phase comparison.'}
    zero_corr = _safe_corr(a, b)
    # Fixed-delay measurement works best on the 150-4500 Hz shared audio band.
    sos = signal.butter(3, [150, 4500], btype='bandpass', fs=fs, output='sos')
    aa = signal.sosfiltfilt(sos, a)
    bb = signal.sosfiltfilt(sos, b)
    aa -= aa.mean(); bb -= bb.mean()
    norm = float(np.linalg.norm(aa) * np.linalg.norm(bb))
    if norm < 1e-10:
        return {'result': 'Insufficient shared signal', 'certainty': 'Not measurable',
                'detail': 'No usable common 150–4500 Hz signal was found.'}
    maxlag = int(fs * .004)
    # fftconvolve, then evaluate a small lag range: bounded 9 s section.
    cross = signal.correlate(aa, bb, method='fft', mode='full')
    center = len(bb)-1
    nearby = cross[center-maxlag:center+maxlag+1] / norm
    lag = int(np.argmax(np.abs(nearby))) - maxlag
    aligned = float(nearby[lag+maxlag])
    delay_ms = lag * 1000 / fs
    bands = {}
    for name, low, high in [('Bass',80,450),('Mid',450,2000),('High',2000,4500)]:
        flt = signal.butter(3,[low,high],btype='bandpass',fs=fs,output='sos')
        bands[name] = _safe_corr(signal.sosfiltfilt(flt,a),signal.sosfiltfilt(flt,b))
    midside = 20*math.log10((np.sqrt(np.mean((a-b)**2))+1e-12) /
                            (np.sqrt(np.mean((a+b)**2))+1e-12))
    level_difference = 20*math.log10((rms_a+1e-12)/(rms_b+1e-12))
    aligned_abs=abs(aligned)
    if zero_corr is not None and zero_corr < -.96 and abs(delay_ms)<.25:
        label,certainty='Possible polarity reversal','Possible'
    elif aligned_abs > .90 and abs(delay_ms) >= .18 and abs(delay_ms)<=3.5:
        label,certainty='Possible channel delay','Possible'
    elif zero_corr is not None and zero_corr > .997:
        label,certainty='Nearly identical channels','High'
    elif zero_corr is not None and zero_corr < -.6:
        label,certainty='Strong opposite-phase content','Possible'
    else:
        label,certainty='Distinct stereo channels','High'
    detail = (f'Zero-lag Pearson r={zero_corr:+.3f}; strongest absolute cross-correlation '
              f'within ±4 ms is {aligned:+.3f} at {delay_ms:+.3f} ms (positive means '
              'left-channel content follows right in this convention). '
              f'L/R RMS level difference {level_difference:+.1f} dB; side/mid ratio '
              f'{midside:+.1f} dB. Band-limited zero-lag r: ' +
              ', '.join(f'{k} {v:+.2f}' if v is not None else f'{k} n/a' for k,v in bands.items()) +
              '. A fixed delay can come from processing, microphone placement or transfer; '
              'it is not by itself evidence of cassette azimuth or the original mix.')
    return {'result':label, 'certainty':certainty, 'detail':detail,
            'metrics':{'zero_corr':round(zero_corr,4) if zero_corr is not None else None,
                       'aligned_corr':round(aligned,4), 'delay_ms':round(delay_ms,4),
                       'level_difference_db':round(level_difference,2),
                       'side_mid_db':round(midside,2),
                       'band_corr':{k:(round(v,3) if v is not None else None) for k,v in bands.items()},
                       'lag_samples':lag, 'lag_rate':fs}}


def _refined_peak(f, p, idx):
    """Quadratic interpolation of the log power peak within a three-bin FFT."""
    if idx < 1 or idx+1 >= len(p):
        return float(f[idx])
    q = np.log(np.maximum(p[idx-1:idx+2],1e-22))
    den = float(q[0]-2*q[1]+q[2])
    off = 0.5 * float(q[0]-q[2])/den if abs(den) > 1e-9 else 0.0
    return float(f[idx]+np.clip(off,-1,1)*(f[1]-f[0]))


def pitch_tuning(audio):
    """Estimate consistent semitone-grid displacement relative to A440.

    A musical *tuning* estimate, not a verified speed estimate.  Distinct notes
    must vote for one offset; transient/noise-only material is rejected.
    """
    if len(audio) < FS*6:
        return {'result':'No reliable tuning clue','certainty':'Not measurable',
                'detail':'At least six seconds are needed for a tuning-distribution screen.'}
    y = np.mean(audio[:FS*18],axis=1,dtype=np.float64) if audio.ndim==2 else np.asarray(audio[:FS*18],float)
    y = signal.resample_poly(y,1,4)
    fs=FS/4
    nfft=8192
    f,t,z=signal.stft(y,fs=fs,nperseg=nfft,noverlap=nfft-2205,boundary=None,padded=False)
    band = (f>=145)&(f<=1800)
    freqs = f[band]
    mag = np.abs(z[band])
    if mag.size == 0 or len(t)<10:
        return {'result':'No reliable tuning clue','certainty':'Not measurable',
                'detail':'There were insufficient resolved pitched frames.'}
    db = 20*np.log10(np.maximum(mag,1e-12))
    candidates=[]
    used_frames=0
    unique_notes=set()
    # Two peaks closer than 19Hz are treated as a single partial.
    for col in range(db.shape[1]):
        frame=db[:,col]
        floor=float(np.percentile(frame,45))
        ids,_=signal.find_peaks(frame,distance=14,prominence=7,height=floor+13)
        if not len(ids):
            continue
        ids=sorted(ids,key=lambda ix:frame[ix],reverse=True)[:7]
        votes=[]
        for ix in ids:
            global_index=int(np.flatnonzero(band)[ix])
            hz=_refined_peak(f,np.abs(z[:,col])**2,global_index)
            if hz<=0:continue
            note=69+12*math.log2(hz/440)
            nearest=int(round(note))
            cents=(note-nearest)*100
            # Avoid minor peaks and extreme tails very close to +/-50c.
            if abs(cents)>=49:continue
            votes.append((float(cents),nearest))
        if votes:
            used_frames+=1
            candidates.extend(votes)
            unique_notes.update(note for _,note in votes)
    if used_frames<9 or len(candidates)<35 or len(unique_notes)<3:
        return {'result':'No reliable tuning clue','certainty':'Not measurable',
                'detail':f'Insufficient stable tonal evidence: {used_frames} pitched frames and {len(unique_notes)} distinct semitone bins.'}
    offsets=np.array([x[0] for x in candidates])
    # A histogram tests *concentration* instead of forcing a best offset on noise.
    bins=np.arange(-50,51,5)
    counts,_=np.histogram(offsets,bins=bins)
    smooth=np.convolve(counts,np.array([.25,.5,.25]),mode='same')
    center=float((bins[np.argmax(smooth)]+bins[np.argmax(smooth)+1])/2)
    nearby=abs(offsets-center)<=13
    fraction=float(np.mean(nearby))
    if fraction < .43 or int(nearby.sum())<32:
        return {'result':'Tuning not coherent','certainty':'Unclear',
                'detail':f'{len(offsets)} spectral-peak votes across {used_frames} frames had no concentrated semitone-grid offset (best 13-cent cluster {fraction*100:.0f}%).',
                'metrics':{'offsets_cents':np.histogram(offsets,bins=np.arange(-50,55,5))[0].tolist(), 'bins_cents':np.arange(-47.5,50,5).tolist(), 'fraction':round(fraction,3)}}
    deviation=float(np.median(offsets[nearby]))
    deviation=round(deviation,1)
    # Detuning may be deliberate or instrument-specific: never report actual speed.
    if abs(deviation)<9:
        label='Near A440 tuning'
    elif deviation<0:
        label=f'~{abs(deviation):.0f} cents flat'
    else:
        label=f'~{deviation:.0f} cents sharp'
    hypothetical_pct=(2**(-deviation/1200)-1)*100
    detail=(f'{len(offsets)} resolved spectral-peak votes in {used_frames} pitched STFT frames '
            f'from {len(unique_notes)} semitone bins; {fraction*100:.0f}% fall within ±13 cents '
            f'of the strongest five-cent offset cluster. Median estimated displacement '
            f'{deviation:+.1f} cents from equal temperament at A=440 Hz. '
            f'If a uniform tape/disc speed error ALONE caused this, the mathematical '
            f'correction would be {hypothetical_pct:+.2f}% in playback rate. '
            'However altered tuning, temperament, vibrato, harmonics and other musical '
            'effects can create the same offset. Do not treat this as verified wrong speed.')
    return {'result':label,'certainty':'Tentative' if abs(deviation)>=9 else 'Possible',
            'detail':detail,
            'metrics':{'deviation_cents':deviation, 'hypothetical_correction_percent':round(hypothetical_pct,2),
                       'votes':len(offsets),'frames':used_frames,'notes':len(unique_notes),
                       'fraction':round(fraction,3),
                       'bins_cents':np.arange(-47.5,50,5).tolist(),
                       'offsets_cents':counts.tolist()}}


def _best_channel(audio, center_hz):
    if audio.ndim != 2 or audio.shape[1] == 1: return np.asarray(audio, np.float64).reshape(-1)
    test = [audio[:,0],audio[:,1]]
    strengths=[]
    for s in test:
        f,p = signal.welch(s,fs=FS,nperseg=min(len(s),FS*2))
        mask=abs(f-center_hz)<5
        strengths.append(float(np.max(p[mask])) if np.any(mask) else 0)
    return np.asarray(test[int(np.argmax(strengths))],np.float64)


def track_reference_tone(audio, center_hz, nominal_hz, snr_db, *, musical_short=False):
    """Demodulate a corroborated line and measure *variation*, not overall speed.

    Complex downconversion to 0 Hz, decimation to 300 Hz, and phase derivative
    provide sub-FFT-bin frequency tracking. Lock only to a tone already screened
    as present and persistent by the separate spectral detector.
    """
    if len(audio)<FS*(3 if musical_short else 6) or snr_db<13 or center_hz>=FS/2-100:
        return None
    x=_best_channel(audio[:FS*18],center_hz)
    n=np.arange(len(x))
    base=signal.resample_poly(x * np.exp(-2j*np.pi*center_hz*n/FS),1,147)
    fs=300
    # +/- 40 Hz search around a stable reference; remove out-of-band music.
    sos=signal.butter(4,38,fs=fs,output='sos')
    base=signal.sosfiltfilt(sos,base)
    mag=np.abs(base)
    if np.median(mag)<1e-7 or np.mean(mag>=max(np.median(mag)*.25,1e-7))<.85:
        return None
    inst = center_hz + np.gradient(np.unwrap(np.angle(base)))*fs/(2*np.pi)
    # The smoothed derivative resolves 0.5-30 Hz modulation.
    inst=signal.savgol_filter(inst,5,2)
    # Suppress filtering boundaries and any remaining transient frames.
    trim=round(fs*.35) if musical_short else fs
    inst=inst[trim:-trim]
    if len(inst)<fs*(2.2 if musical_short else 4) or not np.all(np.isfinite(inst)):
        return None
    center=float(np.median(inst))
    cents=1200/np.log(2)*(inst-center)/center
    cents=cents - np.mean(cents)
    rms=float(np.sqrt(np.mean(cents*cents)))
    f,p=signal.welch(cents,fs=fs,nperseg=min(len(cents),4096),scaling='spectrum')
    # Separate slow wow and faster flutter. A weak mains line is unsuitable
    # for confident high-rate modulation; keep that result explicitly unavailable.
    band_metrics={}
    for name,lo,hi in [('slow',.3,6),('fast',6,25)]:
        if name=='fast' and (nominal_hz<500 or snr_db<18):
            continue
        mask=(f>=lo)&(f<hi)
        if not mask.any():continue
        ids=np.flatnonzero(mask); idx=ids[int(np.argmax(p[ids]))]
        # Welch Hann spectrum has 1.5-bin equivalent noise bandwidth.
        band_rms=float(np.sqrt(max(0,np.sum(p[mask])/1.5)))
        local=mask & (abs(f-f[idx])>.24)
        prominence_band=float(10*np.log10((p[idx]+1e-15)/(np.median(p[local])+1e-15))) if local.any() else 0.
        band_metrics.update({name+'_rms_cents':round(band_rms,3),name+'_peak_hz':round(float(f[idx]),3),name+'_prominence_db':round(prominence_band,1)})
    band_metrics['valid_fast_band_hz']='6–25 Hz' if 'fast_rms_cents' in band_metrics else None
    useful=(f>=.3)&(f<=25)
    # Top periodic component across the whole wow+flutter band.
    region=np.flatnonzero(useful)
    if not len(region): return None
    i=region[int(np.argmax(p[region]))]
    peak_hz=float(f[i]); peak_power=float(p[i]);
    near=(f>=.3)&(f<=30)&(abs(f-peak_hz)>.24)
    floor=float(np.median(p[near])) if np.any(near) else 1e-12
    prominence=10*np.log10((peak_power+1e-15)/(floor+1e-15))
    amplitude=float(np.sqrt(max(0,2*peak_power)))
    # Confidence gates matter: a single FFT wiggle in noise is not wow.
    periodic=bool(prominence>=12 and amplitude>=.65 and rms>=.50)
    if periodic and .3<=peak_hz<6:
        classification='Periodic wow'
    elif periodic and 6<=peak_hz<=25 and 'fast_rms_cents' in band_metrics:
        classification='Possible flutter'
    elif rms>=1.4:
        classification='Pitch drift / instability'
    else:
        classification='No clear wobble'
    return {'result':classification,'certainty':'Possible' if periodic else 'Tentative' if rms>=1.4 else 'Not detected',
            'rms_cents':round(rms,2), 'rate_hz':round(peak_hz,3),
            'modulation_amplitude_cents':round(amplitude,2),
            'prominence_db':float(round(float(prominence),1)),'tone_hz':round(center,3),
            'nominal_hz':round(nominal_hz,3), **band_metrics,
            'detail':(f'A tracked reference tone at {center:.3f} Hz (nominal {nominal_hz:,.2f} Hz) '
                      f'showed {rms:.2f} cents RMS short-term pitch variation. '
                      f'Strongest 0.3–25 Hz frequency-modulation component: {peak_hz:.2f} Hz, '
                      f'{amplitude:.2f} cents peak amplitude, {prominence:.1f} dB above other modulation rates. '
                      'Wow refers to slower speed fluctuations (below ~6 Hz); flutter is faster. '
                      'A clear peak near 0.556 / 0.750 / 1.300 Hz may be compatible with '
                      '33⅓ / 45 / 78 RPM eccentricity, but vibrato or electrical frequency '
                      'variation can mimic a wobble. This only describes the sampled segment.'),
            'curve_seconds':(np.arange(0,len(cents),15)/fs+trim/fs).round(3).tolist(),
            'curve_cents':cents[::15].round(3).tolist(),
            'mod_freq_hz':f[useful][::2].round(4).tolist(),
            'mod_power_db':(10*np.log10(np.maximum(p[useful][::2],1e-14))).round(3).tolist()}


def power_assessment(windows):
    """Distinguish a tentative preference from coherent electrical evidence."""
    candidates=[]
    for base in (50,60):
        sections=[w.get('mains',{}).get(base) or {} for w in windows]
        verified=[]
        for item in sections:
            peaks=item.get('verified_freqs',item.get('freqs',[]))
            roots=[float(f)/h for h,f in peaks if h>0]
            if item.get('count',0)>=2 and len(roots)>=2 and max(roots)-min(roots)<=.20:
                verified.append(float(np.median(roots)))
        # A common base across separated excerpts, not just any nearby peaks.
        center=float(np.median(verified)) if verified else None
        coherent=sum(abs(v-center)<=.12 for v in verified) if verified else 0
        if len(verified)>1 and coherent<2:coherent=0
        total=sum(2*s.get('count',0)+s.get('weak',0) for s in sections)
        strength=sum(s.get('snr',0) for s in sections)
        score=total+min(strength,500)/30+coherent*5 if total else 0
        candidates.append({'base':base,'coherent_sections':coherent,'total':total,'strength':strength,'score':score,'sections':sections})
    top,rival=sorted(candidates,key=lambda c:c['score'],reverse=True)
    metrics={'families':[{'base_hz':c['base'],'score':round(c['score'],2),'coherent_sections':c['coherent_sections'],'measured_peaks':[list(p) for sec in c['sections'] for p in sec.get('freqs',[])]} for c in candidates]}
    # A negligible tie is not a meaningful preference; otherwise always offer a tentative lead.
    if top['score']==0 or top['score']-rival['score']<max(.05,.015*top['score']):
        return {'result':'Uncertain','certainty':'Unclear','detail':'Neither family has a distinguishable advantage from measured narrow peaks.','selected_hum_hz':None,'speed_reference_hz':None,'metrics':metrics}
    base=top['base']; coherent=top['coherent_sections']
    clear=coherent>=3 and rival['score']<.4*top['score']
    likely=coherent>=2 and rival['score']<.75*top['score']
    # Legacy callers may supply already qualified synthetic evidence; a single
    # real excerpt is tentative, even with internally coherent harmonics.
    certainty='Strong' if clear else 'Possible' if likely else 'Tentative'
    region='50 Hz (Europe / Asia)' if base==50 else '60 Hz (North America and others)'
    peaks=[f for sec in top['sections'] for _,f in sec.get('freqs',[])]
    examples=', '.join(f'{f:.2f}' for f in list(dict.fromkeys(peaks))[:8])
    detail=f"Measured evidence favours {base} Hz (relative evidence indices {top['score']:.2f} vs {rival['score']:.2f}). Peaks: {examples or 'none'} Hz. Coherent harmonic evidence in {coherent}/{len(windows)} excerpts. "
    if not likely and not clear:detail+='Tentative preference only; musical energy or noise can explain the peaks. Not used as a playback-speed reference. '
    detail+='Geographic labels are examples only; electrical interference may enter at any recording or copying stage.'
    return {'result':('Tentative ' if certainty=='Tentative' else 'Likely ' if certainty=='Possible' else 'Clear ')+region,'certainty':certainty,'detail':detail,'selected_hum_hz':base,'speed_reference_hz':base if likely or clear else None,'metrics':metrics}


def reference_candidates(windows, selected_hum="auto"):
    """Collect *corroborated* observations; conflicting references stay separate."""
    out=[]
    for name,nominal in [('FM stereo pilot',19000.0),('525-line TV',15734.26),('625-line TV',15625.0)]:
        good=[w['broadcast'][name] for w in windows if w.get('broadcast',{}).get(name) and
              w['broadcast'][name].get('pass') and (name=='FM stereo pilot' or w['broadcast'][name].get('relative',0)>=-85)]
        if good:
            original_count=len(good)
            good=matching_cluster(good,3.)
            if original_count>1 and len(good)<2:continue
            # TV candidates close to both 525/625 are not distinct standards;
            # only choose the confirmed signal family from the detector.
            freqs=[float(r['freq']) for r in good]
            out.append({'kind':name,'nominal':nominal,'observed':float(np.median(freqs)),
                        'prominence_db':float(np.median([r['snr'] for r in good])),
                        'sections':len(good),'spread_percent':100*(max(freqs)-min(freqs))/nominal,'reference_grade': 3 if name=='FM stereo pilot' else 2})
    if selected_hum == "auto":
        selected_hum=power_assessment(windows)["speed_reference_hz"]
    if any((w.get("mains",{}).get(selected_hum) or {}).get("method")=="independent-v353" for w in windows) and power_assessment(windows)["speed_reference_hz"]!=selected_hum:
        selected_hum=None
    for nominal in (selected_hum,) if selected_hum in (50,60) else ():
        good=[]
        for w in windows:
            s=w.get('mains',{}).get(nominal,{})
            if s.get('count',0)<2:continue
            actual=[float(hz)/harm for harm,hz in s.get('verified_freqs',s.get('freqs',[])) if harm>0]
            if len(actual)>=2 and max(actual)-min(actual)<=.20:
                good.append((float(np.median(actual)),s['snr']))
        if good:
            out.append({'kind':f'{nominal} Hz hum','nominal':float(nominal),
                        'observed':float(np.median([o for o,_ in good])),
                        'prominence_db':float(np.median([snr for _,snr in good])),
                        'sections':len(good),'spread_percent':100*(max(o for o,_ in good)-min(o for o,_ in good))/nominal,'reference_grade':1})
    return out


def shared_tuning(windows, tuning=None):
    """Same observed pitch candidate for speed and musical panels."""
    pitch=tuning or {}; pm=pitch.get('metrics') or {}
    if pm.get('deviation_cents') is not None:return pitch
    local=[w.get('tuning') or {} for w in windows]
    local=[x for x in local if (x.get('metrics') or {}).get('deviation_cents') is not None]
    if not local:return pitch
    best=max(local,key=lambda x:(x['metrics'].get('votes',0),x['metrics'].get('fraction',0)))
    return {**best,'result':best['result']+' (local estimate)','certainty':'Tentative','metrics':{**best['metrics'],'local_only':True},'detail':'Excerpts disagree; strongest local tuning cluster only. '+best.get('detail','')}


def speed_assessment(windows, tuning=None, rotation=None, additional_refs=None, *, selected_hum="auto", base_refs=None):
    """Independent speed tests. RPM is conditional on the nominal disc interpretation.

    Group compatible physical offsets first; musical tuning is a fallback only.
    Never feed the speed estimate back into RPM detection or origin scoring.
    """
    if selected_hum == "auto":
        selected_hum=power_assessment(windows)["speed_reference_hz"]
    if base_refs is None:
        base_refs=reference_candidates(windows, selected_hum=selected_hum)
    # Never introduce a hum reference from the wider search or a second family.
    added=[r for r in (additional_refs or []) if "hum" not in r["kind"].lower() and not any(v['kind']==r['kind'] for v in base_refs)]
    refs = sorted(base_refs+added,
                  key=lambda r:(r['reference_grade'],r['sections'],r['prominence_db']),reverse=True)
    candidates=[]
    def candidate(kind, basis, ratio, evidence, certainty, **extra):
        if not math.isfinite(ratio) or ratio<=0:return None
        out={'kind':kind,'basis':basis,'speed_ratio':ratio,
             'speed_error_percent':round(100*(ratio-1),3),
             'correction_percent':round(100*(1/ratio-1),3),
             'pitch_offset_cents':round(1200*math.log2(ratio),2),
             'evidence':evidence,'certainty':certainty,**extra}
        candidates.append(out)
        return out
    for r in refs:
        family = 'hum' if 'hum' in r['kind'] else 'tv' if 'TV' in r['kind'] else 'fm'
        repeated = r['sections'] >= 2
        weight = {'fm': 8 if repeated else 6, 'tv': 7 if repeated else 5,
                  'hum': 3 if repeated else 2}[family]
        # Late electrical interference often sits exactly at nominal speed.
        if family == 'hum' and abs(r['observed']/r['nominal']-1) <= .002:
            weight *= .75
        if r.get('conditional'):weight=0.75
        if r.get('spread_percent', 0) > .2:
            weight *= .5
        candidate(r['kind'],'technical_reference',r['observed']/r['nominal'],
                  f"{r['observed']:.3f} / {r['nominal']:.3f} Hz; {r['sections']} excerpt(s), {r['prominence_db']:.1f} dB prominence; {r.get('spread_percent',0):.2f} percentage-point spread",
                  'Possible' if r['sections']>=2 else 'Tentative',observed_hz=round(r['observed'],3),nominal_hz=r['nominal'],sections=r['sections'],
                  family=family,weight=weight,tolerance=.2,precision=1.0 if family!='hum' else .5,conditional=bool(r.get('conditional')),corroborated_by=r.get('corroborated_by'))
    rot=rotation or {}; rm=rot.get('metrics') or {}; nominal=rot.get('nominal_rpm') or rm.get('nominal_rpm')
    measured=rm.get('measured_rpm'); rpm_test=None
    if record_speed_reference(rot) and not rot.get('local_rotation_only'):
        fits=[x for x in rot.get('click_matches',[]) if x.get('rpm')==nominal and not x.get('rhythm_like') and isinstance(x.get('measured_rpm'),(int,float)) and x['measured_rpm']>0]
        values=[x['measured_rpm'] for x in fits] or [measured]
        spread=100*(max(values)-min(values))/nominal
        weak=bool(not fits or rot.get('display_only_guess') or rot.get('certainty') not in ('High','Strong','Possible') or spread>.75 or any(x.get('tentative_fit') or x.get('rhythm_like') or x.get('ambiguous') for x in fits))
        other_rpms=[(rot.get(k) or {}).get('measured_rpm') for k in ('surface_rotation','event_rotation')]
        rotation_conflict=any(isinstance(v,(int,float)) and v>0 and abs(measured/v-1)>.02 for v in other_rpms)
        weak=weak or rotation_conflict or any(x.get('rpm')!=nominal for x in rot.get('click_matches',[]))
        evidence=(f"{measured:.3f} measured / {nominal:.3f} nominal RPM; {len(fits)} matching excerpt(s); "
                  f"{rm.get('click_events','unknown')} clicks in strongest fit; {spread:.2f} percentage-point spread between fits. "
                  +('Sparse, competing or inconsistent timing; weak estimate.' if weak else 'Qualified recurring click pattern.')
                  +(' Cross-excerpt waveform rhythm check unavailable; timing agreement is not independent proof.' if any(x.get('waveform_unchecked') for x in fits) else ''))
        rpm_test=candidate('Record rotation','record_rotation',measured/nominal,evidence,'Tentative',
                  nominal_rpm=nominal,measured_rpm=measured,weak=weak,spread_percent=round(spread,3),
                  family='rpm',display_only=bool(rot.get('display_only_guess')),weight=.75 if weak else 12 if rot.get('certainty') in ('High','Strong') else 9,
                  tolerance=.6,precision=.35)
    pitch=shared_tuning(windows,tuning); pm=pitch.get('metrics') or {}; pitch_varies=bool(pm.get('local_only'))
    pitch_test=None
    if isinstance(pm.get('deviation_cents'),(int,float)) and math.isfinite(pm['deviation_cents']):
        off=pm['deviation_cents']; fraction=pm.get('fraction',0)
        pitch_test=candidate('Musical tuning (A440)','musical_pitch',2**(off/1200),
            f"{off:+.1f} cents from nearest semitone; {pm.get('votes','unknown')} spectral-peak votes; {100*fraction:.1f}% cluster. "
            +('Excerpts disagree; strongest local cluster only.' if pitch_varies else 'Assumes original A440 tuning.'),
            'Tentative',pitch_cluster_percent=round(100*fraction,1),pitch_votes=pm.get('votes'),local_only=pitch_varies,
            family='pitch',weight=1.0,
            tolerance=.75,precision=.15)
    if not candidates:
        return {'result':'No reliable speed reference','certainty':'Not measurable','speed_tests':[],
                'detail':'No usable reference tone, recurring click pattern or musical tuning was measured.' + (f' The selected {selected_hum} Hz hum did not qualify; no alternate hum was used.' if selected_hum in (50,60) else ' No electrical hum family was selected.')}

    # Enumerate small, mutually compatible sets. Complete-link comparison
    # prevents a loose pitch estimate from bridging two conflicting references.
    # At most one TV standard can vote within a set; hum is already restricted.
    from itertools import combinations
    def agreement_tolerance(a,b):
        families={a['family'],b['family']}
        if families=={'rpm','pitch'}:
            rpm=a if a['family']=='rpm' else b
            # A tentative disc fit and a tuning cluster have much wider uncertainty
            # than stable technical tones. Do not extend this to other pairs.
            return min(1.25,max(.85,.75+rpm.get('spread_percent',0)/2))
        return max(a['tolerance'],b['tolerance'])
    def agrees(a,b):
        return abs(a['speed_error_percent']-b['speed_error_percent'])<=agreement_tolerance(a,b)+1e-9
    def compatible(a,b):
        return a['family']!=b['family'] and agrees(a,b)
    def corroborated(group):
        return all(not t.get('conditional') or any(not v.get('conditional') and (v['kind']==t.get('corroborated_by') or (t.get('corroborated_by')=='RPM' and v['family']=='rpm' and not v.get('weak'))) for v in group) for t in group)
    # A fitted musical semitone is not a frequency standard. Never let it
    # select a physical cluster, affect the numerical estimate or upgrade it.
    # Display-only RPM guesses are also ineligible, even as a fallback.
    physical=[t for t in candidates if t['family']!='pitch' and not t.get('display_only')]
    use_physical=any(not t.get('conditional') for t in physical)
    pool=physical if use_physical else ([pitch_test] if pitch_test else [])
    groups=[]
    for n in range(1,len(pool)+1):
        for group in combinations(pool,n):
            if corroborated(group) and all(compatible(a,b) for a,b in combinations(group,2)):
                groups.append(group)
    def group_weight(g):return sum(t['weight'] for t in g)
    def rank(g):return (group_weight(g),max(t['weight'] for t in g),len(g))
    if not groups:
        return {'result':'No reliable speed reference','certainty':'Not measurable','speed_tests':[
            dict(t,used=False,applied_weight=0,use='Ineligible — unverified timing or conditional reference') for t in candidates],
            'detail':'No independent physical reference or usable musical tuning. Unverified rotation and shifted lines cannot establish a rate correction.'}
    winning=max(groups,key=rank)
    # Exact frequency standards carry greater numeric precision than guessed
    # disc speeds or musical tuning. The voting weight still determines the
    # winning cluster. Never average conflicting groups.
    selected=max(winning,key=lambda t:(t['weight'],t['precision']))
    total=group_weight(winning)
    ratio=sum(t['speed_ratio']*t['weight']*t['precision'] for t in winning)/sum(t['weight']*t['precision'] for t in winning)
    error=100*(ratio-1);corr=100*(1/ratio-1)
    excluded=[t for t in pool if t not in winning]
    comparisons=[t for t in excluded if any(not agrees(t,v) for v in winning)]
    shared=[t for t in excluded if t not in comparisons and any(t['family']==v['family'] for v in winning)]
    alternatives=[g for g in groups if all(t not in winning for t in g)]
    rival=max(alternatives,key=rank,default=())
    rival_score=group_weight(rival)
    technical=[t for t in winning if t['basis']=='technical_reference' and not t.get('conditional')]
    conflicts=bool(comparisons)
    # One later-added hum line does not establish the original speed. A close
    # competing group, inconsistent excerpts, or no strong broadcast reference
    # limits certainty even if several conditional references agree.
    close_rival=rival_score>=.75*total
    stable_broadcast=any(t['family'] in ('fm','tv') and t['weight']>=5 for t in winning)
    qualified_rpm=any(t['family']=='rpm' and not t.get('weak') for t in winning)
    independent_support=[t for t in winning if t['family']!='pitch' and not t.get('conditional') and not t.get('weak')]
    corroborated_speed=len({t['family'] for t in independent_support})>=2 and (qualified_rpm or stable_broadcast or any(t['family']=='hum' and t.get('sections',0)>=2 for t in independent_support))
    certainty='Tentative'
    if not conflicts and not close_rival:
        if corroborated_speed:certainty='Possible'
        elif stable_broadcast and selected.get('sections',0)>=2:certainty='Possible'
        # Only a strong click pattern with two genuinely separate corroborating
        # families, at least one technical, can reach High.
        if qualified_rpm and len(independent_support)>=3 and any(t['basis']=='technical_reference' for t in independent_support) and any(t['family']=='rpm' and t['weight']>=12 for t in independent_support):certainty='High'
    basis=selected['basis'] if len(winning)==1 else 'weighted_consensus'
    near_limit=.15 if technical else .5
    label=('near normal speed' if abs(error)<=near_limit else f'{abs(error):.2f}% {"slow" if error<0 else "fast"}')
    label=('Best guess: ' if certainty=='Tentative' else '')+label
    def describe(t):
        e=t['speed_error_percent']
        return f"{t['kind']} ({abs(e):.2f}% {'slow' if e<0 else 'fast'})" if abs(e)>=.005 else f"{t['kind']} (at nominal speed)"
    agreement_summary=('Agreeing: '+', '.join(describe(t) for t in winning)+'.' if len(winning)>1 else 'Preferred: '+describe(selected)+('.' if comparisons else '; no other qualifying estimate confirms it.'))
    if comparisons:agreement_summary+=' Inconsistent: '+', '.join(describe(t) for t in comparisons)+'.'
    pitch_differs=bool(use_physical and pitch_test and not all(agrees(pitch_test,t) for t in winning))
    if use_physical and pitch_test:
        agreement_summary+=' Tuning (comparison only): '+describe(pitch_test)+(' — differs from the physical estimate.' if pitch_differs else ' — broadly consistent.')
    if len(winning)>1:
        detail='The following tests agree: '+', '.join(describe(t) for t in winning)+f'. Together they carry {total:g} points, so their weighted estimate is preferred.'
    else:
        detail=(f'{describe(selected)} is preferred on measurement precision ({total:g} points), but the alternative has equal weight.'
                if math.isclose(total,rival_score) else f'{describe(selected)} carries the most weight ({total:g} points).')
        if selected['family']=='pitch':detail+=' Musical pitch is compared with the nearest A440 semitone; original tuning may differ.'
        elif selected['family']=='rpm':detail+=' The nominal disc speed is assumed from the click pattern.'
        elif selected['family']=='hum':detail+=' Electrical hum may have been added during a later transfer.'
        else:detail+=' Its measured frequency is compared with the broadcast standard.'
    if len(winning)>1 and math.isclose(total,rival_score):
        detail+=' The alternative group has equal weight.'
    if any(t.get('conditional') for t in winning):
        detail+=' Wider frequency matches receive only limited corroborating weight.'
    if selected_hum in (50,60):
        if any(t['family']=='hum' for t in candidates):
            detail+=f' Only the selected {selected_hum} Hz electrical-hum family was considered.'
        else:
            detail+=f' The selected {selected_hum} Hz hum did not qualify as a speed reference; no alternative hum was used.'
    if shared:
        detail+=' Also consistent, but not counted twice: '+', '.join(describe(t) for t in shared)+'.'
    if comparisons:
        detail+=' Conflicting estimates: '+', '.join(describe(t) for t in comparisons)+'. They are not averaged into this result.'
    if use_physical and pitch_test:
        detail+=' Musical tuning is shown for comparison only. It did not affect the selected references, speed correction or confidence; the original instruments may not have been tuned to A440.'
    elif not use_physical:
        detail+=' No qualifying physical reference was available; this is a tuning-only fallback, not a measured transport speed.'
    detail+=f' Estimated offset {error:+.2f}%; suggested rate correction {corr:+.2f}%.'
    metrics={k:v for k,v in selected.items() if k not in ('kind','basis','evidence','certainty','weight','precision','tolerance','family')}
    metrics.update(speed_ratio=ratio,speed_error_percent=round(error,3),correction_percent=round(corr,3),
                   pitch_offset_cents=round(1200*math.log2(ratio),2),estimate_basis=basis,
                   reference_kind=' + '.join(t['kind'] for t in winning),references=refs,reference_families=len(refs),
                   support_weight=round(total,2),alternative_weight=round(rival_score,2),tuning_fallback=not use_physical)
    for t in candidates:
        t['used']=t in winning
        t['applied_weight']=t['weight'] if t['used'] else 0
        t['use']=('Tuning-only fallback' if t['family']=='pitch' else 'Supports estimate') if t['used'] else ('Tuning comparison only (different estimate)' if pitch_differs else 'Tuning comparison only') if t['family']=='pitch' else 'Unverified rotation; comparison only' if t.get('display_only') else 'Conflicting estimate' if t in comparisons else 'Consistent; same reference family' if t in shared else 'Alternative reference'
    return {'result':label,'certainty':certainty,'detail':detail,'metrics':metrics,
            'speed_tests':candidates,'selected_speed_test':selected['kind'],
            'selected_speed_tests':[t['kind'] for t in winning],
            'speed_conflict':bool(conflicts),'other_speed_disagreement':bool(comparisons),'tuning_disagreement':pitch_differs,'agreement_summary':agreement_summary}


def _track_long_musical_wow(audio):
    """Experimental shared pitch modulation of sustained musical partials.
    Multiple partials reduce false locks, but a single instrument's vibrato
    can affect all of its harmonics. Never use as absolute speed evidence.
    """
    if len(audio)<FS*6:return None
    x=np.asarray(audio[:FS*8],dtype=np.float64)
    # Choose a channel without cancelling out-of-phase partials.
    x=x[:,int(np.argmax(np.mean(x*x,axis=0)))]
    f,p=signal.welch(x,fs=FS,nperseg=min(len(x),FS*2),noverlap=FS,scaling='spectrum')
    peaks=signal.find_peaks(p,distance=20)[0]
    peaks=peaks[(f[peaks]>=400)&(f[peaks]<=8000)]
    peaks=peaks[np.argsort(p[peaks])[-14:]][::-1]
    tracks=[]
    for i in peaks:
        hz=float(f[i]); side=(abs(f-hz)>6)&(abs(f-hz)<35)
        snr=float(10*np.log10((p[i]+1e-24)/(np.median(p[side])+1e-24)))
        if snr<20 or p[i]<1e-9:continue
        # Avoid nearby partials that may be unresolved in a phase tracker.
        if any(abs(hz-v['tone_hz'])<70 for v in tracks):continue
        r=track_reference_tone(np.column_stack([x,x]),hz,hz,snr)
        if not r or not .4<=r['rms_cents']<=15 or r.get('prominence_db',0)<10:continue
        tracks.append(r)
        if len(tracks)>=6:break
    best=[]
    for a in tracks:
        group=[a]
        for b in tracks:
            if a is b or abs(a['rate_hz']-b['rate_hz'])>.25:continue
            c=_safe_corr(a['curve_cents'],b['curve_cents'])
            if c is not None and c>=.75 and all((_safe_corr(v['curve_cents'],b['curve_cents']) or 0)>=.65 for v in group):group.append(b)
        if len(group)>len(best):best=group
    if len(best)<3:return None
    anchor=max(best,key=lambda r:r['prominence_db']); out=dict(anchor)
    for k in ('rms_cents','rate_hz','modulation_amplitude_cents','slow_rms_cents','fast_rms_cents','slow_peak_hz','fast_peak_hz','prominence_db'):
        vals=[r[k] for r in best if r.get(k) is not None]
        if vals:out[k]=round(float(np.median(vals)),3)
    out.update(result='Tentative musical pitch wobble',certainty='Tentative',reference_type='musical_harmonics',musical_partials_hz=[round(r['tone_hz'],2) for r in best],musical_partial_count=len(best),detail=f"{len(best)} sustained musical partials share pitch variation near {out['rate_hz']:.2f} Hz, {out['rms_cents']:.2f} cents RMS. This may be transport wobble or musical vibrato; no absolute speed estimate is inferred.")
    return out


def track_musical_wow(audio):
    """Track short overlapping sustained musical partials, requiring two
    unrelated lines with correlated fractional pitch motion. Candidate only;
    musical vibrato and shared modulation can mimic a transport defect.
    """
    a=np.asarray(audio)
    if a.ndim==1:a=a[:,None]
    n=len(a); width=4*FS
    if n<width:return None
    # Scan distributed windows rather than requiring tones for eight seconds.
    best=None; offsets=sorted(set(np.linspace(0,max(0,n-width),min(4,max(1,n//width)),dtype=int)))
    for start in offsets:
        segment=a[start:start+width]; x=segment[:,int(np.argmax(np.mean(segment[::8]**2,axis=0)))]; stereo=x[:,None]
        f,p=signal.welch(x,fs=FS,nperseg=FS,noverlap=FS//2,scaling='spectrum')
        peaks=signal.find_peaks(p,distance=55)[0]; peaks=peaks[(f[peaks]>=400)&(f[peaks]<=6000)]
        peaks=peaks[np.argsort(p[peaks])[-9:]][::-1]; tracks=[]
        for i in peaks:
            hz=float(f[i]); side=(abs(f-hz)>8)&(abs(f-hz)<35)
            snr=float(10*np.log10((p[i]+1e-24)/(np.median(p[side])+1e-24)))
            if snr<20 or p[i]<1e-9:continue
            r=track_reference_tone(stereo,hz,hz,snr,musical_short=True)
            if not r or not .5<=r['rms_cents']<=12 or r['prominence_db']<10:continue
            if r['rate_hz']<.60:continue  # need nearly two cycles in 3.3 s
            tracks.append(r)
        for i,u in enumerate(tracks):
            for v in tracks[i+1:]:
                ratio=max(u['tone_hz'],v['tone_hz'])/min(u['tone_hz'],v['tone_hz'])
                if any(abs(ratio/(j/k)-1)<.008 for k in range(1,5) for j in range(k,17)):continue
                if abs(u['rate_hz']-v['rate_hz'])>.35 or not .65<=u['rms_cents']/v['rms_cents']<=1.55:continue
                corr=_safe_corr(u['curve_cents'],v['curve_cents'])
                if corr is None or corr<.85:continue
                # Average correlated pitch tracks, rather than selecting the larger wobble.
                score=corr*min(u['prominence_db'],v['prominence_db'])
                if best and score<=best[0]:continue
                out=dict(u)
                for key in ('rms_cents','rate_hz','modulation_amplitude_cents','slow_rms_cents','fast_rms_cents','slow_peak_hz','fast_peak_hz','slow_prominence_db','fast_prominence_db','prominence_db'):
                    if u.get(key) is not None and v.get(key) is not None:out[key]=round((u[key]+v[key])/2,3)
                out.update(result='Tentative musical pitch wobble',certainty='Tentative',reference_type='musical_harmonics',musical_partials_hz=[u['tone_hz'],v['tone_hz']],musical_partial_count=2,independent_pitch_pair=True,track_duration_s=3.3,track_start_s=round(start/FS,3),pitch_pair_correlation=round(corr,3),curve_cents=((np.asarray(u['curve_cents'])+np.asarray(v['curve_cents']))/2).round(3).tolist(),curve_seconds=[round(t+start/FS,3) for t in u['curve_seconds']],detail=f"Two unrelated musical partials share pitch motion at {out['rate_hz']:.2f} Hz ({out['rms_cents']:.2f} cents RMS, correlation {corr:.2f}). Possible transport modulation or shared musical pitch effects; not an absolute speed reference.")
                # Keep any additional independently resolved lines that agree
                # with both selected tracks, rather than hiding real evidence.
                related=[u,v]
                for q in tracks:
                    if q is u or q is v:continue
                    if abs(q['rate_hz']-out['rate_hz'])>.35 or not .65<=q['rms_cents']/out['rms_cents']<=1.55:continue
                    if any(any(abs((max(q['tone_hz'],k['tone_hz'])/min(q['tone_hz'],k['tone_hz']))/(j/d)-1)<.008 for d in range(1,5) for j in range(d,17)) for k in related):continue
                    if all((_safe_corr(q['curve_cents'],k['curve_cents']) or 0)>=.85 for k in related):related.append(q)
                out['musical_partials_hz']=[q['tone_hz'] for q in related]
                out['musical_partial_count']=len(related)
                if len(related)>2:out['detail']+=f' {len(related)-2} additional unrelated partial(s) agree with the selected pair.'
                best=(score,out)
    if best:return best[1]
    return _track_long_musical_wow(a)
