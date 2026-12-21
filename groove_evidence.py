"""Experimental groove-related diagnostics. Neither is a material identifier.

A single bounded low-rate decode serves both tests. The result is intentionally
not an input to origin scoring, playback correction or click chance statistics.
"""
import subprocess
import numpy as np
from scipy import signal, ndimage

RATE = 16000
NOMINALS = (100/3, 45, 78, 80)

def _nominal(rpm):
    n = min(NOMINALS, key=lambda n: abs(rpm/n-1))
    return n if abs(rpm/n-1) <= .07 else None

def preecho(x, fs=8000):
    """Search quieter preceding waveform copies, not just periodic transients."""
    n = int(.125*fs)
    if len(x) < 4*fs:
        return {'status':'unavailable', 'reason':'Recording too short.'}
    x = signal.sosfiltfilt(signal.butter(4,[600,3500],btype='bandpass',fs=fs,output='sos'),x).astype(np.float32)
    x = np.diff(x,prepend=x[0])
    cs = np.r_[0.,np.cumsum(x.astype(np.float64)**2)]
    energy = cs[n:]-cs[:-n]
    starts = np.arange(0,len(x)-n+1,n)
    active = starts[energy[starts] > .04*np.percentile(energy[starts],75)]
    if not len(active):
        return {'status':'unavailable','reason':'Insufficient audio energy.'}
    frames = x[active[:,None]+np.arange(n)] * np.hanning(n)
    spec = abs(np.fft.rfft(frames,axis=1))**2
    band = spec[:,int(800*n/fs):int(3200*n/fs)]
    flat = np.exp(np.mean(np.log(band+1e-24),axis=1))/np.maximum(np.mean(band,axis=1),1e-24)
    active = active[flat>.025]
    lo,hi = int(.68*fs),int(2.15*fs)
    hits = []
    for t in active:
        first,last = max(0,t-hi),t-lo
        if last<first: continue
        er = energy[t]
        e = energy[first:last+1]
        # Large level difference avoids mistaking equal-level musical repeats
        # for an echo. Search no louder than -20 dB; extremely weak copies
        # below -65 dB are generally not measurable in these transfers.
        good=(e<er*.01)&(e>er*10**(-6.5))
        if not np.any(good): continue
        y=x[t:t+n]
        xx=signal.correlate(x[first:last+n],y,mode='valid',method='fft')
        corr=np.abs(xx)/np.sqrt(np.maximum(1e-28,e*er))
        corr[~good]=0.
        for i in signal.find_peaks(corr,height=.24,distance=max(1,int(.002*fs)))[0]:
            delay=(t-first-i)/fs
            if _nominal(60/delay) is None: continue
            hits.append((float(t/fs),float(delay),float(corr[i]),
                         float(20*np.log10(max(1e-12,abs(xx[i])/er))),
                         bool(xx[i]<0)))
    result={'status':'not_detected','tested_windows':int(len(active)),
            'screened_matches':len(hits),'search_seconds':[.68,2.15]}
    if not hits: return result
    # Use a narrow millisecond cluster and count distinct events, not adjacent
    # windows of one loud passage. Calibration includes music, processed discs
    # and digital recordings; the screen is not a probability calculation.
    a=np.array(hits)
    candidates=[]
    for p in np.unique(np.round(a[:,1],3)):
        b=a[np.abs(a[:,1]-p)<=.0015]
        selected=[]
        for row in sorted(b,key=lambda r:-r[2]):
            if all(abs(row[0]-r[0])>=.75 for r in selected):selected.append(row)
        if len(selected)<3: continue
        b=np.array(sorted(selected,key=lambda r:r[0]))
        if float(np.ptp(b[:,0]))<3: continue
        # Repeated weaker candidates must cluster at the same delay and have
        # coherent polarity; inconsistent polarity likely reflects musical tones.
        polarity=max(float(b[:,4].mean()),1-float(b[:,4].mean()))
        corr=float(np.median(b[:,2]))
        if polarity<.75 or corr<.27: continue
        if len(b)<5 and (len(b)<3 or corr<.50): continue
        score=len(b)*corr**2
        candidates.append((score,b,polarity))
    if not candidates:return result
    candidates.sort(key=lambda v:v[0],reverse=True)
    score,b,polarity=candidates[0]
    delay=float(np.median(b[:,1]))
    # A rival at another rate at comparable strength prevents a rate finding.
    rivals=[v for v in candidates[1:] if abs(float(np.median(v[1][:,1]))/delay-1)>.01 and v[0]>=.75*score]
    exact=max(np.unique(np.round(b[:,1]*fs).astype(int),return_counts=True)[1])/len(b)
    result.update(status='ambiguous' if rivals else 'tentative',period_s=round(delay,5),
        rpm=round(60/delay,3),nominal_rpm=_nominal(60/delay),independent_matches=len(b),
        median_correlation=round(float(np.median(b[:,2])),3),echo_level_db=round(float(np.median(b[:,3])),1),
        polarity_agreement=round(polarity,3),inverted=bool(b[:,4].mean()>.5),
        exact_sample_fraction=round(float(exact),3),
        processing_warning=bool(exact>=.7 and np.ptp(b[:,0])>10),
        matches=[{'main_time_s':round(float(r[0]),3),'delay_s':round(float(r[1]),5),
                  'correlation':round(float(r[2]),3),'copy_db':round(float(r[3]),1)} for r in b[:40]])
    return result

def swish(x, fs=RATE, native_rate=RATE):
    """Find phase-stable noise-floor modulation in two separated HF bands.

    Noise floor is a low spectral quantile, not total music loudness. Fit one
    rate to first half only and require phase/depth agreement in the other.
    """
    if len(x)<32*fs or native_rate<15000:
        return {'status':'unavailable','reason':'Needs 32 seconds and usable upper-band audio.'}
    n=1024; step=320
    starts=np.arange(0,len(x)-n+1,step)
    # Work in small FFT batches to bound peak memory on concurrent uploads.
    freqs=np.fft.rfftfreq(n,1/fs)
    masks=[(freqs>=a)&(freqs<b) for a,b in [(180,3000),(3900,5200),(5600,7100)]]
    music_power=[]; floors=[[],[]]
    window=np.hanning(n)
    for block in np.array_split(starts,max(1,int(np.ceil(len(starts)/512)))):
        power=np.abs(np.fft.rfft(x[block[:,None]+np.arange(n)]*window,axis=1))**2
        music_power.append(np.mean(power[:,masks[0]],axis=1))
        for j in range(2):floors[j].append(np.percentile(power[:,masks[j+1]],30,axis=1))
    music_power=np.concatenate(music_power)
    music=10*np.log10(music_power+1e-18)
    if np.percentile(music,90)<-75:
        return {'status':'unavailable','reason':'Insufficient audio energy.'}
    residual=[]
    for floor in floors:
        q=np.concatenate(floor)
        # Reject a mostly absent band (including severe source cutoffs).
        if np.percentile(q,70)<np.percentile(music_power,70)*1e-8:
            return {'status':'unavailable','reason':'Upper-band noise floor not measurable.'}
        db=10*np.log10(q+1e-18)
        # Detrend slowly, then remove common musical energy dependence.
        d=db-ndimage.uniform_filter1d(db,251,mode='nearest')
        music_d=music-ndimage.uniform_filter1d(music,251,mode='nearest')
        m=np.clip(music_d,-15,15)
        d=np.clip(d,*np.percentile(d,[5,95]))
        d-=m*(np.dot(d,m)/max(np.dot(m,m),1e-12))
        residual.append(d)
    y=np.array(residual)
    t=starts/fs
    half=len(t)//2
    segments=(slice(0,half),slice(half,len(t)))
    dt=step/fs
    nfft=2**int(np.ceil(np.log2(8*half)))
    ft=np.fft.rfftfreq(nfft,dt)
    eligible=(ft>=.45)&(ft<=1.5)
    win=np.hanning(half)
    sp=np.abs(np.fft.rfft((y[:,:half]-y[:,:half].mean(axis=1,keepdims=True))*win,n=nfft,axis=1))
    comb=np.sqrt(sp[0]*sp[1])
    comb[~eligible]=0
    k=int(np.argmax(comb))
    f=float(ft[k])
    # Refine to the joint spectral peak for accurate holdout phase.
    if 0<k<len(comb)-1:
        a,b,c=comb[k-1:k+2]
        if a-2*b+c!=0:f+=float(.5*(a-c)/(a-2*b+c)) * float(ft[1]-ft[0])
    if _nominal(f*60) is None or min(half,len(t)-half)*dt*f<9:
        return {'status':'not_detected','tested_seconds':round(len(x)/fs,1)}
    # Reject a genuinely distinct rival rate, not neighbouring FFT bins.
    rival=eligible&(abs(ft-f)>max(.025,3/(half*dt)))
    if np.any(rival) and np.max(comb[rival])>.78*comb[k]:
        return {'status':'not_detected','tested_seconds':round(len(x)/fs,1),'reason':'Competing noise modulation rates.'}
    ph=np.exp(-2j*np.pi*f*t)
    amps=[]; rhos=[]; coeffs=[]
    for s in segments:
        z=y[:,s]-y[:,s].mean(axis=1,keepdims=True)
        c=2*np.mean(z*ph[s],axis=1)
        coeffs.extend(c)
        amps.extend(abs(c))
        rhos.extend(abs(c)/(np.maximum(np.std(z,axis=1),1e-9)*np.sqrt(2)))
    coeffs=np.array(coeffs)
    phase=float(abs(np.mean(coeffs/np.maximum(abs(coeffs),1e-12))))
    # If the same periodicity is prominent in the musical band, the result
    # is not specific enough. This avoids beat-driven false detections.
    mus=music-ndimage.uniform_filter1d(music,251,mode='nearest')
    mus_coherence=max(abs(2*np.mean((mus[s]-mus[s].mean())*ph[s]))/(max(np.std(mus[s]),1e-9)*np.sqrt(2)) for s in segments)
    result={'status':'not_detected','tested_seconds':round(len(x)/fs,1)}
    if min(amps)<.45 or min(rhos)<.17 or phase<.94 or mus_coherence>.25:
        return result
    result.update(status='tentative',period_s=round(1/f,5),rpm=round(f*60,3),
        nominal_rpm=_nominal(f*60),phase_agreement=round(phase,3),
        modulation_db=[round(float(2*v),2) for v in amps],
        residual_coherence=[round(float(v),3) for v in rhos],
        musical_coherence=round(float(mus_coherence),3),
        bands_hz=[[3900,5200],[5600,7100]])
    return result

def scan(path,native_rate=RATE,*,material=False):
    raw=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(path),
        '-vn','-t','300','-ac','1','-ar',str(RATE),'-f','f32le','-'],timeout=45)
    x=np.frombuffer(raw,dtype='<f4')
    if not len(x) or not np.all(np.isfinite(x)):
        return {}
    result={'duration_s':round(len(x)/RATE,2),'pre_echo':preecho(signal.resample_poly(x,1,2)),
            'swish':swish(x,native_rate=native_rate)}


    if material and native_rate>=18000:
        from disc_material import profile
        result['treble_profile']=profile(x)
    return result

def surface_profile(sections, scope):
    """Summarize existing impulse evidence without a second crackle scan."""
    rows=[]
    for r in sections:
        seconds=float(r.get('duration_seconds',0))
        if seconds<=0:continue
        quiet=float(r.get('granular_quiet_seconds',0))
        rows.append({'start_s':float(r.get('start',0)),'seconds':seconds,
             'events':int(r.get('granular_events',0)), 'quiet_seconds':quiet,
             'quiet_events':int(r.get('granular_quiet_events',0)),
             'granular_frames':int(r.get('granular_frames',0))})
    duration=sum(r['seconds'] for r in rows)
    if not rows or duration<=0:return {}
    total=sum(r['events'] for r in rows)
    quiet=sum(r['quiet_seconds'] for r in rows)
    return {'scope':scope,'tested_seconds':round(duration,2),'events':total,
        'events_per_second':round(total/duration,2),
        'quiet_seconds':round(quiet,2),
        'quiet_events_per_second':round(sum(r['quiet_events'] for r in rows)/quiet,2) if quiet>=1 else None,
        'granular_frames':sum(r['granular_frames'] for r in rows),
        'sections':rows}
