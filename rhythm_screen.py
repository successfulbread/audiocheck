"""Cheap, conservative percussion screen. A timing match is not a disc defect.
All timestamps are observed, never generated from a proposed RPM.
"""
import numpy as np
from scipy import signal, ndimage


def onset_profile(audio, fs=44100):
    # Small 8-11 kHz working array, 10 ms frames; no FFT or beat library.
    a=np.asarray(audio,dtype=np.float32)
    if a.ndim==1:a=a[:,None]
    dec=max(1,round(fs/10000)); x=signal.resample_poly(a,1,dec,axis=0); rate=fs/dec
    hop=max(1,round(rate*.01)); n=len(x)//hop
    if n<30:return {'onsets':[], 'duration':len(a)/fs}
    dt=hop/rate; rises=[]; powers=[]
    for lo,hi in ((65,360),(360,2200)):
        y=signal.sosfilt(signal.butter(2,[lo,hi],btype='bandpass',fs=rate,output='sos'),x,axis=0)
        p=np.mean(y[:n*hop].reshape(n,hop,-1)**2,axis=(1,2))
        db=10*np.log10(np.maximum(p,1e-12)); floor=np.percentile(db,25)
        # Sustained energy after the attack, not merely the broadband click itself.
        before=ndimage.uniform_filter1d(db,5,origin=2,mode='nearest')
        after=ndimage.uniform_filter1d(db,4,origin=-1,mode='nearest')
        rise=np.roll(after,-2)-np.roll(before,2)
        rise=np.where((db>max(floor+5,-75))&(np.roll(after,-2)>max(floor+5,-75)),rise,0.)
        rises.append(rise);powers.append(p)
    z=np.maximum(*rises); z[:6]=0;z[-6:]=0
    peaks=signal.find_peaks(z,height=7,prominence=4,distance=max(1,round(.075/dt)))[0]
    # Refine the broad onset envelope with a 1 ms percussion-energy edge.
    # Timing claims below the old 10 ms grid need measured finer timestamps.
    fine_hop=max(1,round(rate*.001)); fine_n=len(x)//fine_hop; fine_dt=fine_hop/rate
    fine=[]
    if len(peaks)>=8 and fine_n>100:
        y=signal.sosfilt(signal.butter(2,[65,1800],btype='bandpass',fs=rate,output='sos'),x,axis=0)
        power=np.mean(y[:fine_n*fine_hop].reshape(fine_n,fine_hop,-1)**2,axis=(1,2))
        sm=ndimage.uniform_filter1d(power,5)
        rise=np.maximum(0,np.roll(sm,-3)-np.roll(sm,3));rise[:8]=0;rise[-8:]=0
        for pk in peaks:
            j=round(pk*dt/fine_dt);lo=max(8,j-round(.045/fine_dt));hi=min(fine_n-8,j+round(.055/fine_dt))
            if hi>lo:fine.append((lo+int(np.argmax(rise[lo:hi])))*fine_dt)
    return {'onsets':(peaks*dt).round(4).tolist(),'precise_onsets':fine,'timing_resolution_ms':fine_dt*1000,'duration':len(a)/fs}


def _near(values, targets, tol):
    v=np.asarray(values,float); t=np.asarray(targets,float)
    if not len(v):return np.zeros(len(t),bool)
    ix=np.searchsorted(v,t)
    return np.minimum(abs(t-v[np.minimum(ix,len(v)-1)]),abs(t-v[np.maximum(ix-1,0)]))<=tol


def beat_match(profile, period):
    on=np.asarray(profile.get('onsets',[]),float); duration=profile.get('duration',0)
    if len(on)<8 or not period or duration<=0:return 0.,None
    best=0.; best_interval=None
    # Check the proposed turn and common beat subdivisions, not an unconstrained BPM search.
    for gap in (period/4,period/3,period/2,period,2*period):
        if not .18<=gap<=2.5:continue
        t=on[on+gap<=duration];tol=min(.035,gap*.065)
        if len(t)<7:continue
        hit=_near(on,t+gap,tol); chance=min(.9,2*tol*len(on)/duration)
        excess=(float(np.mean(hit))-chance)/max(1-chance,.1)
        if hit.sum()>=6 and excess>best:best=excess;best_interval=gap
    return best,best_interval


def event_features(audio,times,profile,fs=44100):
    a=np.asarray(audio); a=a[:,None] if a.ndim==1 else a
    times=np.asarray(sorted(set(float(t) for t in times)),float)
    near=_near(profile.get('onsets',[]),times,.045)
    global_rms=float(np.sqrt(np.mean(a[::16]**2)))
    out=[]
    for t,music in zip(times,near):
        j=round(t*fs); lo=max(0,j-round(.004*fs));hi=min(len(a),j+round(.008*fs))
        if hi-lo<8:continue
        # Second difference emphasizes sharp broadband impulses. The local
        # waveform is examined without another full-recording filter pass.
        q=np.diff(a[lo:hi],n=2,axis=0); k,ch=np.unravel_index(np.argmax(abs(q)),q.shape); pos=lo+k+1
        r=a[max(0,pos-round(.025*fs)):min(len(a),pos+round(.045*fs)),:]
        if len(r)<8:continue
        h=np.diff(r,n=2,axis=0); center=pos-max(0,pos-round(.025*fs))-1
        core=h[max(0,center-round(.002*fs)):center+round(.002*fs)+1,ch]
        frac=float(np.sum(core**2)/max(float(np.sum(h[:,ch]**2)),1e-20))
        before=a[max(0,pos-round(.12*fs)):max(0,pos-round(.025*fs)),ch];after=a[pos+round(.025*fs):pos+round(.12*fs),ch]
        quiet=bool(len(before) and len(after) and max(np.sqrt(np.mean(before**2)),np.sqrt(np.mean(after**2)))<global_rms*.55)
        side=False
        if a.shape[1]==2:
            c=h[max(0,center-round(.002*fs)):center+round(.002*fs)+1]
            en=np.sum(c*c,axis=0); side=bool(max(en)>4*max(min(en),1e-20))
        out.append({'time':round(float(t),4),'music':bool(music),'core':round(frac,3),'quiet':quiet,'one_channel':side})
    return out


def fit_screen(times, period, blocks, *, noise=False):
    # Blocks contain small premeasured event records and observed music onsets.
    t=np.asarray(times,float); n=len(t)
    if not n:return {}
    used=[]; rhythms=[]; bpm=[]
    for block in blocks:
        start=block.get('start_seconds',0); p=block.get('profile') or {}; duration=p.get('duration',0)
        local=t[(t>=start)&(t<start+duration)]-start
        if not len(local):continue
        score,interval=beat_match(p,period)
        rhythms.append((score,len(local)))
        if interval:bpm.append(60/interval)
        if noise:
            used.extend({'music':bool(v),'core':0.,'quiet':False,'one_channel':False} for v in _near(p.get('onsets',[]),local,.055))
        else:
            rows=block.get('events',[]); ts=np.asarray([v['time'] for v in rows],float)
            for v in local:
                if len(ts):
                    j=int(np.argmin(abs(ts-v)))
                    if abs(ts[j]-v)<=.016:used.append(rows[j])
    if not used:return {}
    # A fit must actually be covered by observed features; overlap does not
    # increase the number of checked events (callers pass one block stream).
    overlap=float(np.mean([v['music'] for v in used])); sharp=float(np.mean([v['core']>=.70 for v in used])); quiet=float(np.mean([v['quiet'] for v in used])); side=float(np.mean([v['one_channel'] for v in used])); rhythm=sum(v*w for v,w in rhythms)/max(1,sum(w for _,w in rhythms))
    coverage=min(1.,len(used)/n)
    suspect=bool(coverage>=.65 and len(used)>=5 and overlap>=.65 and rhythm>=.38 and (noise or (sharp<.50 and quiet<.25)))
    # Very close musical attack association can be informative even with
    # tempo variation. Sharp isolated or quiet events are not vetoed by BPM alone.
    suspect |= bool(coverage>=.65 and len(used)>=6 and overlap>=.85 and (noise or (sharp<.25 and quiet<.15)))
    return {'checked_events':min(n,len(used)),'matched_events':n,'music_onset_fraction':round(overlap,3),'sharp_fraction':round(sharp,3),'quiet_fraction':round(quiet,3),'one_channel_fraction':round(side,3),'rhythm_score':round(rhythm,3),'related_bpm':round(float(np.median(bpm)),1) if bpm else None,'rhythm_like':bool(suspect)}


def reject_tempo_noise_rotation(rotation):
    """Suppress noise-only RPM when a populated beat grid explains it."""
    tempo=(rotation.get('musical_tempo') or {}).get('metrics') or {}
    bpm=tempo.get('bpm') or 0
    if bpm<=0 or tempo.get('matching_excerpts',0)<2 or tempo.get('matched_attacks',0)<16:return False
    if rotation.get('click_matches') and not all(f.get('rhythm_like') for f in rotation['click_matches']):return False
    if (tempo.get('grid_jitter_ms') or 999)>18:return False
    candidates=[rotation.get(k) for k in ('surface_rotation','event_rotation') if rotation.get(k)]
    if not candidates:return False
    def related(v):
        local=v.get('local_tempo_checks') or []
        if local:
            return len(local)>=v.get('matched_sections',len(local)) and all(q.get('related') and (q.get('jitter_ms') is not None and q['jitter_ms']<=18) for q in local)
        # Legacy reports with no local data retain the older screen. New fits
        # with unavailable local tempo cannot be rejected on global BPM alone.
        if 'local_tempo_checks' in v:return False
        rpm=v.get('measured_rpm') or 0
        return rpm>0 and any(abs(rpm/(bpm*q)-1)<=.015 for q in (.25,1/3,.5,2/3,.75,1,4/3,1.5,2))
    if not all(related(v) for v in candidates):return False
    for v in candidates:v['rhythm_like']=True
    rotation.update(result='Musical timing pattern; no reliable record RPM',certainty='Not detected',nominal_rpm=None,display_only_guess=True,metrics={},detail='Noise periodicity matches a measured musical beat grid; no isolated repeating clicks establish mechanical rotation.',tempo_noise_rejected=True)
    return True
