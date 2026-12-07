"""Bounded digital-compatible precision checks, not proof of digital provenance."""
import numpy as np
from scipy import signal


def tonal_precision(audio, fs=44100, nfft=8192):
    """Track prominent, resolved spectral ridges across consecutive frames.

    Exclude mains harmonics, weak peaks and stationary single-tone references.
    Use sub-bin log-magnitude interpolation; no zero-padding precision claim.
    """
    a=np.asarray(audio[:int(15*fs)],dtype=np.float32)
    if a.ndim==2:a=a[:,int(np.argmax(np.mean(a[::8]**2,axis=0))) ]
    dec=max(1,round(fs/11025)); y=signal.resample_poly(a,1,dec); sr=fs/dec
    hop=nfft//4
    if len(y)<nfft+4*hop:return {}
    f,_,z=signal.stft(y,fs=sr,nperseg=nfft,noverlap=nfft-hop,boundary=None,padded=False)
    mag=20*np.log10(np.maximum(abs(z),1e-12)); tracks=[]; active=[]
    lo=int(np.searchsorted(f,250)); hi=int(np.searchsorted(f,min(4000,sr*.42)))
    for i,col in enumerate(mag.T):
        peaks,_=signal.find_peaks(col,prominence=18,height=max(-65,float(np.max(col))-35),distance=5)
        peaks=peaks[(peaks>=lo)&(peaks<hi)]
        peaks=peaks[np.argsort(col[peaks])[-12:]]
        den=col[peaks-1]-2*col[peaks]+col[peaks+1]
        shift=np.clip(.5*(col[peaks-1]-col[peaks+1])/np.minimum(den,-1e-6),-.5,.5)
        hz=(peaks+shift)*sr/nfft
        # Exclude mains harmonics and known low-frequency technical lines.
        hz=hz[(abs(hz/50-np.rint(hz/50))*50>1.0)&(abs(hz/60-np.rint(hz/60))*60>1.0)]
        used=set(); new=[]
        for start,t in active:
            if len(hz):
                d=abs(1200*np.log2(hz/t[-1])); order=np.argsort(d)
                j=next((int(k) for k in order if k not in used and d[k]<=12),None)
            else:j=None
            if j is not None:t.append(float(hz[j]));used.add(j);new.append((start,t))
            else:tracks.append((start,t))
        new.extend([(i,[float(h)]) for j,h in enumerate(hz) if j not in used]); active=new
    tracks.extend(active)
    rows=[]
    for start,t in tracks:
        if len(t)<5:continue
        med=float(np.median(t)); cents=1200*np.log2(np.array(t)/med)
        rows.append({'hz':round(med,2),'frames':len(t),'duration_s':round((len(t)-1)*hop/sr+nfft/sr,2),'rms_cents':round(float(np.sqrt(np.mean(cents*cents))),3),'span_cents':round(float(np.ptp(cents)),3)})
    precise=[v for v in rows if v['rms_cents']<=.45 and v['span_cents']<=1.6]
    # Require distinct observed lines, not just integer multiples of one sustained tone.
    # Greedily group lines that are integer multiples of a common observed line.
    distinct=[]
    for v in sorted(precise,key=lambda v:v['hz']):
        h=v['hz']
        if not any(abs(h/q-round(h/q))<.003*max(1,h/q) or abs(np.log2(h/q)-round(np.log2(h/q)))<.003 for q in distinct):distinct.append(h)
    # Shared relative pitch motion in overlapping, non-harmonically related
    # ridges is more informative than one instrument's vibrato. Still not a
    # medium-specific signature (e.g. intentional global pitch modulation).
    shared=[]
    usable=[(start,np.asarray(t)) for start,t in tracks if len(t)>=12]
    for i,(a,x) in enumerate(usable[:40]):
        for b,y in usable[i+1:40]:
            ratio=max(np.median(x),np.median(y))/min(np.median(x),np.median(y))
            if any(abs(ratio/(n/d)-1)<.008 for d in range(1,5) for n in range(d,17)):continue
            lo=max(a,b); hi=min(a+len(x),b+len(y))
            if hi-lo<12:continue
            u=1200*np.log2(x[lo-a:hi-a]);v=1200*np.log2(y[lo-b:hi-b])
            u=signal.detrend(u);v=signal.detrend(v)
            ru=float(np.std(u));rv=float(np.std(v))
            if not (.55<=ru<=9 and .55<=rv<=9 and .65<=ru/rv<=1.55):continue
            corr=float(np.corrcoef(u,v)[0,1])
            if corr>=.90:shared.append({'hz':[round(float(np.median(x)),2),round(float(np.median(y)),2)],'correlation':round(corr,3),'rms_cents':round((ru+rv)/2,3),'overlap_s':round((hi-lo)*hop/sr,2)})
    return {'shared_pitch_pairs':sorted(shared,key=lambda v:-v['correlation'])[:5],'tracks':len(rows),'precise_tracks':len(precise),'distinct_precise_lines':len(distinct),'examples':sorted(precise,key=lambda v:-v['duration_s'])[:8]}


def measure_precision(audio, fs=44100):
    long=tonal_precision(audio,fs)
    if long.get('distinct_precise_lines',0)>=2:return long
    short=tonal_precision(audio,fs,nfft=4096)
    if short.get('shared_pitch_pairs'):
        long['short_shared_pitch_pairs']=short['shared_pitch_pairs']
        if not long.get('shared_pitch_pairs'):long['shared_pitch_pairs']=short['shared_pitch_pairs']
    if short.get('distinct_precise_lines',0)>=2:
        return {**long,'short_precise_lines':short['distinct_precise_lines'],'short_examples':short['examples']}
    return long


def repeated_waveforms(audio, onsets, fs=44100):
    """Compare short broadband attacks at measured onsets, allowing tiny alignment errors.
    Repeated templates are production evidence, not proof of the carrier.
    """
    a=np.asarray(audio,dtype=np.float32)
    if a.ndim==2:a=a[:,int(np.argmax(np.mean(a[::8]**2,axis=0))) ]
    dec=max(1,round(fs/8000));sr=fs/dec
    y=signal.resample_poly(a,1,dec)
    y=signal.sosfilt(signal.butter(2,[450,min(3000,sr*.42)],fs=sr,btype='bandpass',output='sos'),y)
    n=int(.085*sr); pad=int(.012*sr); events=[]
    for t in list(onsets or [])[:90]:
        k=int(t*sr)
        if k-pad<0 or k+n+pad>len(y):continue
        q=y[k-pad:k+n+pad]
        # Align on local broadband energy, not beat-grid phase.
        j=int(np.argmax(np.convolve(q[:2*pad+1]**2,np.ones(5),mode='same')))
        v=q[j:j+n]
        if len(v)!=n or np.sqrt(np.mean(v*v))<.002:continue
        f,p=signal.welch(v,fs=sr,nperseg=min(256,n)); p=p[(f>=450)&(f<=min(2900,sr*.4))]
        if len(p)<8 or np.exp(np.mean(np.log(p+1e-20)))/max(np.mean(p),1e-20)<.08:continue
        v=v-v.mean(); norm=np.linalg.norm(v)
        if norm<=1e-8:continue
        events.append((float(t),(v/norm).astype(np.float32)))
    if len(events)<4:return {'tested_attacks':len(events),'matched_attacks':0}
    x=np.stack([v for _,v in events]); best=np.zeros(len(events),dtype=int); best_corr=0.
    # Matrix products, bounded to 90 attacks and +/- 2 ms alignment.
    matches=np.eye(len(events),dtype=bool)
    for k in range(-int(sr*.002),int(sr*.002)+1,2):
        if k>=0: u=x[:,k:];v=x[:,:n-k]
        else:u=x[:,:n+k];v=x[:,-k:]
        c=(u@v.T)/np.maximum(np.linalg.norm(u,axis=1)[:,None]*np.linalg.norm(v,axis=1)[None,:],1e-8)
        matches|=c>=.94
        best_corr=max(best_corr,float(np.max(c-np.eye(len(events))*2)))
    # Require a common template with at least three other nonadjacent events.
    times=np.array([t for t,_ in events]);matches &= abs(times[:,None]-times[None,:])>=.12
    j=int(np.argmax(matches.sum(axis=1))); ids=np.flatnonzero(matches[j]); count=len(ids)+1
    return {'tested_attacks':len(events),'matched_attacks':count if count>=4 else 0,'template_times_s':sorted([round(times[j],3)]+[round(times[i],3) for i in ids]) if count>=4 else [],'best_similarity':round(best_corr,3),'qualified':bool(count>=4 and max([times[j]]+[times[i] for i in ids])-min([times[j]]+[times[i] for i in ids])>=2)}


def beat_screen(surface, tempo, reference_bpm=None, onsets=None):
    """Test measured clicks against the separately fitted musical grid."""
    fit=(tempo or {}).get('fit') or {}; times=np.asarray(surface.get('click_times_s') or [],float)
    bpm=fit.get('bpm',0); offset=fit.get('offset_s')
    if len(times)<8:return {}
    if not bpm or offset is None or fit.get('attack_fraction',0)<.65 or fit.get('beat_coverage',0)<.55 or fit.get('jitter_ms',999)>18:
        if not reference_bpm or onsets is None or len(onsets)<12:return {}
        # The frequency comes from another musical excerpt. Determine phase
        # from local musical onsets, never from the suspected clicks.
        bpm=reference_bpm; period=60/bpm/2
        t=np.asarray(onsets,float); phases=t%period; tol=min(.025,period*.10)
        offsets=np.linspace(0,period,90,endpoint=False)
        hits=abs((phases[None,:]-offsets[:,None]+period/2)%period-period/2)<=tol
        j=int(np.argmax(hits.sum(axis=1)))
        if hits[j].sum()<12 or hits[j].mean()<.55:return {}
        offset=float((np.angle(np.mean(np.exp(2j*np.pi*phases[hits[j]]/period)))/(2*np.pi)*period)%period)
    period=60/bpm/2; tol=min(.025,period*.10)
    phase=(times-offset)/period; hits=abs(phase-np.rint(phase))*period<=tol
    frac=float(np.mean(hits)); chance=2*tol/period
    return {'clicks':len(times),'matched':int(hits.sum()),'fraction':round(frac,3),'chance_fraction':round(chance,3),'music_dominated':bool(frac>=.75 and frac-chance>=.45 and surface.get('quiet_clicks',0)==0)}


def summarize(windows, tempo):
    lines=[w.get('digital_lines') or {} for w in windows]
    repeats=[w.get('digital_repeats') or {} for w in windows]
    shared=[v for v in lines if v.get('shared_pitch_pairs')]
    repeated=[v for v in repeats if v.get('qualified')]
    good=[v for v in lines if v.get('distinct_precise_lines',0)>=2]
    m=(tempo or {}).get('metrics') or {}
    # Regular tempo is evidence of musical production, never of storage alone.
    strong=bool(m.get('matching_excerpts',0)>=2 and m.get('matched_attacks',0)>=30 and m.get('tempo_spread_percent') is not None and m['tempo_spread_percent']<=.18 and m.get('grid_jitter_ms',999)<=12 and all((w.get('music_tempo') or {}).get('fit',{}).get('attack_fraction',0)>=.7 for w in windows if (w.get('music_tempo') or {}).get('fit')))
    fits=[(w.get('music_tempo') or {}).get('fit') for w in windows]
    reliable=[f for f in fits if f and f['matched_attacks']>=25 and f['attack_fraction']>=.80 and f['beat_coverage']>=.8 and f['jitter_ms']<=10]
    # For a short clip, a populated, tight local grid can corroborate
    # independent pitch precision without demanding two excerpts.
    short_clocked=any(f and f.get('matched_attacks',0)>=14 and f.get('attack_fraction',0)>=.65 and f.get('beat_coverage',0)>=.60 and f.get('jitter_ms',999)<=7 for f in fits)
    ref=max(reliable,key=lambda f:f['matched_attacks'])['bpm'] if reliable else None
    screens=[beat_screen(w.get('surface') or {},w.get('music_tempo'),ref,((w.get('rotation_diagnostics') or {}).get('music_block') or {}).get('profile',{}).get('onsets')) for w in windows]
    screens=[v for v in screens if v]
    return {'repeated_waveforms':repeats,'waveform_excerpts':len(repeated),'shared_pitch_excerpts':len(shared),'short_line_excerpts':sum(v.get('short_precise_lines',0)>=2 for v in lines),'local_bpm_candidates':[f['bpm'] for f in reliable], 'lines':lines,'qualifying_line_excerpts':len(good),'tested_excerpts':len(windows),'precise_rhythm':strong,'local_precise_rhythm':bool(reliable),'short_clocked_rhythm':bool(short_clocked and len(windows)==1),'tempo_metrics':m,'click_screens':screens,'music_dominated_clicks':bool(screens and all(v['music_dominated'] for v in screens) and sum(v['clicks'] for v in screens)>=12 and sum(v['clicks'] for v in screens)>=.75*sum((w.get('surface') or {}).get('clicks',0) for w in windows))}
