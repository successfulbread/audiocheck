"""Local broadband impulse texture independent of isolated sharp clicks."""
import numpy as np
from scipy import signal, ndimage
from signal_primitives import rolling_median_1d


def measure_crackle(audio, original_rate, profile=None, fs=44100, bandwidth=None, rotation_search=True):
    if original_rate<8000:return {}
    a=np.asarray(audio,dtype=np.float32); a=a[:,None] if a.ndim==1 else a
    x=a; sr=fs
    hop=round(sr*.0005); rate=sr/hop; n=len(x)//hop
    if n<rate*4:return {}
    x=x[:n*hop]
    mid=x.mean(axis=1); low=signal.sosfilt(signal.butter(2,[80,800],fs=sr,btype="bandpass",output="sos"),mid)
    local=ndimage.uniform_filter1d(np.mean(low.reshape(n,hop)**2,axis=1),size=round(rate*.10))
    quiet=(local<.10*np.median(local))&(local>1e-10)
    on=np.asarray((profile or {}).get('onsets',[])); near=np.zeros(n,bool)
    for t in on:
        j=round(t*rate);near[max(0,j-round(.045*rate)):min(n,j+round(.07*rate))]=True
    if x.shape[1]==2 and np.mean((x[:,0]-x[:,1])**2)>1e-10:
        x=np.column_stack((x,(x[:,0]-x[:,1])*.5))
    curves=[]; powers=[]
    # Use actual spectral reach as well as the native Nyquist limit. Preserve
    # the original wideband detector; move all three bands into the usable
    # spectrum for narrow historical transfers, not just the highest band.
    feature=bandwidth or {}
    reach=(feature.get('range_khz') if feature.get('sharp_am') else None) or feature.get('raw_reach_khz') or feature.get('cutoff_khz')
    top=min(14500.,original_rate*.46,sr*.46,float(reach)*1000 if reach else 14500.)
    if top<2800:return {}
    bands=((1000,3500),(4000,9500),(9500,top)) if top>=12000 else ((max(350.,top*.14),top*.36),(top*.40,top*.64),(top*.69,top*.93))
    for lo,hi in bands:
        if hi<=lo:return {}
        y=signal.sosfilt(signal.butter(3,[lo,hi],fs=sr,btype='bandpass',output='sos'),x,axis=0)
        p=np.mean(y.reshape(n,hop,-1)**2,axis=1); powers.append(p)
        base=np.column_stack([rolling_median_1d(p[:,ch],101) for ch in range(p.shape[1])]); curves.append(p/np.maximum(base,1e-11))
    p,q,_=powers; r,s,h=curves; strength=np.minimum(r,s); reports=[]
    for ch in range(x.shape[1]):
        peaks=signal.find_peaks(strength[:,ch],height=4,distance=8)[0]
        v=peaks[(peaks>=15)&(peaks<n-15)]
        tail=np.maximum(np.mean(q[v[:,None]+np.arange(4,14),ch],axis=1),np.mean(q[v[:,None]-np.arange(4,14),ch],axis=1))
        peaks=v[(q[v,ch]>5*tail)&(q[v,ch]>np.where(quiet[v],3e-10,2e-9))&(p[v,ch]>np.where(quiet[v],3e-10,2e-9))&(h[v,ch]>4)&(~near[v]|quiet[v])]
        counts=np.bincount((peaks/rate*2).astype(int),minlength=int(np.ceil(n/rate*2)))
        quiet_counts=np.bincount((peaks[quiet[peaks]]/rate*2).astype(int),minlength=len(counts))
        frames=int(np.sum(counts>=3)); qframes=int(np.sum(quiet_counts>=2))
        rotation=[]
        if rotation_search and len(peaks)>=18 and n/rate>=12:
            e=np.zeros(n); e[peaks]=np.minimum(np.log1p(strength[peaks,ch]),5)
            step=10; erate=rate/step; env=ndimage.gaussian_filter1d(e[:len(e)//step*step].reshape(-1,step).sum(axis=1),erate*.012); env-=env.mean()
            c=signal.correlate(env,env,method='fft')[len(env)-1:];c/=max(c[0],1e-12)
            from rhythm_screen import beat_match
            for nominal in (100/3,45,78,80,90,100):
                k0=round(erate*60/nominal); radius=max(2,round(k0*.02)); k=k0-radius+int(np.argmax(c[k0-radius:k0+radius+1]));
                one=float(c[k]);two=float(c[2*k]); baseline=float(np.percentile(c[round(erate*.6):round(erate*2.4)],95))
                beat,_=beat_match(profile or {},k/erate)
                if one>=max(.13,baseline+.055) and two>=.075 and beat<.35 and (len(peaks)>=25 or (nominal>=78 and int(np.sum(quiet[peaks]))>=6 and one>=.16 and two>=.10)):
                    rotation.append({'rpm':round(60*erate/k,3),'period_s':round(k/erate,5),'correlation':round(one,4),'second_turn_correlation':round(two,4),'music_correlation':0.,'score':round(.65*one+.35*two,4),'alignment_method':'granular_crackle','noise_alignment':{}})
        reports.append({'granular_events':int(len(peaks)), 'quiet_off_onset_events':int(np.sum(quiet[peaks]&~near[peaks])),'granular_frames':frames,'granular_quiet_frames':qframes,'granular_quiet_events':int(np.sum(quiet[peaks])), 'granular_quiet_seconds':round(float(quiet.sum()/rate),2), 'granular_quiet_median_dbfs':round(float(10*np.log10(max(np.median(q[peaks[quiet[peaks]],ch]),1e-15))),1) if np.any(quiet[peaks]) else None,'granular_channel':('L','R','L-R')[ch], 'rotation':rotation,'granular_band_limits_hz':[[round(lo),round(hi)] for lo,hi in bands]})
    return max(reports,key=lambda v:v['granular_frames']+2*v['granular_quiet_frames'])


def scan_surface(path, duration, decode, original_rate, bandwidth_fn, onset_fn):
    """Independent non-overlapping blocks; not added to excerpt RPM votes."""
    sections=[]
    duration=min(float(duration),300.)
    if original_rate<8000:return {}
    for start in np.arange(0.,duration,14.):
        seconds=min(14.,duration-start)
        if seconds<4:continue
        if duration-start-seconds<4:seconds=duration-start
        x=decode(path,float(start),seconds)
        # Avoid duplicate channel work on identical mono transfers.
        if x.ndim==2 and x.shape[1]==2 and np.mean((x[:,0]-x[:,1])**2)<1e-12:
            x=x[:,:1]
        profile=onset_fn(x)
        band=bandwidth_fn(x,original_rate)
        row=measure_crackle(x,original_rate,profile,bandwidth=band,rotation_search=False)
        if row:sections.append(dict(row,start=round(float(start),3),duration_seconds=round(len(x)/44100.,3)))
    return summarize_surface_scan(sections,duration)


def summarize_surface_scan(sections,duration):
    """Grade independent morphology/quiet evidence, not a count of all clicks."""
    qualified=[r for r in sections if r.get('granular_quiet_events',0)>=2 and (r.get('granular_quiet_median_dbfs') or -150)>=-78]
    q=sum(r.get('granular_quiet_events',0) for r in qualified)
    off=sum(r.get('quiet_off_onset_events',0) for r in qualified)
    frames=sum(r.get('granular_frames',0) for r in sections)
    total=sum(r.get('granular_events',0) for r in sections)
    # The same events are not independent detectors; use a single tier.
    grade=0
    if q>=4 and frames>=2 and off>=2:grade=1
    if q>=8 and len(qualified)>=2 and frames>=5 and off>=4:grade=2
    if q>=12 and len(qualified)>=3 and frames>=8 and off>=6:grade=3
    if q>=25 and len(qualified)>=3 and frames>=16 and off>=10 and total>=75:grade=4
    return {'grade':grade,'sections':sections,'quiet_events':q,'off_onset_quiet_events':off,'qualified_sections':len(qualified),'granular_frames':frames,'events':total,'tested_seconds':round(sum(r.get('duration_seconds',0) for r in sections),2),'duration_seconds':round(duration,2)}
