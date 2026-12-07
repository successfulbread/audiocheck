"""Conservative supplementary calibration measurements; no source labels used.
All audio is decoded to the engine's 44.1 kHz working rate. Native bandwidth
limits are passed separately. These tests describe candidates, not provenance.
"""
import numpy as np
from scipy import signal


def noise_modulation(audio, native_rate, fs=44100):
    """Measure synchronous changes of flat noise in separated upper bands.
    Only low-programme, relatively steady mid-band frames qualify. This is
    corroboration, not a standalone tape diagnosis or a dropout count.
    """
    width=fs//4; n=len(audio)//width
    top=min(7400,native_rate*.43)
    if n<12 or top<5600:return {}
    x=np.asarray(audio[:n*width]).reshape(n,width,-1)
    p=np.mean(np.abs(np.fft.rfft(x*np.hanning(width)[None,:,None],axis=1))**2,axis=2)
    freq=np.fft.rfftfreq(width,1/fs)
    def band(lo,hi):
        z=p[:,(freq>=lo)&(freq<hi)]
        groups=z[:,:z.shape[1]//8*8].reshape(n,-1,8).mean(axis=2)
        flat=np.exp(np.mean(np.log(groups+1e-24),axis=1))/(groups.mean(axis=1)+1e-24)
        level=10*np.log10(np.mean(z,axis=1)+1e-24)
        return level,flat
    mid,_=band(300,2000); a,af=band(3800,4800); b,bf=band(5200,top)
    rms=10*np.log10(np.mean(x*x,axis=(1,2))+1e-24)
    quiet=(rms>=-95)&(rms<=np.percentile(rms,35)+3)&(af>=.6)&(bf>=.6)
    # exclude changes between nonadjacent quiet passages
    pairs=quiet[1:]&quiet[:-1]&(np.abs(np.diff(mid))<=2.5)
    da=np.diff(a)[pairs];db=np.diff(b)[pairs]
    coherent=(np.sign(da)==np.sign(db))&(np.minimum(abs(da),abs(db))>=2.5)&(abs(da-db)<=3)
    changes=int(coherent.sum()); count=int(pairs.sum())
    corr=float(np.corrcoef(da,db)[0,1]) if count>=5 and np.std(da)>0 and np.std(db)>0 else None
    # A flat upper-band floor that changes with the programme may be
    # modulation noise, but broadband musical content is a confounder.
    eligible=(af>=.65)&(bf>=.65)&(rms>-75)
    m=mid[eligible]; na=a[eligible]; nb=b[eligible]
    span=float(np.percentile(m,90)-np.percentile(m,10)) if len(m)>=12 else 0.
    corrs=[float(np.corrcoef(m,q)[0,1]) if len(m)>=12 and min(np.std(m),np.std(q))>1e-6 else None for q in (na,nb)]
    program={'tested_frames':int(eligible.sum()),'mid_span_db':round(span,2),'band_correlations':[round(c,3) if c is not None and np.isfinite(c) else None for c in corrs], 'candidate':bool(span>=12 and all(c is not None and .35<=c<=.95 for c in corrs))}
    return {'programme_modulation':program,'tested_frames':n,'quiet_frames':int(quiet.sum()),'adjacent_pairs':count,'coherent_changes':changes,'change_correlation':round(corr,3) if corr is not None else None,'change_times_s':((np.flatnonzero(pairs)[coherent]+1)*.25).tolist(),'candidate':bool(count>=6 and changes>=4 and corr is not None and corr>=.75),'band_limits_hz':[[3800,4800],[5200,round(top)]]}


def low_frequency_lines(audio, fs=44100):
    """Persistent low-frequency lines, excluding ordinary mains harmonics.
    Odd harmonics are required for a half-rate family (25/30 Hz), otherwise
    50/60 Hz could be mistaken for a half-speed reference. Diagnostic only.
    """
    arr=np.asarray(audio); arr=arr[:,None] if arr.ndim==1 else arr
    x=signal.resample_poly(arr.mean(axis=1),2,441)
    sr=fs*2/441; width=round(sr*4); n=len(x)//width
    if n<2:return {'tested_frames':n,'lines':[],'half_rate_families':[]}
    f,p=signal.periodogram(x[:n*width].reshape(n,width),fs=sr,window='hann',scaling='spectrum',axis=1)
    overall=max(float(np.mean(np.asarray(audio)**2)),1e-18)
    med=np.median(p,axis=0); peaks=signal.find_peaks(med)[0]; lines=[]
    for k in peaks:
        hz=f[k]
        if not 16<=hz<=90:continue
        band=(abs(f-hz)>=1.5)&(abs(f-hz)<=5)
        if band.sum()<8:continue
        nearby=np.max(p[:,max(0,k-1):k+2],axis=1)
        prom=10*np.log10((nearby+1e-24)/(np.median(p[:,band],axis=1)+1e-24))
        rel=10*np.log10((nearby+1e-24)/overall)
        good=(prom>=18)&(rel>=-75)
        if good.sum()<max(2,int(np.ceil(.75*n))):continue
        # Exclude broad/transient peaks and drifting notes.
        if not np.all(p[good,k]>=.5*nearby[good]):continue
        lines.append({'frequency_hz':float(hz),'frames':int(good.sum()),'tested_frames':n,'prominence_db':round(float(np.median(prom[good])),1),'relative_db':round(float(np.median(rel[good])),1),'mains_like':bool(min(abs(hz-50),abs(hz-60))<=.5)})
    lines=sorted(lines,key=lambda v:v['relative_db'],reverse=True)[:12]
    half=[]
    for base in (25,30):
        hits=[v for v in lines if any(abs(v['frequency_hz']-base*i)<=.25 for i in (1,3))]
        if len(hits)>=2:half.append({'base_hz':base,'lines':hits,'interpretation':'Half-rate harmonic candidate; no speed correction without a known original reference.'})
    return {'tested_frames':n,'lines':lines,'half_rate_families':half}


def prior_filter_history(response, metadata):
    """Report a sustained pre-existing filter in a lossless container.
    Sharp edges alone cannot prove lossy ancestry. Avoid conflating this
    observation with FM or a digital original.
    """
    codec=str(metadata.get('codec','')).lower()
    if not (codec.startswith('pcm_') or codec in ('flac','alac','wavpack','ape')):return {}
    ceiling=response.get('nyquist_khz') or 0
    sections=response.get('excerpt_measurements') or []
    candidates=[]
    for v in sections:
        for edge in v.get('filter_steps',[]):
            hz=edge.get('edge_khz') or 0; drop=edge.get('drop_db') or 0
            if 9<=hz<=19.5 and ceiling-hz>=2 and drop>=28 and (v.get('raw_reach_khz') or ceiling)<=hz+1.0:
                candidates.append((hz,drop));break
    if not candidates:return {}
    group=max(([v for v in candidates if abs(v[0]-h)<=.5] for h,_ in candidates),key=len)
    if len(group)<max(1,int(np.ceil(.67*len(sections)))):return {}
    edge=float(np.median([v[0] for v in group]));depth=float(np.median([v[1] for v in group]))
    if len(group)==1 and (depth<30 or max((v.get("duration_seconds") or 0 for v in sections),default=0)<12):return {}
    return {'finding':'Possible previous lossy encoding or other low-pass filtering','edge_khz':round(edge,2),'drop_db':round(depth,1),'matching_excerpts':len(group),'tested_excerpts':len(sections),'nyquist_khz':ceiling,'detail':f'Lossless storage preserves a steep {edge:.2f} kHz cutoff ({depth:.1f} dB, {len(group)}/{len(sections)} excerpts), below the {ceiling:g} kHz sampling ceiling. Earlier lossy compression or deliberate filtering could explain it; the codec history cannot be proved from this alone.'}


def upper_band_character(audio, native_rate, fs=44100):
    """Separate noise-like and programme-like upper shelves, descriptively.
    A flat noise bed need not have measurable musical bandwidth at its edge.
    A mixed shelf is deliberately left unclassified.
    """
    nfft=4096
    if len(audio)<nfft*10:return []
    f,t,p=signal.spectrogram(audio,fs=fs,nperseg=nfft,noverlap=0,axis=0)
    p=p.mean(axis=1) if p.ndim==3 else p
    # scipy output with axis=0: frequencies, channels, times.
    mid=p[(f>=500)&(f<3000)]
    m=10*np.log10(mid.mean(axis=0)+1e-24)
    result=[]
    for lo,hi in ((6000,10000),(10000,14000),(14000,17000),(17000,20000)):
        hi=min(hi,native_rate/2-250)
        if hi-lo<1000:continue
        z=p[(f>=lo)&(f<hi)]
        level=10*np.log10(z.mean(axis=0)+1e-24)
        flat=float(np.median(np.exp(np.log(z+1e-24).mean(axis=0))/(z.mean(axis=0)+1e-24)))
        spread=float(np.percentile(level,75)-np.percentile(level,25))
        corr=float(np.corrcoef(level,m)[0,1]) if np.std(level)>.01 and np.std(m)>.01 else 0.
        relative=float(np.median(level-m))
        # Spectral density is not integrated dBFS. Report relative dB only.
        kind='Very weak / restricted' if relative<-60 else 'Noise-like shelf' if flat>=.40 and spread<=4 and abs(corr)<=.3 else 'Programme-like variation' if corr>=.45 and spread>=4 else 'Mixed / uncertain'
        result.append({'low_hz':lo,'high_hz':round(hi),'relative_db':round(relative,1),'flatness':round(flat,3),'level_iqr_db':round(spread,1),'mid_correlation':round(corr,3),'character':kind})
    return result


def under_music_floor(audio, lo, hi, fs=16000):
    """Robust lower spectral envelope in separate one-second blocks.

    A percentile spectrum suppresses transient partials; it is an estimate of
    the lower envelope, not source separation or a calibrated hiss RMS. Require
    repeated flat shelves despite changing midband programme. No quiet seconds
    are fabricated and this measurement cannot supply a digital-floor reading.
    """
    x=np.asarray(audio); n=len(x)//fs
    if n<6:return {}
    f,_,p=signal.spectrogram(x[:n*fs],fs=fs,nperseg=512,noverlap=0,axis=0,detrend=False)
    p=p.mean(axis=1) if p.ndim==3 else p
    band=(f>=lo)&(f<=hi); mid=(f>=500)&(f<=min(3000,lo*.8))
    if band.sum()<20 or mid.sum()<5:return {}
    # Use exact time indices: 32 ms frames can straddle second boundaries.
    centers=(np.arange(p.shape[1])+.5)*512/fs
    rows=[]
    for i in range(n):
        a=p[:,(centers>=i)&(centers<i+1)]
        if a.shape[1]<20:continue
        z=np.quantile(a[band],.25,axis=1)
        # A few isolated narrow lines must not dominate the broad envelope.
        flat=float(np.exp(np.mean(np.log(z+1e-24)))/max(np.mean(z),1e-24))
        sub=[10*np.log10(max(np.mean(v),1e-24)) for v in np.array_split(z,3)]
        level=10*np.log10(max(np.sum(z)*fs/512,1e-24))
        midlevel=10*np.log10(max(np.mean(a[mid])*mid.sum()*fs/512,1e-24))
        rows.append((i,level,flat,max(sub)-min(sub),midlevel))
    if len(rows)<6:return {}
    r=np.array(rows); good=(r[:,1]>=-92)&(r[:,1]<=-30)&(r[:,2]>=.70)&(r[:,3]<=8)&(r[:,4]-r[:,1]>=12)
    ids=np.flatnonzero(good); best=np.array([],int)
    for i in ids:
        same=ids[abs(r[ids,1]-r[i,1])<=2]
        if len(same)>len(best):best=same
    inter=[]
    for i in range(n):
        z=p[:,(centers>=i)&(centers<i+1)]
        if z.shape[1]<20:continue
        q=np.quantile(z[band],.15,axis=1)
        q=signal.medfilt(q,5)[2:-2]
        if len(q)<16:continue
        flat=float(np.exp(np.mean(np.log(q+1e-24)))/max(np.mean(q),1e-24))
        lev=10*np.log10(max(np.mean(q)*band.sum()*fs/512,1e-24))
        ml=10*np.log10(max(np.mean(z[mid])*mid.sum()*fs/512,1e-24))
        if -100<=lev<=-35 and flat>=.65 and ml-lev>=18:inter.append((lev,flat,ml))
    arr=np.array(inter); between={'tested_blocks':n,'usable_blocks':len(inter),'candidate':False}
    if len(inter)>=5:
        med=float(np.median(arr[:,0])); sel=arr[abs(arr[:,0]-med)<=2.5]
        if len(sel)>=5:
            span=float(np.ptp(sel[:,2])); between.update(level_dbfs=round(float(np.median(sel[:,0])),1),flatness=round(float(np.median(sel[:,1])),3),programme_span_db=round(span,1),matching_blocks=len(sel),candidate=bool(len(sel)>=.4*n and span>=7))
    out={'interpartial_floor':between,'tested_blocks':len(r),'matching_blocks':len(best),'candidate':False,'band_hz':[round(lo),round(hi)]}
    if len(best):
        q=r[best]; span=float(np.ptp(q[:,4])); corr=float(np.corrcoef(q[:,1],q[:,4])[0,1]) if len(q)>=3 and np.std(q[:,1])>.01 and np.std(q[:,4])>.01 else 0.
        out.update(envelope_dbfs=round(float(np.median(q[:,1])),1),flatness=round(float(np.median(q[:,2])),3),spread_db=round(float(np.ptp(q[:,1])),1),programme_span_db=round(span,1),mid_correlation=round(corr,3),times_s=[float(v)+.5 for v in q[:,0]])
        # A tiny envelope change may correlate with a large programme change;
        # the relative magnitude of the change is more informative than
        # correlation alone. Retain strict limits on the envelope and flatness.
        weak_dependence=abs(corr)<=.45 or (span>=15 and out['spread_db']<=2 and out['flatness']>=.82)
        out['candidate']=bool(len(best)>=5 and len(best)>=.35*len(r) and span>=8 and weak_dependence)
    return out
