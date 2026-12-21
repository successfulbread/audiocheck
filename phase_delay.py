"""Shared-channel delay estimated from cross-spectral phase, not mix correlation.
Diagnostic only; does not modify audio or contribute extra origin points.
Positive delay means left arrives later than right.
"""
import numpy as np
from scipy import signal

FS=22050
N=2048
FFT=16384
F=np.fft.rfftfreq(N,1/FS)
BANDS=((350,1800),(2200,6000))
W=np.hanning(N)
LAGS=np.arange(-int(.004*FS*FFT/N),int(.004*FS*FFT/N)+1)
LAG_MS=LAGS*1000/(FS*FFT/N)


def _frame(x, ceiling):
    if not np.isfinite(x).all() or min(np.mean(x*x,axis=0))<1e-10:return None
    starts=np.arange(0,len(x)-N+1,N//2)
    z=x[starts[:,None]+np.arange(N)]*W[None,:,None]
    z=np.fft.rfft(z,axis=1)
    power=np.mean(abs(z)**2,axis=0)
    cross=np.mean(z[:,:,0]*z[:,:,1].conj(),axis=0)
    coh=np.clip(abs(cross)**2/np.maximum(power[:,0]*power[:,1],1e-30),0,1)
    common=np.minimum(power[:,0],power[:,1])
    selected=[];weights=[]
    for lo,hi in BANDS:
        hi=min(hi,ceiling)
        if hi-lo<1100:return None
        band=(F>=lo)&(F<=hi); peak=np.max(common[band])
        if peak<1e-7:return None
        # Coherence alone can accept a single musical partial. Require
        # substantial, distributed energy in both independent bands.
        idx=np.flatnonzero(band&(coh>=.88)&(common>=peak*.003)&(common>=1e-7))
        if len(idx)<max(14,.25*band.sum()) or np.ptp(F[idx])<.7*(hi-lo):return None
        if any(np.sum((F[idx]>=a)&(F[idx]<b))<3 for a,b in zip(np.linspace(lo,hi,5)[:-1],np.linspace(lo,hi,5)[1:])):return None
        weight=coh[idx]*np.sqrt(common[idx]/peak)
        weight/=weight.sum()
        selected.append(idx);weights.append(weight)
    # Coherence-weighted phase-only correlation, with each band equally represented.
    g=np.zeros(len(F),complex)
    for idx,w in zip(selected,weights):g[idx]=cross[idx]/np.maximum(abs(cross[idx]),1e-30)*w
    curve=np.fft.irfft(g,n=FFT)[LAGS%FFT]*FFT/4
    j=int(np.argmax(abs(curve))); sign=1 if curve[j]>=0 else -1
    if j in (0,len(curve)-1) or abs(curve[j])<.90:return None
    remote=abs(LAG_MS-LAG_MS[j])>.12
    if np.max(abs(curve[remote]))>abs(curve[j])-.08:return None
    coarse=LAG_MS[j]
    # Remove coarse delay before fitting residual phase. No phase unwrap
    # through weak or unrelated frequencies; fit each band separately.
    fits=[];errors=[]
    for idx,w in zip(selected,weights):
        f=F[idx]
        residual=np.angle(sign*cross[idx]*np.exp(2j*np.pi*f*coarse/1000))
        if np.sqrt(np.sum(w*residual**2))>.35:return None
        centered=f-np.sum(w*f)
        slope=np.sum(w*centered*residual)/np.sum(w*centered**2)
        fit=coarse-slope*1000/(2*np.pi)
        fits.append(fit)
    if abs(fits[0]-fits[1])>.035 or max(abs(v-coarse) for v in fits)>.04:return None
    delay=float(np.mean(fits))
    for idx,w in zip(selected,weights):
        residual=np.angle(sign*cross[idx]*np.exp(2j*np.pi*F[idx]*delay/1000))
        errors.append(float(np.sqrt(np.sum(w*residual**2))))
    if max(errors)>.30:return None
    return dict(delay_ms=round(delay,5),mid_ms=round(float(fits[0]),5),high_ms=round(float(fits[1]),5),
                coherence=round(float(np.mean([np.sum(w*coh[idx]) for idx,w in zip(selected,weights)])),3),
                phase_error_deg=round(float(np.degrees(max(errors))),1),polarity=sign)


def measure(audio,channels=2,input_rate=44100):
    """At most 12 independent one-second frames per already decoded excerpt."""
    if channels!=2 or audio.ndim!=2 or audio.shape[1]!=2:
        return dict(tested=0,frames=[],reason='Requires two original audio channels.')
    if input_rate<12000:
        return dict(tested=0,frames=[],reason='Original sampling rate is too low for two-band phase comparison.')
    y=signal.resample_poly(np.asarray(audio[:44100*12],np.float64),1,2,axis=0)
    ceiling=min(6000,input_rate*.45)
    frames=[];tested=len(y)//FS
    for i in range(tested):
        f=_frame(y[i*FS:(i+1)*FS],ceiling)
        if f is not None:frames.append(dict(f,time=i+.5))
    return dict(tested=tested,frames=frames,high_limit_hz=ceiling)


def summarize(sections):
    """Do not treat isolated accepted frames or mixed-polarity fits as a global shift."""
    tested=sum(s.get('tested',0) for s in sections)
    frames=[dict(f,time_s=round(s.get('start',0)+f['time'],2)) for s in sections for f in s.get('frames',[])]
    good=[s for s in sections if len(s.get('frames',[]))>=max(4,.4*s.get('tested',0))]
    result=dict(status='unmeasurable',tested=tested,accepted=len(frames),qualified_sections=len(good),
                sections=[dict(start=s.get('start',0),tested=s.get('tested',0),accepted=len(s.get('frames',[])),reason=s.get('reason')) for s in sections])
    if not good:
        result['reason']='Not enough broadband shared sound with a repeatable two-band phase fit. Independent stereo content, narrow bandwidth or noise can prevent measurement.'
        return result
    used=[f for s in good for f in s['frames']]
    polarity=1 if sum(f['polarity']==1 for f in used)>=.9*len(used) else -1 if sum(f['polarity']==-1 for f in used)>=.9*len(used) else 0
    if not polarity:
        result['reason']='Shared phase fits have inconsistent polarity; no single offset is reported.'
        return result
    used=[f for f in used if f['polarity']==polarity]
    if any(sum(f['polarity']==polarity for f in s['frames'])<max(4,.4*s['tested']) for s in good):
        result['reason']='Polarity-consistent fits are too sparse across excerpts.'
        return result
    delays=np.array([f['delay_ms'] for f in used])
    lo,hi=np.percentile(delays,[10,90]); med=float(np.median(delays)); span=float(hi-lo)
    # Small offsets under 0.025 ms are not interpreted as physical shifts.
    if span>=.045:status='varying'
    elif abs(med)>=.025 and (lo>.012 or hi<-.012):status='stable'
    elif max(abs(lo),abs(hi))<.025:status='aligned'
    else:status='uncertain'
    result.update(status=status,median_ms=round(med,4),p10_ms=round(float(lo),4),p90_ms=round(float(hi),4),
                  span_ms=round(span,4),polarity=polarity,used=len(used),coherence=round(float(np.median([f['coherence'] for f in used])),3),
                  phase_error_deg=round(float(np.median([f['phase_error_deg'] for f in used])),1),frames=used)
    for a,s in zip(result['sections'],sections):
        vals=[v['delay_ms'] for v in s.get('frames',[]) if v['polarity']==polarity]
        if s in good and len(vals)>=max(4,.4*s['tested']):
            a['median_ms']=round(float(np.median(vals)),4)
            a['span_ms']=round(float(np.ptp(np.percentile(vals,[10,90]))),4)
    return result


def tape_alignment_weight(q):
    """Target *applied* stereo-family points, before shared family cap.
    A repeated coherent shift is a tape-compatible observation, not a
    cassette identification. Fixed identical electronic skew is weaker.
    Do not reward near-zero, uncertain, inverted or failed phase fits.
    """
    if not isinstance(q,dict) or q.get('status') not in ('stable','varying') or q.get('polarity')!=1:return 0.
    n=q.get('qualified_sections',0)
    if n<1 or q.get('used',0)<4:return 0.
    span=q.get('span_ms',0)
    if q['status']=='stable' and abs(q.get('median_ms',0))<.025:return 0.
    if q['status']=='varying' and span<.045:return 0.
    if span<=.0015:return .15
    if n<2:return .85 if q['status']=='stable' else 1.0
    return 1.6 if q['status']=='stable' else 2.2
