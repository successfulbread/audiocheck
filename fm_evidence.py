"""Conservative codec and FM stereo reception clues; not source identification.

LAME lowpass is a declared setting, not a measured -3 dB edge. Mutagen's
Xing parser reads the structured first MPEG frame (not arbitrary tag text).
"""
from __future__ import annotations
import numpy as np
from mutagen.mp3 import MP3
from mutagen.mp3._util import XingHeader


def encoder_filter(path, metadata):
    if metadata.get('codec') != 'mp3':
        return {}
    try:
        info = MP3(path).info
        if info.layer != 3:
            return {}
        with open(path, 'rb') as stream:
            stream.seek(info.frame_offset + XingHeader.get_offset(info))
            xing = XingHeader(stream)
        tag = xing.lame_header
        if tag is None or not xing.lame_version_desc:
            return {}
        hz = tag.lowpass_filter
        if not 1000 <= hz <= min(25000, info.sample_rate / 2 + 100):
            return {}
        return {'encoder_lowpass_khz': round(hz / 1000, 2),
                'encoder_filter_source': 'LAME '+xing.lame_version_desc+' Xing/Info header (declared, not independently verified)'}
    except Exception:
        # Malformed or absent optional headers must not affect decoding.
        return {}


def stereo_reception_window(audio, original_rate, channels, fs=44100):
    """Screen quiet, correlated programme frames for diffuse side-channel noise.

    Music mixes, stereo effects, tape and codec processing can mimic this.
    Use bounded batches of nonoverlapping 0.25-second frames; no full STFT.
    """
    if channels != 2 or audio.shape[1] != 2 or original_rate < 16000:
        return {}
    width=fs//4; n=len(audio)//width
    if n<12:return {}
    freq=np.fft.rfftfreq(width,1/fs); win=np.hanning(width)
    midband=(freq>=350)&(freq<2500)
    highband=(freq>=4500)&(freq<min(7500,original_rate/2-250))
    if highband.sum()<100:return {}
    stats=[]
    for i in range(n):
        x=audio[i*width:(i+1)*width].astype(float)
        mid=(x[:,0]+x[:,1])*.5; side=(x[:,0]-x[:,1])*.5
        m=np.abs(np.fft.rfft(mid*win))**2; s=np.abs(np.fft.rfft(side*win))**2
        midpower=m[midband].sum(); sidepower=s[midband].sum()
        highm=m[highband]; highs=s[highband]
        # Median bin power avoids narrow peaks dominating the noise estimate.
        ratio=10*np.log10((np.median(highs)+1e-20)/(np.median(highm)+1e-20))
        lowratio=10*np.log10((sidepower+1e-20)/(midpower+1e-20))
        # Average small adjacent bins before flatness to reduce random FFT variance.
        bins=highs[:len(highs)//8*8].reshape(-1,8).mean(axis=1)
        flat=float(np.exp(np.log(bins+1e-20).mean())/(bins.mean()+1e-20))
        stats.append((i*.25,10*np.log10(np.mean(mid**2)+1e-20),lowratio,ratio,flat,10*np.log10(np.mean(side**2)+1e-20)))
    a=np.asarray(stats); quiet=np.percentile(a[:,1],35)
    eligible=(a[:,1]<=quiet+3)&(a[:,1]>-75)&(a[:,2]<-12)
    candidate=eligible&(a[:,3]>6)&(a[:,4]>.60)&(a[:,5]>-95)
    # Multiple separated intervals, not a single noise burst.
    c=a[candidate]; q=a[eligible]
    supported=bool(len(c)>=4 and c[-1,0]-c[0,0]>=1 and len(c)>=.45*len(q))
    spread=float(np.percentile(q[:,3],90)-np.percentile(q[:,3],10)) if len(q)>=8 else None
    return {'tested_frames':n,'eligible_frames':len(q),'candidate_frames':len(c),
            'median_side_mid_high_db':round(float(np.median(q[:,3])),2) if len(q) else None,
            'median_side_mid_low_db':round(float(np.median(q[:,2])),2) if len(q) else None,
            'median_side_flatness':round(float(np.median(q[:,4])),3) if len(q) else None,
            'side_ratio_spread_db':round(spread,2) if spread is not None else None,
            'candidate':supported}


def consolidate_reception(windows):
    entries=[w['fm_reception'] for w in windows if w.get('fm_reception')]
    n=sum(v['candidate'] for v in entries)
    return {'result':'Diffuse stereo-difference noise candidate' if n else 'No qualifying stereo-difference noise' if entries else 'Not measurable',
            'certainty':'Tentative' if n else 'Not detected' if entries else 'Not measurable',
            'metrics':{'tested_excerpts':len(entries),'candidate_excerpts':n,
                       'eligible_frames':sum(v['eligible_frames'] for v in entries),
                       'candidate_frames':sum(v['candidate_frames'] for v in entries)},
            'excerpt_measurements':entries}


def spectral_edge_stability(audio, original_rate, edge_khz, fs=44100):
    """Describe short-term edge stability and spectral holes, not their cause.

    A fixed encoder lowpass can be just as stable as a broadcast filter; music
    itself can make holes. These data never earn independent origin points.
    """
    if edge_khz is None or original_rate/2 < edge_khz*1000+1500:
        return {}
    size=4096; frames_per_second=fs//size; block=size*frames_per_second
    freqs=np.fft.rfftfreq(size,1/fs); taper=np.hanning(size)
    centers=np.arange(5250,min(20000,original_rate/2)-125,250.)
    bins=[(freqs>=c-125)&(freqs<c+125) for c in centers]
    edges=[]; holes=0; tested=0; useful=0
    for start in range(0,len(audio)-block+1,block):
        x=audio[start:start+block].reshape(frames_per_second,size,-1)
        p=np.mean(np.abs(np.fft.rfft(x*taper[None,:,None],axis=1))**2,axis=(0,2))
        values=10*np.log10(np.array([np.median(p[b]) for b in bins])+1e-22)
        mid=(freqs>=500)&(freqs<3000)
        ref=10*np.log10(np.percentile(p[mid],75)+1e-22)
        levels=values-ref; tested+=1
        if ref<-45 or np.max(levels)<-40:continue
        useful+=1
        before=levels[:-2]; middle=levels[1:-1]; after=levels[2:]
        mask=(centers[1:-1]<edge_khz*1000-500)&(centers[1:-1]>=8000)
        holes+=int(np.count_nonzero(mask&(before>-40)&(after>-40)&(middle<np.minimum(before,after)-12)))
        candidates=[]
        for edge in np.arange(max(13000,edge_khz*1000-1500),min(17500,edge_khz*1000+1500)+1,250.):
            lo=levels[(centers>=edge-1250)&(centers<edge-250)]
            hi=levels[(centers>=edge+250)&(centers<edge+1250)]
            if len(lo)<3 or len(hi)<3:continue
            if np.median(lo)>-40 and np.median(lo)-np.median(hi)>=18 and np.median(hi)<-23:
                candidates.append(edge/1000)
        if candidates:edges.append(candidates[0])
    return {'short_frames_tested':tested,'short_frames_usable':useful,'short_frames_with_edge':len(edges),
            'short_edge_span_khz':round(max(edges)-min(edges),2) if len(edges)>=2 else None,
            'short_edge_median_khz':round(float(np.median(edges)),2) if edges else None,
            'local_spectral_holes':holes}
