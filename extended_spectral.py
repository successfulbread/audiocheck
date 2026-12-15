"""Bounded full-recording frequency-response and stationary-noise screening.

A spectral depression or stationary shelf is an observation, not a station ID.
No filenames or reference labels enter these measurements.
"""
from __future__ import annotations
import math
import numpy as np
from scipy import signal, ndimage

FS=44100
BLOCK=5
WIDTHS=(22.,45.,85.,140.)


def _profile(block, native_rate, channels):
    # Mean channel powers, not a mono mix: opposite phase cannot create a dip.
    x=np.asarray(block,dtype=np.float64)
    if x.ndim==1:x=x[:,None]
    x=x[:,:max(1,min(channels,x.shape[1]))]
    f,_,frames=signal.spectrogram(x,fs=FS,nperseg=16384,noverlap=8192,window="hann",axis=0,detrend="constant",scaling="density")
    frames=frames.mean(axis=1)
    p=np.median(frames,axis=1)
    overall=float(np.mean(x*x))
    if overall<1e-12:return None,None
    mid=(f>=500)&(f<3000); hi=(f>=13000)&(f<15000)
    shelf=None
    if native_rate>=31000 and hi.sum()>100:
        z=p[hi]; m=float(np.sum(p[mid])*(f[1]-f[0])); h=float(np.sum(z)*(f[1]-f[0]))
        flat=float(np.exp(np.mean(np.log(z+1e-28)))/(np.mean(z)+1e-28))
        thirds=[float(np.mean(v)) for v in np.array_split(z,3)]
        slope=10*np.log10((max(thirds)+1e-28)/(min(thirds)+1e-28))
        shelf=(10*np.log10(max(h,1e-28)),10*np.log10(max(m,1e-28)),flat,float(slope))
    if native_rate<22900:return None,shelf
    target=(f>=9500)&(f<=10500)
    if 10*np.log10(max(float(np.mean(p[target]))*1000,1e-30)/max(overall,1e-24))<-75:return None,shelf
    band=(f>=8750)&(f<=11450); f=f[band]; p=p[band]; df=float(f[1]-f[0])
    return (f,ndimage.gaussian_filter1d(10*np.log10(np.maximum(p,1e-28)),6/df),df,frames[band].astype(np.float32)),shelf


def summarize_notch(profiles, depth_curve, total_blocks):
    if not profiles:return {'tested_blocks':total_blocks,'usable_blocks':0,'qualified':False}
    f,_,df,_=profiles[0]; rows=np.stack([p[1] for p in profiles]); pooled=np.median(np.concatenate([p[3] for p in profiles],axis=1),axis=1); center_profile=ndimage.gaussian_filter1d(10*np.log10(np.maximum(pooled.astype(float),1e-28)),6/df)
    search=(f>=9550)&(f<=10475); control=((f>=8920)&(f<=9420))|((f>=10650)&(f<=11060))
    candidates=[]
    for w in WIDTHS:
        d,b,*_=depth_curve(f,center_profile,df,w)
        ix=np.flatnonzero(search&(b>=.95))
        if not ix.size:continue
        i=int(ix[np.argmax(d[ix])]); c=float(np.percentile(np.where(b[control]>=.95,np.maximum(d[control],0),0),95))
        candidates.append((float(d[i]),i,w,float(b[i]),c))
    if not candidates:return {'tested_blocks':total_blocks,'usable_blocks':len(rows),'qualified':False}
    depth,i,w,bilateral,control95=max(candidates,key=lambda v:v[0]); hz=float(f[i]); near=np.abs(f-hz)<=65
    hits=[]
    for row in rows:
        d,b,*_=depth_curve(f,row,df,w); ix=np.flatnonzero(near&(d>=1.85)&(b>=1.10))
        if ix.size:hits.append(float(f[ix[np.argmax(d[ix])]]))
    n=len(rows); k=len(hits); occ=k/n; advantage=depth-control95
    # Compare the same trough and same width in every block. Missing usable
    # high frequencies do not count as hits; require broad temporal coverage.
    spread=float(np.percentile(hits,90)-np.percentile(hits,10)) if hits else None
    qualified=bool(n>=6 and n>=.65*total_blocks and depth>=2.75 and bilateral>=1.5 and advantage>=1.25 and occ>=.85 and spread is not None and spread<=100)
    return {'frequency_hz':round(hz,2),'depth_db':round(depth,2),'bilateral_db':round(bilateral,2),'control95_db':round(control95,2),'advantage_db':round(advantage,2),'width_hz':w,'tested_blocks':total_blocks,'usable_blocks':n,'matching_blocks':k,'occurrence_percent':round(100*occ,1),'center_spread_hz':round(spread,1) if spread is not None else None,'qualified':qualified}


def summarize_shelf(shelves, total_blocks):
    if not shelves:return {'tested_blocks':total_blocks,'usable_blocks':0,'qualified':False}
    a=np.asarray(shelves); h,m,flat,tilt=a.T
    spread=float(np.percentile(h,90)-np.percentile(h,10)); midspan=float(np.percentile(m,90)-np.percentile(m,10)); med=float(np.median(h)); rel=float(np.median(h-m))
    hits=(np.abs(h-med)<=1.5)&(flat>=.75)&(tilt<=8)&(h>=-95)&(h<=-18)&(m-h>=15)
    n=len(a); k=int(hits.sum()); corr=float(np.corrcoef(h,m)[0,1]) if np.std(h)>.01 and np.std(m)>.01 else None
    # Stable flat noise is not itself FM; common to tape, codecs, dither.
    # Require changing programme and weak dependence or tiny relative swing.
    independent=midspan>=4 and (corr is not None and abs(corr)<=.45 or spread<=2.0 and midspan>=2.5*spread)
    qualified=bool(n>=6 and n>=.65*total_blocks and k>=math.ceil(.8*n) and spread<=2.5 and independent and -80<=rel<=-15)
    return {'band_hz':[13000,15000],'tested_blocks':total_blocks,'usable_blocks':n,'matching_blocks':k,'flatness':round(float(np.median(flat)),3),'median_spectrum_band_level_dbfs':round(med,2),'relative_db':round(rel,2),'level_spread_db':round(spread,2),'mid_spread_db':round(midspan,2),'mid_correlation':round(corr,3) if corr is not None else None,'qualified':qualified}


def scan_recording(path, metadata, decode_window, depth_curve):
    """Nonoverlapping 5s blocks; bounded 30s decodes; at most 300s scanned."""
    duration=min(float(metadata['duration']),300.); n=int(duration//BLOCK)
    if n<6:return {}
    profiles=[]; shelves=[]; count=0
    for start in range(0,n*BLOCK,30):
        seconds=min(30,n*BLOCK-start)
        audio=decode_window(path,start,seconds)
        for j in range(len(audio)//(FS*BLOCK)):
            block=audio[j*FS*BLOCK:(j+1)*FS*BLOCK]
            p,s=_profile(block,int(metadata['input_rate']),int(metadata['channels']))
            count+=1
            if p is not None:profiles.append(p)
            if s is not None:shelves.append(s)
        del audio
    return {'notch':summarize_notch(profiles,depth_curve,n),'stationary_upper':summarize_shelf(shelves,n),'decoded_blocks':count,'block_seconds':BLOCK,'duration_screened_s':count*BLOCK}


def apply_notch_screen(original, scan):
    """Preserve strong excerpt consensus; add only a tentative full-file route."""
    data=scan.get('notch') or {}
    if not data:return original
    out=dict(original); metrics=dict(out.get('metrics') or {}); metrics['whole_file_notch']=data; out['metrics']=metrics
    if out.get('certainty') in ('High','Strong','Possible','Tentative') or not data.get('qualified'):return out
    out.update(result='Tentative persistent 10 kHz dip detected (NDR-compatible)',certainty='Tentative',detail=(f"A two-sided dip near {data['frequency_hz']:,.0f} Hz is {data['depth_db']:.2f} dB below its shoulders, with {data['matching_blocks']}/{data['usable_blocks']} usable five-second blocks matching ({data['occurrence_percent']:.1f}%; {data['tested_blocks']} blocks scheduled). A shallow, persistent filter observation; tape transfer, equalization or encoding could imitate it. NDR and FM attribution remain unconfirmed."))
    metrics.update(notch_median_hz=data['frequency_hz'],notch_candidate_hz=data['frequency_hz'],notch_depth_db=data['depth_db'],notch_bilateral_db=data['bilateral_db'],notch_control_advantage_db=data['advantage_db'],notch_occurrence_percent=data['occurrence_percent'],notch_sections=data['matching_blocks'],notch_tested_sections=data['usable_blocks'],notch_width_hz=data['width_hz'],notch_tier='whole_file_tentative')
    return out
