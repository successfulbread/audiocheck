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


def stereo_reception_window(audio, original_rate, channels, fs=44100, *, programme_khz=None):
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
    upperband=(freq>=8000)&(freq<min(14000,original_rate/2-500))
    stats=[]; upper_stats=[]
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
        upperratio=10*np.log10((np.median(s[upperband])+1e-20)/(np.median(m[upperband])+1e-20)) if upperband.sum()>=100 else np.nan
        bands=[]
        for lo,hi in ((8000,10000),(10000,12000),(12000,14000)):
            mask=(freq>=lo)&(freq<min(hi,original_rate/2-500))
            if mask.sum()<200: continue
            sm=s[mask]; mm=m[mask]; groups=sm[:len(sm)//8*8].reshape(-1,8).mean(axis=1)
            flatness=float(np.exp(np.mean(np.log(groups+1e-20)))/(np.mean(groups)+1e-20))
            bands.append((10*np.log10((np.median(sm)+1e-20)/(np.median(mm)+1e-20)),flatness,10*np.log10(2*np.sum(sm)/(width*np.sum(win*win))+1e-20)))
        upper_stats.append(bands)
        stats.append((i*.25,10*np.log10(np.mean(mid**2)+1e-20),lowratio,ratio,flat,10*np.log10(np.mean(side**2)+1e-20),upperratio,10*np.log10((highm.sum()+1e-20)/(midpower+1e-20))))
    a=np.asarray(stats); quiet=np.percentile(a[:,1],35)
    eligible=(a[:,1]<=quiet+3)&(a[:,1]>-75)&(a[:,2]<-12)
    candidate=eligible&(a[:,3]>6)&(a[:,4]>.60)&(a[:,5]>-95)
    # Multiple separated intervals, not a single noise burst.
    c=a[candidate]; q=a[eligible]
    supported=bool(len(c)>=4 and c[-1,0]-c[0,0]>=1 and len(c)>=.45*len(q))
    spread=float(np.percentile(q[:,3],90)-np.percentile(q[:,3],10)) if len(q)>=8 else None
    # Receiver blend may narrow stereo while reducing treble. Reuse FFTs;
    # changes in programme and mastering can produce the same pattern.
    delta=np.diff(a,axis=0)
    stable=(np.abs(delta[:,1])<=3)&(a[1:,1]>-65)&(a[:-1,1]>-65)
    changes=stable&(np.abs(delta[:,2])>=5)&(np.abs(delta[:,7])>=4)&(np.sign(delta[:,2])==np.sign(delta[:,7]))
    blend={'eligible_transitions':int(stable.sum()),'coincident_changes':int(changes.sum()),'candidate':bool(changes.sum()>=3 and stable.sum()>=8)}
    upper={}
    if upper_stats and len(upper_stats[0])==3 and (programme_khz is None or programme_khz>=14.5):
        u=np.asarray(upper_stats); valid=(a[:,1]>-75)&(a[:,2]<-8)&(u[:,:,2].min(axis=1)>-92)
        good=valid&(np.sum((u[:,:,0]>=3)&(u[:,:,1]>=.55),axis=1)>=2)&(u[:,2,0]-u[:,0,0]>=2)
        v=u[valid]; count=int(good.sum()); total=int(valid.sum())
        upper={'eligible_frames':total,'matching_frames':count,'candidate':bool(total>=8 and count>=6 and count>=.45*total and np.ptp(a[good,0])>=1.5),'band_side_mid_db':np.round(np.median(v[:,:,0],axis=0),2).tolist() if total else [],'band_flatness':np.round(np.median(v[:,:,1],axis=0),3).tolist() if total else [],'bands_hz':[[8000,10000],[10000,12000],[12000,14000]]}
    return {'upper_reception':upper,'stereo_blend':blend,'tested_frames':n,'eligible_frames':len(q),'candidate_frames':len(c),
            'median_side_mid_high_db':round(float(np.median(q[:,3])),2) if len(q) else None,
            'median_side_mid_low_db':round(float(np.median(q[:,2])),2) if len(q) else None,
            'median_side_flatness':round(float(np.median(q[:,4])),3) if len(q) else None,
            'side_ratio_spread_db':round(spread,2) if spread is not None else None,
            'upper_side_mid_db':round(float(np.median(q[:,6])),2) if len(q) and np.all(np.isfinite(q[:,6])) else None,
            'candidate':supported}


def consolidate_reception(windows):
    entries=[w['fm_reception'] for w in windows if w.get('fm_reception')]
    n=sum(v['candidate'] for v in entries)
    upper_n=sum(bool((v.get('upper_reception') or {}).get('candidate')) for v in entries)
    return {'result':'Diffuse stereo-difference noise candidate' if n else 'No qualifying stereo-difference noise' if entries else 'Not measurable',
            'certainty':'Tentative' if n else 'Not detected' if entries else 'Not measurable',
            'metrics':{'tested_excerpts':len(entries),'candidate_excerpts':n,'upper_noise_candidate_excerpts':upper_n,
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
    edges=[]; holes=0; tested=0; useful=0; holeframes=0; recovery=0; widths=[]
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
        count=int(np.count_nonzero(mask&(before>-40)&(after>-40)&(middle<np.minimum(before,after)-12)))
        holes+=count; holeframes+=bool(count)
        upper=levels[(centers>=edge_khz*1000+500)&(centers<edge_khz*1000+1750)]
        lower=levels[(centers>=edge_khz*1000-1500)&(centers<edge_khz*1000-500)]
        if len(upper)>=3 and len(lower)>=3 and np.median(lower)>-40 and np.median(upper)>max(-40,np.median(lower)-12):recovery+=1
        candidates=[]
        for edge in np.arange(max(13000,edge_khz*1000-1500),min(17500,edge_khz*1000+1500)+1,250.):
            lo=levels[(centers>=edge-1250)&(centers<edge-250)]
            hi=levels[(centers>=edge+250)&(centers<edge+1250)]
            if len(lo)<3 or len(hi)<3:continue
            left=float(np.median(lo)); right=float(np.median(hi))
            if left>-40 and left-right>=18 and right<-23:
                local=levels[(centers>=edge-500)&(centers<edge)]
                next_=levels[(centers>=edge)&(centers<edge+500)]
                contrast=float(np.median(local)-np.median(next_)) if len(local) and len(next_) else 0
                candidates.append((left-right+contrast,edge/1000,left,right))
        if candidates:
            _,e,left,right=max(candidates); edges.append(e)
            # 10–90% of the measured dB step, coarse 250 Hz resolution.
            region=(centers>=e*1000-1250)&(centers<=e*1000+1250)
            c=centers[region]; z=levels[region]; delta=left-right
            a=c[(c<=e*1000)&(z>=left-.1*delta)]
            b=c[(c>=e*1000)&(z<=left-.9*delta)]
            if len(a) and len(b):widths.append((b[0]-a[-1])/1000)
    return {'short_frames_tested':tested,'short_frames_usable':useful,'short_frames_with_edge':len(edges),
            'short_edge_span_khz':round(max(edges)-min(edges),2) if len(edges)>=2 else None,
            'short_edge_median_khz':round(float(np.median(edges)),2) if edges else None,
            'transition_width_khz':round(float(np.median(widths)),2) if widths else None,
            'spectral_hole_frames':holeframes,'upper_recovery_frames':recovery,'local_spectral_holes':holes}


def persistent_upper_side_shape(reception):
    """Very repeatable rising difference-channel noise in the FM audio band.

    A useful reception-compatible shape even when sampling removed the pilot.
    Other stereo decorrelation and equalization can still produce it.
    """
    entries=(reception or {}).get('excerpt_measurements') or []
    good=[]
    for i,e in enumerate(entries):
        u=e.get('upper_reception') or {}
        ratios=u.get('band_side_mid_db') or []
        flats=u.get('band_flatness') or []
        total=u.get('eligible_frames',0)
        if len(ratios)!=3 or len(flats)!=3 or not u.get('candidate') or total<16:continue
        if (u.get('matching_frames',0)>=.85*total and min(flats)>=.65 and
            ratios[1]-ratios[0]>=2 and ratios[2]-ratios[1]>=2 and
            ratios[2]-ratios[0]>=6 and ratios[2]>=8):
            good.append(dict(excerpt=i,ratios_db=list(ratios),flatness=list(flats),
                             matched=u['matching_frames'],eligible=total))
    if len(good)<2 or len(good)<.8*len(entries):return []
    if max(max(v['ratios_db'][i] for v in good)-min(v['ratios_db'][i] for v in good) for i in range(3))>2:return []
    return good


def persistent_inner_am_edge(response):
    """Find a repeated narrow programme edge below a higher stored edge.

    This can survive a noisy receiver or an archival recording with a higher
    encoder cutoff. An earlier speech or recording filter can imitate it.
    """
    entries=(response or {}).get('excerpt_measurements') or []
    if len(entries)<2:return []
    best=[]
    for center in np.arange(2.5,6.26,.25):
        matches=[]
        for i,e in enumerate(entries):
            candidates=[v for v in e.get('filter_steps',[]) if
                2.5<=v.get('edge_khz',0)<=6.25 and abs(v['edge_khz']-center)<=.4
                and v.get('drop_db',0)>=18 and e.get('range_khz',0)>=v['edge_khz']+2]
            if candidates:
                v=max(candidates,key=lambda v:v['drop_db'])
                matches.append(dict(excerpt=i,edge_khz=float(v['edge_khz']),drop_db=float(v['drop_db'])))
        if len(matches)>len(best):best=matches
    return best if len(best)>=max(2,np.ceil(len(entries)*2/3)) else []
