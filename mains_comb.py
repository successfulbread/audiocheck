"""Whole-file, harmonic-comb mains screening; not ENF authentication.
Harmonics are normalized by their own local background and combined at a
common fundamental. Independent nonoverlapping blocks, not FFT bins, vote.
"""
import numpy as np
from scipy import signal, ndimage
import subprocess
import math

RATE=2000
BLOCK=8


def _family(p, f, nominal, channel):
    # Common 300/600 Hz lines do not discriminate the two mains families.
    hs=np.array([h for h in range(1,601//nominal+1) if (nominal*h)%300])
    # Narrow shared-root search; a modest offset accommodates analogue speed.
    roots=nominal+np.arange(-.6,.6001,.005)
    # Compare with off-family combs to guard against broad musical structure.
    null=nominal+np.r_[np.arange(-3,-.79,.035),np.arange(.8,3.01,.035)]
    grid=np.r_[roots,null]
    df=f[1]-f[0]
    log=10*np.log10(np.maximum(p,1e-24))
    # Broad floor and close shoulders: a sloping bass spectrum is not a line.
    broad=ndimage.median_filter(log,size=(1,max(3,2*round(3/df)+1)),mode='nearest')
    def interp(values, hz):
        idx=np.clip(hz/df,0,len(f)-2); j=idx.astype(int); a=idx-j
        return values[:,j]*(1-a)+values[:,j+1]*a
    freq=grid[:,None]*hs[None,:]
    peak=interp(log,freq)
    floor=interp(broad,freq)
    sides=np.stack([interp(log,freq+d) for d in (-1.25,-.875,-.5,.5,.875,1.25)])
    prominence=np.minimum(peak-floor,peak-np.median(sides,axis=0))
    # Below numerical / decode residue floor does not vote.
    prominence=np.where(peak>=-125,prominence,-30.)
    # Robust temporal summaries; clip each harmonic to prevent one from dominating.
    median=np.median(prominence,axis=0)
    fraction=np.mean(prominence>=3,axis=0)
    merit=np.sum(np.clip(median-0.7,0,12)*np.clip((fraction-.20)/.55,0,1),axis=1)
    # Two independent frequency lines required for a convincing comb. A single
    # line can still yield a tentative lead if it is sufficiently persistent.
    j=int(np.argmax(merit[:len(roots)])); root=float(grid[j]); v=prominence[:,j,:]
    med=median[j]; frac=fraction[j]
    bg=float(np.quantile(merit[len(roots):],.95)); contrast=float(merit[j]-bg)
    recurring=(med>=1.3)&(frac>=.38)
    strong=(med>=9)&(frac>=.75)
    matches=(v>=8)&strong[None,:]
    coherent=int(np.sum(np.sum(matches,axis=1)>=2))
    # Weak, repeatable combs can be reported without claiming electrical origin.
    score=max(0.,contrast)*min(1.,int(recurring.sum())/2) if recurring.any() else 0.
    # Do not infer a preference from a single chance or broad peak.
    if (recurring.sum()==1 and not strong.any()) or (len(p)<8 and not strong.any()):score=0.
    # A second similarly strong, incompatible root within the same family
    # prevents confirmation (e.g. unrelated musical tones).
    rival_root=(abs(roots-root)>.16)&(np.sum((median[:len(roots)]>=9)&(fraction[:len(roots)]>=.75),axis=1)>=2)
    internal_conflict=bool(np.any(rival_root & (merit[:len(roots)]>=.70*merit[j])))
    rows=[]
    for i,h in enumerate(hs):
        if not recurring[i] and not strong[i]:continue
        # Report separately observed peaks, not fabricated exact comb teeth.
        target=root*h; near=np.flatnonzero(abs(f-target)<=.25)
        avg=np.median(p,axis=0)
        k=int(near[np.argmax(avg[near])]) if len(near) else int(round(target/df))
        q=np.log(np.maximum(avg[k-1:k+2],1e-24)); den=q[0]-2*q[1]+q[2]
        hz=float(f[k]+np.clip(.5*(q[0]-q[2])/den if abs(den)>1e-10 else 0.,-.5,.5)*df)
        rows.append({'harmonic':int(h),'frequency_hz':round(hz,3),'comb_frequency_hz':round(float(target),3),'prominence_db':round(float(med[i]),2),'matching_blocks':int(np.sum(v[:,i]>=3)),'strong':bool(strong[i])})
    # Require agreement of measured roots as well as repeated local contrast.
    strong_roots=[r['frequency_hz']/r['harmonic'] for r in rows if r['strong']]
    agree=len(strong_roots)>=2 and max(strong_roots)-min(strong_roots)<=.12
    confirmed=bool(not internal_conflict and agree and coherent>=max(2,math.ceil(.55*len(p))) and contrast>=5)
    return {'base_hz':nominal,'score':round(float(score),3),'fundamental_hz':round(root,4),'channel':channel,'harmonics':rows,'tested_blocks':len(p),'coherent_sections':coherent,'strong_harmonics':int(strong.sum()),'recurring_harmonics':int(recurring.sum()),'off_comb_score':round(bg,2),'comb_raw_score':round(float(merit[j]),2),'confirmed':confirmed,'internal_conflict':internal_conflict}


def assess(samples, rate=RATE):
    x=np.asarray(samples,dtype=float)
    if x.ndim==1:x=x[:,None]
    if len(x)<4*rate:raise ValueError('Less than four seconds decoded')
    # Use all complete independent blocks; keep a >=4 s remainder by using
    # equal-length blocks, so no recording tail is silently omitted.
    n=max(1,len(x)//(BLOCK*rate));
    if n==1 and len(x)>=8*rate:n=2
    size=len(x)//n
    taper=signal.windows.hann(size,sym=False); f=np.fft.rfftfreq(size,1/rate)
    channels=[(x[:,0],'Left' if x.shape[1]>1 else 'Mono')]
    if x.shape[1]>1 and not np.array_equal(x[:,0],x[:,1]):
        channels += [(x[:,1],'Right'),((x[:,0]+x[:,1])*.5,'Mid'),((x[:,0]-x[:,1])*.5,'Side')]
    candidates={50:[],60:[]}
    for y,label in channels:
        frames=y[:n*size].reshape(n,size); active=np.mean(frames**2,axis=1)>1e-14
        if not active.any():continue
        p=2*abs(np.fft.rfft(frames[active]*taper,axis=1))**2/(taper.sum()**2)
        for base in candidates:candidates[base].append(_family(p,f,base,label))
    families=[]
    for base, opts in candidates.items():
        families.append(max(opts,key=lambda a:(a['confirmed'],a['score'])) if opts else {'base_hz':base,'score':0.,'fundamental_hz':None,'harmonics':[],'tested_blocks':0,'coherent_sections':0,'strong_harmonics':0,'recurring_harmonics':0,'confirmed':False})
    # Normalize decision by comparable independent family scores. No automatic
    # geographical or playback-speed claim from weak evidence.
    top,rival=sorted(families,key=lambda a:(a['confirmed'],a['score']),reverse=True)
    base=top['base_hz']; delta=top['score']-rival['score']
    metrics={'families':families,'method':'full-file harmonic comb','scanned_seconds':round(n*size/rate,2),'block_seconds':round(size/rate,2),'block_count':n,'max_harmonic_hz':600,'fft_resolution_hz':round(rate/size,4)}
    clear=top['confirmed'] and not rival['confirmed'] and top['coherent_sections']>=3 and top['strong_harmonics']>=3 and delta>=5 and rival['score']<.5*top['score']
    likely=top['confirmed'] and not rival['confirmed'] and delta>=3 and rival['score']<.60*top['score']
    lead=top['score']>=.35 and delta>=max(.25,.12*top['score']) and not (top['confirmed'] and rival['confirmed'])
    if not (clear or likely or lead):
        return {'result':'Uncertain','certainty':'Unclear','detail':'Neither mains family has a sufficiently distinct repeatable harmonic pattern. Music, noise or filtering may mask electrical hum.','selected_hum_hz':None,'speed_reference_hz':None,'metrics':metrics}
    certainty='Strong' if clear else 'Possible' if likely else 'Tentative'
    region='50 Hz (Europe / Asia)' if base==50 else '60 Hz (North America and others)'
    if certainty=='Tentative':
        reason=f'Several measured frequencies fit the {base} Hz family better than {rival["base_hz"]} Hz, but music or noise could explain the weak pattern.' if top['recurring_harmonics']>1 else f'A recurring narrow line favours {base} Hz, but the other harmonics do not confirm electrical hum.'
        detail=reason+' This is a tentative preference, not a playback-speed or geographical reference.'
    else:
        detail=f'Repeated narrow lines fit a common {base} Hz fundamental in {top["coherent_sections"]} independent blocks, with weaker competing evidence. Electrical hum may have entered during any recording or copying stage.'
    return {'result':('Clear ' if clear else 'Likely ' if likely else 'Tentative ')+region,'certainty':certainty,'detail':detail,'selected_hum_hz':base,'speed_reference_hz':base if clear or likely else None,'metrics':metrics}


def scan_file(path):
    raw=subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(path),'-map','0:a:0','-vn','-t','300','-ac','2','-ar',str(RATE),'-f','f32le','pipe:1'],capture_output=True,timeout=35,check=True).stdout
    x=np.frombuffer(raw,dtype='<f4');return assess(x[:len(x)//2*2].reshape(-1,2))


def render_full_spectrogram(path, report):
    """Absolute-level whole-recording chart; no synthetic harmonic stripes."""
    import base64, io
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    raw=subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(path),'-map','0:a:0','-vn','-t','300','-ac','2','-ar',str(RATE),'-f','f32le','pipe:1'],capture_output=True,timeout=35,check=True).stdout
    x=np.frombuffer(raw,dtype='<f4');x=x[:len(x)//2*2].reshape(-1,2)
    families=(report.get('metrics') or {}).get('families',[])
    sel=next((a for a in families if a['base_hz']==report.get('selected_hum_hz')),max(families,key=lambda a:a['score'],default={}))
    label=sel.get('channel','Left'); y=x[:,1] if label=='Right' else .5*(x[:,0]-x[:,1]) if label=='Side' else .5*(x[:,0]+x[:,1]) if label=='Mid' else x[:,0]
    size=min(len(y),8*RATE); f,t,z=signal.stft(y,fs=RATE,nperseg=size,noverlap=size*3//4,boundary=None,padded=False)
    keep=(f>=40)&(f<=605); f=f[keep]; db=20*np.log10(np.maximum(abs(z[keep])*np.sqrt(2),1e-12))
    # Rendering resolution is independent of measurement resolution.
    step=max(1,math.ceil(len(f)/950)); f=f[::step];db=db[::step]
    fig=Figure(figsize=(7.6,3.8),dpi=100,facecolor='#f5f7fa'); FigureCanvasAgg(fig); ax=fig.subplots()
    high=float(np.percentile(db,99.7));low=high-60
    mesh=ax.pcolormesh(t,f,db,shading='auto',cmap='inferno',vmin=low,vmax=high,rasterized=True)
    ax.set(xlabel='Time in recording (seconds)',ylabel='Frequency (Hz)',ylim=(40,605),title=f'Whole-recording electrical spectrum ({label} channel)')
    ax.set_yticks([50,100,150,200,250,300,350,400,450,500,550,600]);ax.tick_params(labelsize=8)
    cb=fig.colorbar(mesh,ax=ax,pad=.04);cb.set_label('dBFS (windowed RMS)',fontsize=8)
    fig.tight_layout();buf=io.BytesIO();fig.savefig(buf,format='png',dpi=100)
    return {'image_base64':base64.b64encode(buf.getvalue()).decode('ascii'),'kind':'mains-full-spectrogram','caption':f'Whole-file low-frequency spectrum, {label} channel. Bright horizontal lines are recorded energy, not reference lines. The scan tests both families through 600 Hz; common 300 and 600 Hz harmonics do not discriminate them. The chart is display-downsampled; the detector uses full FFT resolution.'}
