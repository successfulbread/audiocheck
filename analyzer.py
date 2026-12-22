"""AudioCheQ v3.8.4 BETA: measured origin evidence.

Measures evidence, not proof of an original recording medium or location.
Uses FFmpeg/FFprobe to decode bounded, distributed windows from a file.
"""
from __future__ import annotations

import json
import math
import os
import re
from pathlib import Path
import subprocess
import tempfile
import logging
import time

import numpy as np
from scipy import ndimage, signal, integrate
from rhythm_screen import onset_profile, event_features, fit_screen, beat_match
from periodic_clicks import apply as apply_periodic_clicks, blocks_physical_timing
from refinement345 import faint_pilot_scan, apply_faint_pilot, polarity_suspected, waveform_fingerprints, summarize_shapes, observed_timing_clusters
from granular_crackle import measure_crackle, scan_surface
from calibration_evidence import under_music_floor, prior_filter_history, upper_band_character
from digital_precision import measure_precision, repeated_waveforms, summarize as summarize_precision
from evidence_policy import validate_click_rotation, harmonic_ratio
from musical_features import tempo_window, tempo_summary, key_window, key_summary, signal_window, signal_summary
from file_history import inspect_file
from metadata_inspector import inspect_metadata
from rds_inspector import inspect_rds
from observations import enrich_findings
from counter_evidence import quiet_tail_window, summarize_quiet
from origin_fusion import score_origin, mechanical_rotation_evidence
from codec_fingerprints import compare_codec
from fm_evidence import encoder_filter, stereo_reception_window, consolidate_reception, spectral_edge_stability
from spectral_fingerprints import matching_cluster, scan_file, wide_reference_candidates
from analog_evidence import measure_window, consolidate as consolidate_analog
from forensics import (stereo_phase, pitch_tuning, track_reference_tone,
                       reference_candidates, speed_assessment, track_musical_wow, power_assessment)

ANALYZER_VERSION = "3.8.4 BETA"
NOTCH_DETECTOR_VERSION = "2.9-whole-file-persistent-dip"
LOGGER = logging.getLogger("audiocheq.analyzer")

MAX_SECONDS = 300.0
MIN_SECONDS = 4.0
MAX_BYTES = 100 * 1024 * 1024
SAMPLE_RATE = 44100
EXTENSIONS = {".mp3", ".wav", ".flac", ".ogg", ".m4a", ".webm", ".opus", ".mpeg", ".mpga"}


def verdict(result="Unclear", certainty="Unclear", detail="Insufficient distinctive evidence."):
    return {"result": result, "certainty": certainty, "detail": detail}


def _command(args, timeout=40):
    try:
        return subprocess.run(args, capture_output=True, check=True, timeout=timeout)
    except FileNotFoundError as exc:
        raise ValueError("FFmpeg is unavailable on the server. Check packages.txt on Streamlit Cloud.") from exc
    except subprocess.TimeoutExpired as exc:
        raise ValueError("The file took too long to decode; please try another file.") from exc
    except subprocess.CalledProcessError as exc:
        raise ValueError("FFmpeg could not read the uploaded recording.") from exc


def _probe(path):
    p = _command([
        "ffprobe", "-v", "error", "-select_streams", "a:0",
        "-show_entries", "stream=codec_name,sample_rate,channels,duration,bit_rate,sample_fmt,bits_per_sample,bits_per_raw_sample:format=duration,format_name,bit_rate:stream_tags:format_tags",
        "-of", "json", str(path)
    ])
    try:
        data = json.loads(p.stdout)
        stream = data["streams"][0]
        duration = float(stream.get("duration") or data["format"]["duration"])
        fs = int(stream["sample_rate"])
        channels = int(stream["channels"])
    except (KeyError, IndexError, ValueError, TypeError) as exc:
        raise ValueError("Unable to determine audio duration and format.") from exc
    if not math.isfinite(duration) or duration < MIN_SECONDS:
        raise ValueError("Please upload at least four seconds of audio.")
    if duration > MAX_SECONDS + 0.25:
        raise ValueError("Maximum recording length is 5 minutes (300 seconds).")
    if fs < 4000 or channels not in (1, 2):
        raise ValueError("Please upload mono or stereo audio with a standard sample rate.")
    return {"duration": duration, "input_rate": fs, "channels": channels,
            "codec": stream.get("codec_name", "unknown"),
            "bit_rate": stream.get("bit_rate") or data.get("format", {}).get("bit_rate"),
            "container": data.get("format", {}).get("format_name", "unknown"),
            "sample_fmt": stream.get("sample_fmt"),
            "bits_per_sample": stream.get("bits_per_raw_sample") or stream.get("bits_per_sample"),
            "stream_tags": stream.get("tags") or {},
            "format_tags": data.get("format", {}).get("tags") or {}}


def _windows(duration):
    """Examine up to four distinct 25-second spans spread through the song.

    Do not concatenate windows before periodicity detection. A rotation signal
    must recur within one continuous physical segment, not across jump cuts.
    """
    n = 1 if duration <= 38 else 2 if duration <= 95 else 3 if duration <= 190 else 4
    width = min(25.0, duration / n)
    if n == 1:
        return [(0.0, float(width))]
    starts = np.linspace(0.0, max(0.0, duration - width), n)
    return [(float(start), float(width)) for start in starts]

def _standard_windows(path, duration):
    """Cheap whole-file loudness screen; select disjoint continuous excerpts.

    Digital silence is excluded from quiet targets. Each zone contributes at
    most one excerpt, so a repeated noise measurement is not counted twice.
    """
    if duration <= 38:
        count, width = 1, min(25., duration)
    elif duration <= 95:
        count, width = 2, 15.
    else:
        count, width = 3, 14.
    rate=2000
    raw=_command(['ffmpeg','-nostdin','-v','error','-i',str(path),'-map','0:a:0','-vn','-ac','2','-ar',str(rate),'-f','f32le','pipe:1'],timeout=30)
    x=np.frombuffer(raw.stdout,dtype='<f4'); hop=rate
    if len(x)<hop:return [(float(a),width) for a in np.linspace(0,duration-width,count)]
    power=np.mean(x[:len(x)//hop*hop].reshape(-1,hop)**2,axis=1)
    active=power[power>1e-10]
    if not len(active):return [(float(a),width) for a in np.linspace(0,duration-width,count)]
    med=float(np.median(active)); quiet=(power>max(1e-10,med*1e-5))&(power<med*.18)
    music=power>=med*.5
    out=[]
    for i in range(count):
        lo=i*duration/count; hi=(i+1)*duration/count-width
        starts=np.unique(np.r_[lo, np.arange(np.ceil(lo*2)/2,hi,.5), max(lo,hi)])
        def merit(start):
            a=int(start*2); b=min(len(power),int((start+width)*2))
            q=float(np.mean(quiet[a:b])) if b>a else 0.
            m=float(np.mean(music[a:b])) if b>a else 0.
            live=float(np.mean(power[a:b]>1e-10)) if b>a else 0.
            # Prefer genuine intro/outro audio when quietness and usable music are comparable.
            endpoint = (.20 if (i==0 and start<=1.0) or (i==count-1 and start+width>=duration-1.0) else 0.) if live>=.7 else 0.
            return (q+min(m,.45)*.65 if i%2==0 else m+.25*q)-.8*(1-live)+endpoint
        out.append((float(max(starts,key=merit)),float(width)))
    return out

def _deep_windows(standard, duration):
    """Keep standard excerpts exactly, then sample disjoint uncovered spans.

    Never count overlapping intervals as independent evidence. The first
    entries preserve the baseline, with at most 100 seconds of detailed audio.
    """
    out=list(standard)
    gaps=[]; cursor=0.
    for start,length in sorted(standard):
        if start-cursor>=6: gaps.append((cursor,start-cursor))
        cursor=max(cursor,start+length)
    if duration-cursor>=6:gaps.append((cursor,duration-cursor))
    budget=max(0.,100.-sum(b for _,b in out))
    while gaps and budget>=6 and len(out)<7:
        a,b=max(gaps,key=lambda x:x[1]);gaps.remove((a,b))
        width=min(25.,b,budget); start=a+(b-width)/2
        out.append((start,width));budget-=width
        if start-a>=6:gaps.append((a,start-a))
        if a+b-start-width>=6:gaps.append((start+width,a+b-start-width))
    return out


def _decode_window(path, start, seconds):
    p = _command([
        "ffmpeg", "-nostdin", "-v", "error", "-ss", f"{start:.3f}",
        "-i", str(path), "-t", f"{seconds:.3f}", "-map", "0:a:0",
        "-vn", "-f", "f32le", "-acodec", "pcm_f32le", "-ac", "2",
        "-ar", str(SAMPLE_RATE), "pipe:1"
    ], timeout=60)
    raw = np.frombuffer(p.stdout, dtype="<f4")
    if raw.size < SAMPLE_RATE * 2 * 4:
        raise ValueError("Insufficient decoded audio for analysis.")
    return raw[:(raw.size // 2) * 2].reshape(-1, 2).copy()


def _psd(x, fs, seconds=6.0):
    nper = min(len(x), max(4096, int(fs * seconds)))
    return signal.welch(x, fs=fs, nperseg=nper, noverlap=nper // 2,
                        scaling="spectrum", average="median")


def _tone(f, power, rms_sq, target, tolerance, snr_gate=12, relative_gate=-76):
    if f[-1] < target + 14:
        return None
    near = np.abs(f - target) <= tolerance
    local = (np.abs(f - target) >= max(2.5, tolerance + 1.5)) & (np.abs(f - target) <= 14)
    if near.sum() < 1 or local.sum() < 12:
        return None
    idx = np.where(near)[0][int(np.argmax(power[near]))]
    peak = float(power[idx])
    floor = float(np.median(power[local]))
    if not np.isfinite(peak) or peak <= 0:
        return None
    snr = 10 * np.log10((peak + 1e-20) / (floor + 1e-20))
    relative = 10 * np.log10((peak + 1e-20) / (rms_sq + 1e-20))
    return {"freq": float(f[idx]), "snr": float(snr), "relative": float(relative),
            "pass": bool(snr >= snr_gate and relative >= relative_gate)}


def _mains_channel(x):
    """Independent blocks; coherent harmonics for confirmation, weak leads retained."""
    rate=2000
    low=signal.resample_poly(np.asarray(x,dtype=np.float64),20,441)
    n=len(low)
    blocks=max(1,n//(6*rate))
    size=min(8*rate,n//blocks)
    eps=1e-24
    full_power=max(float(np.mean(low**2)),eps)
    reports={base:{'count':0,'weak':0,'snr':0.,'freqs':[], 'frames':0,
                   'coherent_frames':0,'coherent_base':None,'method':'independent-v353',
                   'observed_peaks':[]} for base in (50,60)}
    if size<4*rate:return reports
    tracks={base:[] for base in reports}
    for i in range(blocks):
        part=low[i*size:(i+1)*size]
        if np.mean(part**2)<1e-14:continue
        f,p=signal.periodogram(part,fs=rate,window='hann',scaling='spectrum')
        for base,r in reports.items():
            r['frames']+=1; peaks=[]
            for h in range(1,6):
                target=base*h
                if target==300:continue # shared harmonic
                tol=max(.45,h*.4)
                idx=np.flatnonzero(abs(f-target)<=tol)
                if not len(idx):continue
                j=int(idx[np.argmax(p[idx])]); peak=p[j]
                floor=np.median(p[(abs(f-target)>=max(2.1,tol+1.25))&(abs(f-target)<=11)])
                shoulders=np.median(p[(abs(f-f[j])>=.65)&(abs(f-f[j])<=1.5)])
                snr=10*np.log10((peak+eps)/(floor+eps))
                isolation=10*np.log10((peak+eps)/(shoulders+eps))
                if snr<7 or isolation<7 or 10*np.log10((peak+eps)/full_power)<-103:continue
                # Refine the measured line rather than quantizing each harmonic independently.
                q=np.log(np.maximum(p[j-1:j+2],eps));den=q[0]-2*q[1]+q[2]
                hz=float(f[j]+np.clip(.5*(q[0]-q[2])/den if abs(den)>1e-9 else 0,-1,1)*(f[1]-f[0]))
                peaks.append((h,hz,float(snr),float(isolation)))
            tracks[base].append(peaks)
    for base,r in reports.items():
        frames=tracks[base]; need=max(2,math.ceil(.60*len(frames)))
        stable=[]
        for h in range(1,6):
            found=[v for frame in frames for v in frame if v[0]==h]
            if not found:continue
            center=float(np.median([v[1] for v in found]))
            good=[v for v in found if abs(v[1]-center)<=.25]
            if not good:continue
            # Single blocks may contribute a weak lead, never confirmed hum.
            if len(good)<min(len(frames),max(2,math.ceil(.6*len(frames)))):continue
            hz=float(np.median([v[1] for v in good])); snr=float(np.median([v[2] for v in good]))
            stable.append((h,hz,snr,len(good)))
        # Find a common base shared by at least two harmonics IN each block.
        coherent=[]
        for frame in frames:
            strong=[v for v in frame if v[2]>=12 and v[3]>=10]
            groups=[]
            for v in strong:
                g=[w for w in strong if abs(w[1]/w[0]-v[1]/v[0])<=.10]
                if len(g)>=2:groups.append(g)
            if groups:
                group=max(groups,key=lambda g:(len(g),sum(v[2] for v in g)))
                coherent.append((float(np.median([v[1]/v[0] for v in group])),group))
        center=float(np.median([v[0] for v in coherent])) if coherent else None
        good=[v for v in coherent if abs(v[0]-center)<=.10] if center is not None else []
        verified=[]
        if len(good)>=need:
            for h,hz,snr,nmatch in stable:
                if sum(any(v[0]==h for v in group) for _,group in good)>=need:
                    verified.append((h,hz))
        if len(verified)<2:verified=[]
        r.update(count=len(verified),weak=len(stable)-len(verified),
                 snr=round(sum(v[2] for v in stable),1),
                 freqs=[(h,hz) for h,hz,_,_ in stable],
                 observed_peaks=[{'harmonic':h,'frequency_hz':hz,'prominence_db':snr,'matching_blocks':k} for h,hz,snr,k in stable],
                 coherent_frames=len(good),coherent_base=center if verified else None,
                 verified_freqs=verified)
    return reports


def _scan_broadcast_tone(ch, target, margin, original_rate, cache=None):
    """Find a persistent *narrow* line near a broadcast standard.

    Offset permits moderately mis-speeded analog copies; persistence and
    spectral prominence reduce matches to ordinary music.
    """
    if original_rate / 2 < target + margin + 55:
        return None
    cache={} if cache is None else cache
    if "whole" not in cache:
        x=ch.astype(float)
        cache["whole"]=(_psd(x,SAMPLE_RATE,7),max(float(np.mean(x*x)),1e-20))
    (f,p),rms=cache["whole"]
    candidates=np.where(np.abs(f-target)<=margin)[0]
    if not len(candidates): return None
    # Several adjacent FFT bins may contain the same physical line.
    selected=candidates[np.argsort(p[candidates])[-10:]]
    options=[]
    for idx in selected:
        hz=float(f[idx]); peak=float(p[idx]);
        floorband=(np.abs(f-hz)>=7)&(np.abs(f-hz)<=55)
        if np.count_nonzero(floorband)<20: continue
        floor=float(np.median(p[floorband]))
        snr=10*np.log10((peak+1e-22)/(floor+1e-22))
        relative=10*np.log10((peak+1e-22)/(rms+1e-22))
        if snr<8 or relative < -106:
            continue
        half_results=[]
        if "halves" not in cache:
            cache["halves"]=[(*_psd(h,SAMPLE_RATE,5),max(float(np.mean(h*h)),1e-20)) for h in np.array_split(ch.astype(float),2)]
        for fh,ph,half_rms in cache["halves"]:
            near=np.where(np.abs(fh-hz)<2.7)[0]
            if not len(near): half_results.append(False);continue
            j=near[np.argmax(ph[near])]
            away=(np.abs(fh-fh[j])>=7)&(np.abs(fh-fh[j])<=55)
            if np.count_nonzero(away)<20: half_results.append(False);continue
            hsnr=10*np.log10((float(ph[j])+1e-22)/(float(np.median(ph[away]))+1e-22))
            hrelative=10*np.log10((float(ph[j])+1e-22)/(half_rms+1e-22))
            half_results.append(bool(hsnr>=7.5 and hrelative>=-111))
        persistent=all(half_results)
        passed=bool(snr>=12 and relative>=-102 and persistent)
        tentative=bool(snr>=9 and relative>=-106 and sum(half_results)>=1)
        options.append({'freq':hz,'snr':float(snr),'relative':float(relative),
                        'persistent':persistent,'pass':passed,'tentative':tentative,
                        'offset':float(hz-target)})
    return max(options,key=lambda v:(v['pass'],v['tentative'],v['snr']),default=None)


def _residual_pilot_channel(ch, original_rate):
    """Independent low-level screen; do not promote numerical-floor traces.

    Hann-windowed two-second spectra in nonoverlapping frames. Require a
    persistent isolated line at one frequency, rather than a sequence of
    unrelated maxima in the broad speed-offset search band.
    """
    if original_rate < 38470:
        return None
    n=2*SAMPLE_RATE
    frames=min(len(ch)//n,12)
    if frames<2:
        return None
    taper=np.hanning(n)
    scale=2.0/taper.sum()**2  # sinusoidal RMS power, not peak amplitude
    f=np.fft.rfftfreq(n,1/SAMPLE_RATE)
    keep=(f>=18760)&(f<=19240)
    f=f[keep]
    powers=np.asarray([abs(np.fft.rfft(np.asarray(ch[i*n:(i+1)*n],dtype=float)*taper)[keep])**2*scale for i in range(frames)])
    median=np.median(powers,axis=0)
    peaks=signal.find_peaks(median)[0]
    peaks=peaks[(f[peaks]>=18820)&(f[peaks]<=19180)]
    rms=max(float(np.mean(np.asarray(ch,dtype=float)**2)),1e-30)
    options=[]
    for j in sorted(peaks,key=lambda k:median[k],reverse=True)[:24]:
        floorband=(abs(f-f[j])>=7)&(abs(f-f[j])<=55)
        near=np.flatnonzero(abs(f-f[j])<=1.0)
        k=near[np.argmax(powers[:,near],axis=1)]
        peak=powers[np.arange(frames),k]
        floor=np.median(powers[:,floorband],axis=1)
        snr=10*np.log10(np.maximum(peak,1e-30)/np.maximum(floor,1e-30))
        level=10*np.log10(np.maximum(peak,1e-30))
        good=(snr>=(14 if abs(f[j]-19000)<=4 else 18))&(level>=-155)
        if int(good.sum())<max(2,math.ceil(.75*frames)):
            continue
        freq=float(np.median(f[k[good]]))
        spread=float(np.ptp(f[k[good]]))
        if spread>1.5:
            continue
        dbfs=float(np.median(level[good])); prominence=float(np.median(snr[good]))
        # Reject dense clusters of similar narrow peaks (common numerical/codec residue).
        rivals=peaks[(abs(f[peaks]-freq)>3)&(abs(f[peaks]-freq)<=55)]
        isolation=10*np.log10(max(float(median[j]),1e-30)/max(float(np.max(median[rivals])) if len(rivals) else 0,1e-30))
        relative=dbfs-10*np.log10(rms)
        qualified=bool(dbfs>=(-128 if abs(freq-19000)<=4 else -120) and relative>=-126 and isolation>=6 and prominence>=(16 if abs(freq-19000)<=4 else 20))
        options.append({'freq':freq,'snr':prominence,'relative':relative,'level_dbfs':dbfs,
                        'isolation_db':float(isolation),'frames':frames,'matching_frames':int(good.sum()),
                        'spread_hz':spread,'persistent':True,'pass':False,'tentative':False,
                        'residual_qualified':qualified})
    return max(options,key=lambda r:(r['residual_qualified'],r['level_dbfs'],r['snr']),default=None)


def _spectrum_window(x, original_rate):
    channels=(x[:,0],) if np.array_equal(x[:,0],x[:,1]) else (x[:,0],x[:,1])
    caches=[{} for ch in channels]; reports=[_mains_channel(ch) for ch in channels]
    electrical={}
    for base in (50,60):
        electrical[base]=max((dict(r[base],channel=i+1) for i,r in enumerate(reports)),
            key=lambda r:(r['count'],r['weak'],r['snr']))
    broadcast={}
    specs=(('FM stereo pilot',19000.0,180.0),
           ('625-line TV',15625.0,30.0),
           ('525-line TV',15734.26,30.0))
    for name,target,tol in specs:
        attempts=[_scan_broadcast_tone(ch,target,tol,original_rate,cache) for ch,cache in zip(channels,caches)]
        if name == 'FM stereo pilot':
            # A wider ±180-Hz speed-offset search examines many FFT bins:
            # stronger prominence is required to avoid random-noise maxima.
            for candidate in attempts:
                if candidate:
                    candidate['pass'] = bool(candidate['pass'] and candidate['snr'] >= 18)
                    candidate['tentative'] = bool(candidate['persistent'] and
                                                  candidate['snr'] >= (12 if abs(candidate['freq']-19000)<=4 else 15) and
                                                  candidate['relative'] >= -106)
            attempts=[a for a in attempts if a and a['tentative']]
        broadcast[name]=max((m for m in attempts if m),
            key=lambda m:(m['pass'],m['tentative'],m['snr']),default=None)
    if not (broadcast.get('FM stereo pilot') or {}).get('pass'):
        residuals=[]
        for channel,ch in enumerate(channels,1):
            r=_residual_pilot_channel(ch,original_rate)
            if r:
                r['channel']=channel
                residuals.append(r)
        broadcast['FM residual screen']=max(residuals,key=lambda r:(r['residual_qualified'],r['level_dbfs'],r['snr']),default=None)
    mono=np.mean(x,axis=1,dtype=np.float64)
    f,p=_psd(mono,SAMPLE_RATE,5)
    cutoff=None
    limit=min(20000, original_rate//2)
    if len(p) and float(np.max(p))>1e-19:
        reference=float(np.max(p))
        for hz in range(1000,int(limit),500):
            sel=(f>=hz)&(f<hz+500)
            if np.any(sel) and float(np.max(p[sel]))>reference*10**(-65/10):
                cutoff=hz+500
    return electrical,broadcast,cutoff


def _ndr_profile(audio, fs=SAMPLE_RATE):
    """Spectrum suitable for measuring a broad, stable *loss* near 10 kHz.

    Median Welch averages musical peaks over time. The very short (6 Hz)
    smoothing prevents isolated FFT-bin minima from masquerading as notches.
    """
    y = np.asarray(audio, dtype=np.float64)
    if y.ndim == 2:
        y = y.mean(axis=1)
    if len(y) < int(fs * 3):
        return None
    f, power = signal.welch(y, fs=fs, nperseg=min(16384, len(y)),
                            noverlap=min(8192, len(y)//2),
                            window='hann', average='median', scaling='density')
    band = (f >= 8750) & (f <= 11450)
    f, power = f[band], power[band]
    if len(f) < 100:
        return None
    # A codec low-pass can leave a numerical noise floor above the cutoff.
    # Do not interpret gaps in virtually absent high-frequency material.
    overall = max(float(np.mean(y*y)), 1e-24)
    activity = float(np.mean(power[(f >= 9500)&(f <= 10500)]))
    if 10*np.log10(max(activity*1000, 1e-30)/overall) < -75:
        return None
    df = float(f[1]-f[0])
    db = 10*np.log10(np.maximum(power, 1e-28))
    smooth = ndimage.gaussian_filter1d(db, 6/df)
    return f, smooth, df


def _ndr_depth_curve(f, spectrum, df, width):
    """Compare a candidate trough with BOTH shoulders beyond its edges.

    22–140 Hz analysis scales allow a sharp electronic notch or the much
    broader 80–200 Hz depression surviving MP3/cassette transfers. A smooth
    high-frequency roll-off alone fails the two-sided shoulder requirement.
    """
    center = ndimage.uniform_filter1d(
        spectrum, size=max(3, int(round(.5*width/df)) | 1))
    wings = ndimage.uniform_filter1d(
        spectrum, size=max(3, int(round(.65*width/df)) | 1))
    left = np.interp(f - 1.5*width, f, wings)
    right = np.interp(f + 1.5*width, f, wings)
    depth = .5*(left+right) - center
    bilateral = np.minimum(left-center, right-center)
    return depth, bilateral, center, left, right


def _ndr_notch_window(audio, input_rate):
    """Find a persistent, two-sided 10 kHz dip despite transferred tape speed.

    The NDR/ARD-era broadcast-filter clue can drift by a few hundred Hz and
    be wider than one FFT neighbourhood. Check broad shoulders, independent
    time blocks and non-notch comparison bands, not one lowest frequency bin.
    This is evidence of a filtered broadcast path, never proof of NDR.
    """
    if input_rate < 22500:
        return None
    profile = _ndr_profile(audio)
    if profile is None:
        return None
    f, smooth, df = profile
    search = (f >= 9550)&(f <= 10475)
    control = ((f >= 8920)&(f <= 9420)) | ((f >= 10650)&(f <= 11060))
    candidates = []
    for width in (22., 45., 85., 140.):
        depth, bilateral, center, left, right = _ndr_depth_curve(f,smooth,df,width)
        acceptable = search & (bilateral >= .95)
        if not np.any(acceptable):
            continue
        eligible = np.flatnonzero(acceptable)
        idx = int(eligible[np.argmax(depth[acceptable])])
        # Comparison dips must also be two-sided, not just falling treble.
        control_depth = np.maximum(depth[control], 0)
        control_depth = np.where(bilateral[control] >= .95, control_depth, 0)
        control95 = float(np.percentile(control_depth,95))
        candidates.append((float(depth[idx]),int(idx),float(width),
                           float(bilateral[idx]),control95,
                           float(center[idx]),float(left[idx]),float(right[idx])))
    if not candidates:
        return {'freq':None,'depth_db':0.,'occurrence':0.,
                'control95':0.,'frames':int(len(audio)//(SAMPLE_RATE*5)),
                'supported':False,'possible':False,
                'width_hz':0.,'bilateral_db':0.}
    depth,idx,width,bilateral,control95,center_db,left_db,right_db = max(candidates,key=lambda x:x[0])
    center_hz=float(f[idx])
    # Independently test repeatability in five-second excerpts. Small changes
    # in cassette speed can move the dip by about +/-60 Hz during a section.
    y=np.asarray(audio,dtype=np.float64)
    if y.ndim==2:y=y.mean(axis=1)
    step=SAMPLE_RATE*5
    successes=0; frames=0
    for begin in range(0,len(y)-step+1,step):
        small=_ndr_profile(y[begin:begin+step])
        if small is None:continue
        ff, ss,dd=small
        local_depth,local_bilateral,_,_,_=_ndr_depth_curve(ff,ss,dd,width)
        near=(ff >= center_hz-65)&(ff <= center_hz+65)
        if not np.any(near):continue
        passes = (local_depth[near]>=1.85)&(local_bilateral[near]>=1.10)
        successes+=int(bool(np.any(passes)))
        frames+=1
    occurrence=successes/max(frames,1)
    advantage=depth-control95
    supported = bool(depth>=4.50 and bilateral>=2.50 and
                     advantage>=2.0 and occurrence>=.75 and frames>=2)
    possible = bool(depth>=3.25 and bilateral>=1.85 and
                    advantage>=1.4 and occurrence>=.75 and frames>=2)
    return {'freq':round(center_hz,2),'depth_db':round(depth,2),
            'occurrence':round(occurrence,3),'control95':round(control95,2),
            'frames':frames,'supported':supported,'possible':possible,
            'width_hz':width,'bilateral_db':round(bilateral,2),
            'center_db':round(center_db,2),
            'left_shoulder_db':round(left_db,2),
            'right_shoulder_db':round(right_db,2)}

# Kept as a compatibility name for historical tests and callers.
from signal_primitives import rolling_median_1d as _rolling_median_1d

def _click_candidates(x, fs, min_seconds=10):
    """Impulsive outliers from a short linear-prediction residual.

    Restrict duration of the impulse. Percussion remains an important ambiguity.
    """
    if len(x) < fs * min_seconds:
        return np.empty(0, dtype=float)
    work = signal.resample_poly(x, 160, 441) if fs == SAMPLE_RATE else x
    rate = 16000 if fs == SAMPLE_RATE else fs
    hp = signal.sosfilt(signal.butter(3, 2400, "highpass", fs=rate, output="sos"), work)
    residual = hp[1:-1] - 0.5 * (hp[:-2] + hp[2:])
    hop = max(1, int(rate * .0025))
    n = len(residual) // hop
    if n < 100:
        return np.empty(0, dtype=float)
    env = np.max(np.abs(residual[:n * hop].reshape(n, hop)), axis=1)
    med = float(np.median(env)) + 1e-12
    local = _rolling_median_1d(env,401) + med * .1
    excess = np.maximum(env - local, 0)
    global_gate = max(med * 7.0, float(np.percentile(env, 99.3)) * 1.1)
    peaks, _ = signal.find_peaks(env, height=global_gate,
                                 prominence=global_gate * .6,
                                 distance=max(1, int(.035 * rate / hop)))
    widths = signal.peak_widths(env, peaks, rel_height=.5)[0] * hop / rate
    contrast = env[peaks] / local[peaks]
    good = (widths <= .014) & (contrast >= 6.0) & (excess[peaks] >= med * 6)
    strong=peaks[good]
    if len(strong)>=5:return (strong * hop / rate).astype(float)
    # Quiet impulses need local rather than whole-excerpt contrast.
    gate=np.maximum(local*4.5,med*3.0)
    weak,_=signal.find_peaks(env,height=gate,prominence=med*2.5,distance=max(1,int(.035*rate/hop)))
    ww=signal.peak_widths(env,weak,rel_height=.5)[0]*hop/rate
    weak=weak[(ww<=.010)&(env[weak]/local[weak]>=5.0)&(excess[weak]>=med*3)]
    if len(weak)>80:weak=weak[np.argsort(env[weak]/local[weak])[-80:]]
    return np.unique(np.r_[strong,weak])*hop/rate


def _rotation_matches(times, target_period, relaxed=False, *, speed_range=None, tentative=False):
    """Fit several recurring angular positions to a common revolution period.

    Every eligible impulse is compared with every other one. Integer-turn
    separations propose periods; separate phase tracks may start/stop at any
    turn, miss turns, and have more than one defect per revolution. An impulse
    can support only one track. Timing alone cannot authenticate vinyl.
    """
    from scipy.special import betainc
    times=np.unique(np.asarray(times,dtype=float))
    times=times[np.isfinite(times)]
    if len(times)<(4 if tentative else 5) or len(times)>600: return None
    dev=.045 if relaxed else .025
    lo,hi=target_period*(1-dev),target_period*(1+dev)
    if speed_range is not None:
        # Speed scales the measured RPM and inversely scales the interval.
        lo,hi=target_period/speed_range[1],target_period/speed_range[0]
    delta=times[None,:]-times[:,None]
    dt=delta[np.triu_indices(len(times),1)]
    turns=np.maximum(1,np.rint(dt/target_period).astype(int))
    # Evaluate all plausible integer separations, including long skips.
    # At large separations speed drift can shift the nearest nominal integer.
    proposed=[]
    max_shift=max(2,int(math.ceil(float(np.max(dt))*max(abs(1/lo-1/target_period),abs(1/hi-1/target_period)))))
    for shift in range(-max_shift,max_shift+1):
        n=turns+shift; valid=n>0
        p=dt[valid]/n[valid]; p=p[(p>=lo)&(p<=hi)]
        if len(p): proposed.append(p)
    if not proposed:return None
    proposed=np.concatenate(proposed)
    hist,edges=np.histogram(proposed,bins=max(24,int((hi-lo)/.0008)),range=(lo,hi))
    peaks=signal.find_peaks(np.r_[0,hist,0])[0]-1
    ranked=sorted(peaks,key=lambda i:hist[i],reverse=True)[:(16 if speed_range else 12)]
    periods=[target_period]
    for i in ranked:
        if hist[i]<2:continue
        subset=proposed[(proposed>=edges[i])&(proposed<=edges[i+1])]
        if len(subset):periods.append(float(np.median(subset)))
    rate=len(times)/max(times[-1]-times[0],1.)
    dense=len(times)>=100 or rate>=3.0
    def tracks_for(period):
        tol=min(.038 if relaxed else .022,period*(.030 if relaxed else .018))
        # Fold all impulses around each candidate phase, including wraparound.
        revolutions=np.rint(delta/period).astype(np.int32)
        errors=np.abs(delta-revolutions*period)
        mask=errors<=tol
        counts=mask.sum(axis=1)
        order=np.argsort(-counts,kind='stable')
        unused=np.ones(len(times),dtype=bool); tracks=[]
        # Before assigning a track, all impulses are still available. Reject
        # impossible anchors in one vectorized pass: duplicate turns can only
        # reduce the count and coverage, not improve these optimistic bounds.
        axis=np.arange(len(times)); first=mask.argmax(axis=1); last=len(times)-1-mask[:,::-1].argmax(axis=1)
        widths=revolutions[axis,last]-revolutions[axis,first]+1
        optimistic=np.minimum(counts,widths)
        p_chance=min(.85,2*tol*rate)
        eligible=((counts>=4)&((widths-1)*period>=max(3*period,4.))&
                  (optimistic/widths>=(.32 if relaxed else .44))&
                  (betainc(optimistic,widths-optimistic+1,p_chance)<=(.025 if relaxed else .008)))
        # Greedy disjoint phase groups, with one click at most per revolution
        # within each group. Closely spaced groups still remain separate.
        for anchor in order:
            if counts[anchor]<4:break
            # Once a track claims clicks, the remaining span can shrink, so
            # the optimistic pre-screen is no longer valid. Re-evaluate then.
            if not tracks and not eligible[anchor]:continue
            inds=np.flatnonzero(mask[anchor]&unused)
            if len(inds)<4:continue
            keep={}
            for idx in inds:
                turn=int(revolutions[anchor,idx]); err=errors[anchor,idx]
                if turn not in keep or err<errors[anchor,keep[turn]]:keep[turn]=idx
            key_list=list(keep)  # insertion order is chronological turn order
            count=len(key_list)
            if count<4:continue
            width=key_list[-1]-key_list[0]+1; coverage=count/width
            span=(width-1)*period
            if span<max(3*period,4.) or coverage<(.32 if relaxed else .44):continue
            gaps=[b-a for a,b in zip(key_list,key_list[1:])]
            short=sum(g<=2 for g in gaps)
            if short<2:continue
            chance=float(betainc(count,width-count+1,p_chance))
            if chance>(.025 if relaxed else .008):continue
            adjacent=sum(g==1 for g in gaps)
            keys=np.array(key_list); ix=np.array([keep[k] for k in key_list]); vals=times[ix]
            slope,offset=np.polyfit(keys.astype(float),vals,1)
            if not lo<=slope<=hi or abs(slope-period)>max(.0025,2*tol/max(width-1,1)):continue
            err=float(np.sqrt(np.mean((vals-(period*keys+np.mean(vals-period*keys)))**2)))
            if err>(.018 if relaxed else .010):continue
            # Account for fitting the anchor, period and inspecting many phases.
            # Use the measured residual to distinguish genuinely tight tracks
            # from chance near-misses among dense crackle. This is an internal
            # screening statistic, not a calibrated probability of vinyl.
            effective_tol=max(.005, min(tol,2.8*err))
            chance=min(1.,len(times)*float(betainc(count-1,width-count+1,min(.85,2*effective_tol*rate))))
            # A dense event list offers many chances to fit a short sequence.
            # Test each track on its own, allowing for two fitted parameters
            # and a conservative search multiplier (periods/channels/excerpts).
            if dense:
                local_rate=max(rate, np.count_nonzero((times>=vals[0]) & (times<=vals[-1]))/max(span,period))
                occupancy=min(.95,2*effective_tol*local_rate)
                adjusted=min(1.,len(times)*100*float(betainc(count-2,width-count+1,occupancy)))
                if count<8 or coverage<.65 or adjacent<5 or adjusted>.01:continue
            else:adjusted=None
            tracks.append({'ix':ix,'turns':keys,'vals':vals,'coverage':coverage,'span':span,
                           'adjacent':adjacent,'short':short,'error':err,'chance':chance,'dense_adjusted_chance':adjusted})
            unused[ix]=False
            if len(tracks)>=12:break
        return tracks
    best=None
    for period in sorted(set(round(p,6) for p in periods)):
        tracks=tracks_for(period)
        if not tracks:continue
        # Refine the shared period using within-track centered regression,
        # rather than fitting an artificial gap between separate defects.
        num=den=0.
        for t in tracks:
            k=t['turns']-np.mean(t['turns']); v=t['vals']-np.mean(t['vals'])
            num+=float(k@v); den+=float(k@k)
        refined=num/den if den else period
        if not lo<=refined<=hi:continue
        tracks=tracks_for(refined)
        if not tracks:continue
        events=sum(len(t['ix']) for t in tracks)
        max_events=max(len(t['ix']) for t in tracks)
        all_ix=np.sort(np.concatenate([t['ix'] for t in tracks])); vals=times[all_ix]
        span=float(vals[-1]-vals[0]); adjacent=sum(t['adjacent'] for t in tracks)
        short=sum(t['short'] for t in tracks)
        coverage=float(np.average([t['coverage'] for t in tracks],weights=[len(t['ix']) for t in tracks]))
        err=float(np.sqrt(np.average([t['error']**2 for t in tracks],weights=[len(t['ix']) for t in tracks])))
        if (events<(4 if tentative else 5 if relaxed else 9)
                or max_events<(4 if tentative else 5 if len(tracks)==1 else 4)
                or span<(4 if tentative else 6 if relaxed else 10)
                or short<(2 if tentative else 3 if relaxed else 6)
                or events/len(times)<(.06 if tentative else .075 if relaxed else .12)):
            continue
        # Four isolated coincidences cannot alone establish a speed. Multiple
        # recurring phases count, but dense repeating musical grids are weak.
        if len(tracks)>1 and max_events<5 and events<8:continue
        if not relaxed and coverage<.53:continue
        # Searching many possible periods and phase offsets creates accidental
        # matches. Combine evidence only for disjoint tracks sharing one fitted
        # period, and require evidence beyond the search multiplicity.
        evidence_log=sum(-math.log10(max(t['chance'],1e-100)) for t in tracks)
        if evidence_log < ((2.3 if tentative else 3.5 if relaxed else 4.0) + (1.15 if speed_range else 0)):continue
        phase_groups=[]
        for t in tracks:
            k=t['turns']; v=t['vals']; phase=float(np.mean(v-refined*k)%refined)
            phase_groups.append({'phase_s':round(phase,5),'click_times_s':[round(float(x),4) for x in v],
                                 'revolutions':[int(x-k[0]) for x in k], 'events':len(k),
                                 'missing_turns':int(k[-1]-k[0]+1-len(k)),
                                 'coverage':round(t['coverage'],3),'fit_ms':round(t['error']*1000,2),
                                 'consecutive_pairs':t['adjacent'],'linked_pairs':int(len(k)*(len(k)-1)//2)})
        phase_groups.sort(key=lambda t:t['phase_s'])
        connections=sum(t['linked_pairs'] for t in phase_groups)
        score=events*coverage/(1+err*80)*(1+.12*min(len(tracks)-1,3))
        if best is None or score>best['score']:
            best={'score':score,'events':events,'pairs':adjacent,'linked_pairs':connections,
                  'short_links':short,'span':span,'period':float(refined),'fit_ms':err*1000,
                  'relaxed':relaxed,'tentative_fit':tentative,'wide_search':speed_range is not None,'click_times_s':[round(float(v),4) for v in vals],
                  'phase_groups':phase_groups,'candidate_count':len(times),'coverage':coverage,
                  'missing_turns':sum(t['missing_turns'] for t in phase_groups),'dense_screen':dense}
    return best


RPM_PERIODS=((33.333,1.8),(45.0,4/3),(78.0,60/78))
RPM_SPEED_RANGE=(.97,1.03)


def _rotation_rank(fit):
    """Rank click timing alone, with a small preference for nominal speeds."""
    ratio=(60/fit['period'])/fit['rpm']
    prior=.82+.18*math.exp(-.5*((ratio-1)/.045)**2)
    return fit['score']*(1.15 if not fit['relaxed'] else 1)*prior


def _rotation_channel(times):
    """Compare all eligible click pairs over nominal and shifted periods.

    No musical pitch or reference-tone estimate is used. Compare strict fits
    and relaxed fits within the three-percent standard-record window.
    """
    records=[]; weak=[]
    for rpm,period in RPM_PERIODS:
        trials=[]
        base=_rotation_matches(times,period)
        if base:trials.append(base)
        broad=_rotation_matches(times,period,True,speed_range=RPM_SPEED_RANGE)
        if broad:trials.append(broad)
        trials=[{**v,'rpm':rpm} for v in trials if .97<=period/v['period']<=1.03]
        if trials:
            records.append(max(trials,key=_rotation_rank))
        elif len(times)<100 and len(times)/max(float(np.ptp(times)) if len(times) else 0.,1.)<3.:
            # These fits are display-only unless independently supported vinyl
            # evidence exists. They must never create vinyl-origin points.
            sparse=[v for v in (_rotation_matches(times,period,True,tentative=True),
                                _rotation_matches(times,period,True,speed_range=RPM_SPEED_RANGE,tentative=True))
                    if v and .97<=period/v['period']<=1.03]
            if sparse:
                weak.append({**max(sparse,key=lambda v:v['score']),'rpm':rpm})
    return records,weak


def _adjust_rotation_aliases(records):
    """Downrank redundant phase splitting and alternate-turn aliases.

    This is a soft preference for a simpler account of the same actual clicks,
    not proof of the disc's physical speed (equally spaced defects are possible).
    """
    out=[]
    for fit in records:
        score=fit['rank_score']; alias=None
        a=np.asarray(fit['click_times_s'])
        for other in records:
            if other is fit:continue
            ratio=fit['period']/other['period']
            if not any(abs(ratio-v)<.012 for v in (1.5,2,2.5,3,1/1.5,.5,.4,1/3)):continue
            b=np.asarray(other['click_times_s'])
            if len(b)<.85*len(a) or len(a)<.80*len(b):continue
            overlap=float(np.mean(np.min(abs(a[:,None]-b[None,:]),axis=1)<=.012))
            if overlap<.85 or other['fit_ms']>max(3,fit['fit_ms']*1.5):continue
            more_groups=len(fit['phase_groups'])>len(other['phase_groups'])
            coverage=fit['coverage'];other_cov=other['coverage']
            adjacency=fit['pairs']/max(fit['events']-len(fit['phase_groups']),1)
            other_adj=other['pairs']/max(other['events']-len(other['phase_groups']),1)
            if (more_groups and other_cov>=coverage-.06 and other_adj>=adjacency-.08) or (other_cov>coverage+.20 and other_adj>adjacency+.25):
                score=min(score,fit['rank_score']*.58)
                alias=other['rpm']
        out.append({**fit,'rank_score':score,'alias_of_nominal_rpm':alias})
    return sorted(out,key=lambda v:v['rank_score'],reverse=True)

def _vinyl_window(audio, diagnostics=None, click_cache=None, music_profile=None):
    # Detect every channel independently, then also search the union so defects
    # that are clearer in different channels can still share a rotation fit.
    channels=[]
    for ch in range(min(2,audio.shape[1])):
        if ch==1 and np.array_equal(audio[:,0],audio[:,1]): events=channels[0]
        else: events=_click_candidates(audio[:,ch].astype(float),SAMPLE_RATE)
        channels.append(events)
    if click_cache is not None: click_cache.extend(channels)
    names=['L','R'][:len(channels)]
    if len(channels)==2:
        joined=np.sort(np.concatenate(channels))
        merged=[]
        for t in joined:
            if not merged or t-merged[-1]>.008: merged.append(float(t))
        channels.append(np.array(merged)); names.append('L/R combined')
    if diagnostics is not None:
        diagnostics['channels']=[{'channel':name,'click_times_s':[round(float(t),4) for t in times]} for name,times in zip(names,channels)]
        diagnostics['speed_trials']=[]
    records={}; weak={}
    for name,times in zip(names,channels):
        if len(times)<4 or len(times)>600: continue
        prior=names.index(name)
        if any(np.array_equal(times,x) for x in channels[:prior]):continue
        good,possible=_rotation_channel(times)
        for group,pool in ((good,records),(possible,weak)):
            for fit in group:
                rpm=fit['rpm'];fit={**fit,'channel':name,'rank_score':_rotation_rank(fit)}
                if rpm not in pool or fit['rank_score']>pool[rpm]['rank_score']:pool[rpm]=fit
    # Characterize every fitted candidate, including alternatives. Reuse a
    # single per-event screen for all possible rotation periods.
    profile=music_profile if music_profile is not None else onset_profile(audio)
    all_times=np.unique(np.concatenate(channels)) if channels else []
    features=event_features(audio,all_times,profile) if records or weak or diagnostics is not None else []
    block={'profile':profile,'events':features}
    for fit in list(records.values())+list(weak.values()):
        check=fit_screen(fit['click_times_s'],fit['period'],[block])
        fit['musical_screen']=check
        if check.get('rhythm_like'):
            fit['rhythm_like']=True;fit['rank_score']*=.20
    if diagnostics is not None:diagnostics['music_block']=block
    ranked=_adjust_rotation_aliases(list(records.values()))
    if diagnostics is not None:
        diagnostics['speed_trials']=ranked
        diagnostics['tentative_trials']=sorted(weak.values(),key=lambda v:v['rank_score'],reverse=True)
    if not ranked:return None
    if len(ranked)>1 and ranked[0]['rank_score']<ranked[1]['rank_score']*1.22:
        if diagnostics is not None:diagnostics['ambiguous']=True
        return None
    winner=ranked[0]
    # Examine the actual waveforms at matched timestamps. A long repeated
    # musical attack has more sustained HF energy than a short impulse.
    # Do not require identical scratch shapes, which may change with wear.
    times=winner.get('click_times_s',[]); impulse=[]; quiet=[]; shapes=[]
    work=np.asarray(audio,dtype=float)
    hp=signal.sosfilt(signal.butter(2,2400,fs=SAMPLE_RATE,btype='highpass',output='sos'),work,axis=0)
    overall=float(np.sqrt(np.mean(work**2)))
    for t in times[:80]:
        j=int(t*SAMPLE_RATE); lo=max(0,j-150); hi=min(len(hp),j+300)
        if hi-lo<250:continue
        ch=int(np.argmax(np.max(np.abs(hp[lo:hi]),axis=0))); y=hp[:,ch]; k=lo+int(np.argmax(np.abs(y[lo:hi])))
        a=max(0,k-88); b=min(len(y),k+88); c=max(0,k-660); d=min(len(y),k+660)
        energy=float(np.sum(y[c:d]**2)); core=float(np.sum(y[a:b]**2)); impulse.append(core/max(energy,1e-18))
        q=work[max(0,k-11025):max(0,k-1323),ch]
        if len(q):quiet.append(float(np.sqrt(np.mean(q*q)))<=overall*.55)
        if k>=88 and k+88<len(y):
            shape=y[k-88:k+88]; shapes.append(shape/max(float(np.linalg.norm(shape)),1e-12))
    if impulse:
        winner['impulse_energy_fraction']=round(float(np.median(impulse)),3)
        winner['quiet_click_fraction']=round(float(np.mean(quiet)),3) if quiet else None
        # High repeated waveform similarity plus extended attack and no quiet
        # clicks is more consistent with a looped drum/sample than a scratch.
        similarities=[abs(float(np.dot(a,b))) for a,b in zip(shapes,shapes[1:])]
        winner['waveform_similarity']=round(float(np.median(similarities)),3) if similarities else None
        winner['rhythm_like']=bool(winner.get('rhythm_like') or (len(impulse)>=6 and np.median(impulse)<.45 and quiet and np.mean(quiet)<.1 and similarities and np.median(similarities)>.80))
    return winner

def _crackle_window(audio):
    """Count non-rhythmic impulsive clicks; weaker hint than rotational defects.

    These are *not* a vinyl classifier. Clipped percussion, digital glitches,
    radio static and transfer defects can make similar impulses.
    """
    channel_counts = []
    for ch in range(2):
        ts = _click_candidates(audio[:,ch], SAMPLE_RATE)
        if len(ts) < 6:
            continue
        intervals = np.diff(ts)
        if len(intervals) < 5:
            continue
        cv = float(np.std(intervals) / (np.mean(intervals)+1e-12))
        if cv < 0.45:
            continue  # regular beats are unlikely to be random surface crackle
        if len(ts) > 120:
            continue  # highly transient music is not informative
        channel_counts.append(len(ts))
    return max(channel_counts, default=0)


def _surface_noise_window(audio, click_cache=None):
    """Screen for irregular broadband disc surface crackle.

    Unlike RPM detection, this does NOT require one defect per revolution.
    Check high-pass impulsiveness in half-second frames, and preferentially
    count noise in quiet passages. Short, regular drums must not be treated
    as record-surface evidence on their own.

    Output is an evidence feature set, NOT a calibrated probability.
    """
    channel_reports = []
    for channel in range(1 if audio.shape[1]==2 and np.array_equal(audio[:,0],audio[:,1]) else audio.shape[1]):
        work = signal.resample_poly(audio[:, channel].astype(np.float64), 160, 441)
        fs = 16000
        high = signal.sosfilt(
            signal.butter(4, 3800, btype="highpass", fs=fs, output="sos"), work
        )
        frame = fs // 2
        n = len(work) // frame
        if n < 8:
            continue
        raw = work[:n * frame].reshape(n, frame)
        upper = high[:n * frame].reshape(n, frame)
        full_rms = np.sqrt(np.mean(raw * raw, axis=1) + 1e-20)
        high_rms = np.sqrt(np.mean(upper * upper, axis=1) + 1e-20)
        ratio = high_rms / (full_rms + 1e-12)
        centered = upper - upper.mean(axis=1, keepdims=True)
        variance = np.mean(centered * centered, axis=1)
        fourth = np.mean(centered ** 4, axis=1)
        kurt = fourth / (variance * variance + 1e-22)
        active = (full_rms > 0.00020) & (high_rms > 0.00015)
        typical = max(float(np.median(full_rms[active])) if np.any(active) else 0, 1e-5)
        quiet = (active & (full_rms < 0.52 * typical)
                 & (ratio >= 0.10) & (kurt >= 9))
        crackly = active & (kurt >= 10) & (ratio >= .045)
        # Existing strong impulsive-click detector is additional independent
        # evidence; use CV to reject exact click trains / drum machines.
        events = click_cache[channel] if click_cache is not None and channel<len(click_cache) else _click_candidates(audio[:, channel].astype(float), SAMPLE_RATE)
        gaps = np.diff(events)
        irregular = bool(len(events) >= 10 and len(gaps) >= 7 and
                         np.std(gaps) / max(np.mean(gaps), 1e-12) > .58)
        event_frames = np.floor(events * 2).astype(int)
        quiet_clicks = int(sum(0 <= t < len(quiet) and quiet[t] for t in event_frames))
        channel_reports.append({
            "quiet_frames": int(quiet.sum()),
            "crackly_frames": int(crackly.sum()),
            "frames": int(active.sum()),
            "clicks": int(len(events)),
            "quiet_clicks": quiet_clicks,
            "channel": "L" if channel==0 else "R",
            "click_times_s": events.round(4).tolist(),
            "irregular": irregular,
            "high_frequency_ratio": float(np.median(ratio[active])) if np.any(active) else 0.0,
        })
    if not channel_reports:
        return {"quiet_frames": 0, "crackly_frames": 0, "frames": 0,
                "clicks": 0, "quiet_clicks": 0, "irregular": False,
                "high_frequency_ratio": 0.0}
    return max(channel_reports, key=lambda r: (
        r["quiet_frames"] * 5 + min(r["crackly_frames"], 30)
        + min(r["clicks"], 30) * .2
    ))



def _hiss_window(audio, original_rate, bandwidth=None):
    """Measure persistent broadband floor clusters, not the spread of all music.

    Average channel *power*, not waveforms (uncorrelated/anti-phase hiss can
    cancel in a mono mix). Compare contiguous quiet seconds, allowing music
    to obscure the floor at other times. The same test can detect digital or
    radio noise, so a positive reading is not a cassette identification.
    """
    # Respect native Nyquist and a measured restricted programme band.
    # Keep the historical fixed band for full-bandwidth measurements.
    reach=(bandwidth or {}).get('range_khz')
    hi=min(7400.,original_rate*.43, float(reach)*850 if reach and reach<9.0 else 7400.)
    adaptive=hi<7399.
    lo=max(1500.,hi*.65) if adaptive else 4800.
    if hi-lo<1000:return None
    bounds=np.linspace(lo,hi,4)
    mid_lo=500. if adaptive else 1000.
    mid_hi=min(3900.,lo*.85) if adaptive else 3900.
    audio=np.asarray(audio)
    if audio.ndim==1: audio=audio[:,None]
    y=signal.resample_poly(audio,160,441,axis=0) # 16 kHz
    fs=16000; blocks=len(y)//fs
    if blocks<4:return None
    arr=[]
    for ix in range(blocks):
        seg=y[ix*fs:(ix+1)*fs]
        rms=float(np.sqrt(np.mean(seg**2)))
        ff, pp=signal.welch(seg,fs=fs,nperseg=4096,noverlap=2048,axis=0)
        pp=np.mean(pp,axis=1)
        high=(ff>=lo)&(ff<=hi); mid=(ff>=mid_lo)&(ff<=mid_hi)
        hp=np.maximum(pp[high],1e-24)
        energy=max(float(integrate.trapezoid(hp,ff[high])),1e-22)
        high_db=10*np.log10(energy)
        medium=max(float(integrate.trapezoid(pp[mid],ff[mid])),1e-22)
        ratio_db=10*np.log10(energy/medium)
        flat=float(np.exp(np.mean(np.log(hp)))/np.mean(hp))
        bands=[10*np.log10(max(float(np.mean(pp[(ff>=l)&(ff<h)])),1e-24)) for l,h in zip(bounds[:-1],bounds[1:])]
        arr.append((rms,high_db,ratio_db,flat,max(bands)-min(bands)))
    x=np.asarray(arr); median_rms=float(np.median(x[:,0]))
    quieter=x[:,0]<=max(.019,median_rms*.44)
    # When no true silence exists, admit low-level passages only if there is
    # actual programme-level contrast. Constant loud music is not a quiet bed.
    if np.sum(quieter)<3 and np.percentile(x[:,0],25)<median_rms*.60:
        quieter|=x[:,0]<=np.percentile(x[:,0],25)
    checked=int(np.sum(quieter))
    under_music=under_music_floor(y,lo,hi,fs)
    if checked<2:return {'usable':False,'quiet_frames':checked,'frames':blocks,'band_hz':[round(lo),round(hi)],'adaptive_band':adaptive,'under_music':under_music}
    # A sufficiently flat, broad floor with nonzero energy. Require repeated
    # similar levels; a single cymbal decay cannot establish the noise bed.
    candidate=quieter & (x[:,1]>=-86) & (x[:,1]<=-28) & (x[:,3]>=.60) & (x[:,2]>=-42) & (x[:,4]<=12)
    eligible=np.flatnonzero(candidate)
    best=np.array([],dtype=int); best_rank=(-1,-1,-1)
    for i in eligible:
        ids=eligible[np.abs(x[eligible,1]-x[i,1])<=2.5]
        if len(ids)<2:continue
        # Count the longest uninterrupted run; allow recurring floor in quiet gaps.
        run=longest=1
        for left,right in zip(ids,ids[1:]):
            run=run+1 if right==left+1 else 1
            longest=max(longest,run)
        if longest==2 and len(ids)==2 and np.ptp(x[ids,1])<=1.5 and np.min(x[ids,3])>=.72:
            pass # two adjacent, flat, similarly loud quiet seconds: weak support only
        elif longest<3 and len(ids)<4:
            # Three separated quiet seconds can independently reproduce the
            # same floor. Require tighter level and flatness agreement.
            if len(ids)<3 or np.ptp(x[ids,1])>2.0 or np.min(x[ids,3])<.75:continue
        rank=(int(longest>=3),len(ids),-float(np.median(x[ids,1])))
        # Prefer the actual lower floor over louder, music-contaminated groups
        # when both have at least three consecutive seconds.
        if len(best) and rank[0]==best_rank[0]==1 and np.median(x[ids,1])<np.median(x[best,1])-6:
            best=ids; best_rank=rank
        elif len(best) and rank[0]==best_rank[0]==1 and np.median(x[ids,1])>np.median(x[best,1])+6:
            continue
        elif rank>best_rank:
            best=ids; best_rank=rank
    q=x[best] if len(best) else x[quieter]
    level=float(np.median(q[:,1])); flat=float(np.median(q[:,3])); ratio=float(np.median(q[:,2]))
    spread=float(np.percentile(q[:,1],75)-np.percentile(q[:,1],25))
    possible=bool(len(best)>=3 and flat>=.64 and spread<=4.5)
    supported=bool(possible and len(best)>=4 and level>=-72 and flat>=.72)
    # Preserve every checked reading, even those obscured by music.
    selected=set(best.tolist())
    return {'usable':True,'quiet_frames':checked,'frames':blocks,
            'noise_dbfs':round(level,1),'flatness':round(flat,3),'ratio_db':round(ratio,1),
            'persistent':round(len(best)/checked,3),'spread_db':round(spread,1),
            'floor_frames':len(best),'broadband_candidates':len(eligible),
            'quiet_spread_db':round(float(np.percentile(x[quieter,1],75)-np.percentile(x[quieter,1],25)),1),
            'quiet_readings':[{'time':float(i)+.5,'noise_dbfs':round(float(x[i,1]),1),'flatness':round(float(x[i,3]),3),'band_spread_db':round(float(x[i,4]),1),'in_floor_group':int(i) in selected} for i in np.flatnonzero(quieter)],
            'under_music':under_music,'supported':supported,'possible':possible,'band_hz':[round(lo),round(hi)],'adaptive_band':adaptive}


def _consolidate_hiss(windows):
    measured=[w.get('hiss') for w in windows if w.get('hiss') and w['hiss'].get('usable')]
    under=[w['hiss']['under_music'] for w in windows if ((w.get('hiss') or {}).get('under_music') or {}).get('candidate')]
    if not measured and under:
        return verdict('Possible hiss-like bed beneath music','Tentative',f'{len(under)} excerpt(s) contain a stable lower spectral envelope despite changing programme levels; not an isolated noise-floor measurement.')
    if not measured:
        return verdict('Hiss not measurable','Not measurable',
            'Too few sufficiently quiet passages or insufficient bandwidth to isolate a broadband noise floor.')
    supported=[x for x in measured if x.get('supported')]
    possible=[x for x in measured if x.get('possible')]
    readings=possible or measured
    bands=sorted({tuple(x.get('band_hz',(4800,7400))) for x in readings})
    band_text=', '.join(f'{lo/1000:.2f}–{hi/1000:.2f} kHz' for lo,hi in bands)
    metric={'quiet_hiss_dbfs':round(float(np.median([x['noise_dbfs'] for x in readings])),1),
            'quiet_frames':sum(x['quiet_frames'] for x in measured),
            'floor_frames':sum(x.get('floor_frames',0) for x in possible),
            'persistent_percent':round(100*sum(x.get('floor_frames',0) for x in possible)/max(1,sum(x['quiet_frames'] for x in measured)),1),
            'spectral_flatness':round(float(np.median([x['flatness'] for x in readings])),3),
            'assessed_sections':len(measured),'positive_sections':len(possible),'bands_hz':[list(b) for b in bands],'band_description':band_text}
    if supported:
        cert='High' if len(supported)>=2 or sum(x.get('floor_frames',0) for x in supported)>=8 else 'Possible'
        label='Steady background hiss detected'
    elif possible:
        cert='Possible'; label='Possible broadband hiss'
    elif under:
        return verdict('Possible hiss-like bed beneath music','Tentative',f'{len(under)} excerpt(s) contain a stable lower spectral envelope despite changing programme levels; not an isolated noise-floor measurement.')
    else:
        cert='Not detected'; label='No clear background hiss'
    detail=(f'{metric["floor_frames"]} of {metric["quiet_frames"]} checked quieter one-second passages form stable broadband floor groups; '
            f'Measured band(s): {band_text}; median band level {metric["quiet_hiss_dbfs"]:.1f} dBFS, spectral flatness {metric["spectral_flatness"]:.3f}. '
            'Hiss can originate in tape, vinyl, radio reception or electronics; absence of a qualifying floor is not proof of silence.')
    return {'result':label,'certainty':cert,'detail':detail,'metrics':metric}


def _noise_alignment(envelopes, k, rate):
    """Locate real high-band noise bursts near a fitted recurrence period.

    Legacy v2.9.8 regression helper; not called by the v2.9.9 analyzer. Peaks
    are independently measured, never placed at predicted positions. A missing
    or dissimilar burst is left blank. Times here are relative to the excerpt.
    """
    z=np.mean([v/max(float(np.std(v)),1e-9) for v in envelopes],axis=0)
    z=ndimage.gaussian_filter1d(z,1.5)
    half=max(3,round(rate*.035)); tol=max(2,round(k*.055))
    peaks=signal.find_peaks(z,distance=max(2,round(rate*.045)),prominence=.35,height=.45)[0]
    peaks=peaks[(peaks>=half)&(peaks<len(z)-half)]
    if not len(peaks):return {}
    # Bound the search, using the most prominent observed bursts as anchors.
    anchors=peaks[np.argsort(z[peaks])[-32:]]
    best=None
    for anchor in anchors:
        template=z[anchor-half:anchor+half+1]; template=template-template.mean()
        norm=np.linalg.norm(template)
        if norm<1e-8:continue
        rows=[]
        for turn in range(8):
            expected=int(anchor+turn*k)
            if expected+tol+half>=len(z):break
            left=np.searchsorted(peaks,expected-tol); right=np.searchsorted(peaks,expected+tol,side='right')
            candidates=[]
            for q in peaks[left:right]:
                if turn==0 and q!=anchor:continue
                seg=z[q-half:q+half+1]; seg=seg-seg.mean()
                similarity=float(np.dot(template,seg)/max(norm*np.linalg.norm(seg),1e-9))
                if similarity>=.60:
                    candidates.append((similarity-.15*abs(q-expected)/tol, int(q),similarity))
            if candidates:
                _,q,similarity=max(candidates)
                rows.append((turn,q,similarity))
        if len(rows)<3:continue
        rank=(len(rows),sum(v[2] for v in rows),-sum(abs(v[1]-anchor-v[0]*k) for v in rows))
        if best is None or rank>best[0]:best=(rank,rows)
    if best is None:return {}
    rows=best[1]
    return {'event_times_s':[round(q/rate,5) for _,q,_ in rows],
            'revolutions':[int(turn) for turn,_,_ in rows],
            'shape_similarity':[round(sim,3) for _,_,sim in rows],
            'tolerance_s':round(tol/rate,5)}


def _noise_event_patterns(envelopes, rate):
    """Screen observed bursts and compare their shapes BEFORE proposing a period.

    Bounded, continuous 25–100 RPM search. Pair comparisons do not use the
    autocorrelation result. A fitted chain requires consecutive similar events,
    not just a peak close to each prediction. This is a heuristic, not an
    independent recording or a calibrated statistical test.
    """
    bands=np.asarray([v/max(float(np.std(v)),1e-9) for v in envelopes[1:]])
    bands=ndimage.gaussian_filter1d(bands,1.5,axis=1)
    z=bands.mean(axis=0); half=max(3,round(rate*.045))
    peaks=signal.find_peaks(z,distance=max(2,round(rate*.060)),prominence=.65,height=.65)[0]
    peaks=peaks[(peaks>=half)&(peaks<len(z)-half)]
    # Bound dense noise and record the screening limit explicitly.
    count=len(peaks)
    if count>240:peaks=np.sort(peaks[np.argsort(z[peaks])[-240:]])
    result={'candidate_count':int(count),'screened_count':len(peaks),'event_times_s':[round(float(q/rate),5) for q in peaks],'patterns':[]}
    if len(peaks)<5:return result
    # Envelope width at half prominence, not a waveform-level click duration.
    widths=signal.peak_widths(z,peaks,rel_height=.5)[0]*1000/rate
    shapes=bands[:,peaks[:,None]+np.arange(-half,half+1)]
    shapes=shapes-shapes.mean(axis=2,keepdims=True)
    shapes=shapes/np.maximum(np.linalg.norm(shapes,axis=2,keepdims=True),1e-9)
    sim=np.minimum(*(s@s.T for s in shapes))
    # Compare the independently measured two-band shapes and relative levels.
    levels=bands[:,peaks]; comparable=np.abs((levels[0]-levels[1])[:,None]-(levels[0]-levels[1])[None,:])<=1.6
    sim=np.where(comparable,sim,-1.)
    dt=(peaks[None,:]-peaks[:,None])/rate
    valid=(sim>=.72)&(dt>=.6)&(dt<=2.4)
    gaps=dt[valid]; weights=sim[valid]
    if len(gaps)<4:return result
    # Histogram only pairs that already passed shape similarity. No AC or
    # nominal record speed enters this proposal step.
    step=.01; bins=np.arange(.595,2.416,step)
    votes=np.histogram(gaps,bins=bins,weights=weights)[0]
    smooth=np.convolve(votes,[.5,1,.5],mode='same')
    indices=signal.find_peaks(np.r_[0,smooth,0])[0]-1
    indices=indices[np.argsort(smooth[indices])[::-1]][:18]
    dense=count>=100 or count/max(len(z)/rate,1.)>=3.
    shape_rate=float(np.count_nonzero(np.triu(sim>=.72,1))/max(1,len(peaks)*(len(peaks)-1)/2)) if dense else 0.
    found=[]
    for ix in indices:
        center=(bins[ix]+bins[ix+1])/2
        near=np.abs(gaps-center)<=.014
        if near.sum()<4:continue
        p=float(np.median(gaps[near])); tol=max(2/rate,min(.020,p*.018))
        # Build directed links between similar events one or two turns apart.
        # Dynamic programming chooses the strongest chain without creating events.
        turns=np.rint(dt/p).astype(int)
        links=(sim>=.72)&(turns>=1)&(turns<=2)&(abs(dt-turns*p)<=tol)
        length=np.ones(len(peaks),int); quality=np.zeros(len(peaks)); prev=np.full(len(peaks),-1,int)
        for j in range(len(peaks)):
            ii=np.flatnonzero(links[:j,j])
            if len(ii):
                scores=length[ii]+quality[ii]*.025-(turns[ii,j]-1)*.2
                i=ii[np.argmax(scores)]; length[j]=length[i]+1; quality[j]=quality[i]+sim[i,j]-.25*(turns[i,j]-1);prev[j]=i
        end=int(np.argmax(length+quality*.025)); chain=[]
        while end>=0:chain.append(end);end=int(prev[end])
        chain=chain[::-1]
        if len(chain)<5:continue
        times=peaks[chain]/rate; rev=np.r_[0,np.cumsum(np.rint(np.diff(times)/p).astype(int))]
        if np.sum(np.diff(rev)==1)<4 or len(chain)/(rev[-1]+1)<.65:continue
        period,intercept=np.polyfit(rev,times,1)
        if not .6<=period<=2.4:continue
        residual=times-(intercept+period*rev); fit=float(np.sqrt(np.mean(residual**2)))
        if fit>tol*.65 or np.max(abs(residual))>tol*1.3:continue
        similarities=[float(sim[i,j]) for i,j in zip(chain,chain[1:])]
        # Compare every event to the first as well; a chain cannot drift from
        # one unrelated shape to another solely through adjacent matches.
        anchor_sim=sim[chain[0],chain[1:]]
        if np.median(anchor_sim)<.65:continue
        if dense:
            # Bursts are not impulses. Estimate how often an arbitrary pair
            # passes the shape gate; require a longer, tighter run in dense noise.
            from scipy.special import betainc
            span=max(times[-1]-times[0],period)
            local_rate=max(count/max(len(z)/rate,1.),np.count_nonzero((peaks/rate>=times[0])&(peaks/rate<=times[-1]))/span)
            occupancy=min(.95,2*tol*local_rate*max(.10,shape_rate))
            width=int(rev[-1]+1); n=len(chain)
            chance=min(1.,count*100*float(betainc(n-2,width-n+1,occupancy)))
            if n<8 or n/width<.75 or chance>.01 or np.median(anchor_sim)<.75:continue
        # Reject a matching lower-frequency musical rhythm. This check uses
        # the period fitted from events, not a high-band autocorrelation guess.
        low=envelopes[0]; lag=round(period*rate)
        music=float(np.dot(low[:-lag],low[lag:])/max(np.dot(low,low),1e-9))
        # Periodic musical tones may have high normalized correlation even
        # when their envelope hardly varies; compare modulation depth too.
        if music>.22 and float(np.std(low))>.25:continue
        score=float(len(chain)*float(np.mean(similarities))*len(chain)/(rev[-1]+1)/(1+fit/.012))
        found.append({'rpm':round(float(60/period),3),'period_s':round(float(period),5),'score':round(score,4),
                      'median_burst_width_ms':round(float(np.median(widths[chain])),1),'fit_error_ms':round(fit*1000,2),'event_count':len(chain),'coverage':round(float(len(chain)/(rev[-1]+1)),3),'music_correlation':round(music,3),
                      'noise_alignment':{'event_times_s':[round(float(t),5) for t in times],'revolutions':rev.tolist(),
                       'shape_similarity':[1.]+[round(s,3) for s in similarities],'tolerance_s':round(tol,5)}})
    for v in sorted(found,key=lambda v:v['score'],reverse=True):
        if not any(abs(v['rpm']/w['rpm']-1)<.018 for w in result['patterns']):result['patterns'].append(v)
    return result


def _consolidate_noise_events(windows):
    rows=[w.get('noise_events',{}).get('patterns',[]) for w in windows]
    clusters=[]
    for seed in [v for row in rows for v in row]:
        matched=[]
        for i,row in enumerate(rows):
            near=[v for v in row if abs(v['rpm']/seed['rpm']-1)<=.010]
            if near:matched.append({**max(near,key=lambda v:v['score']),'excerpt':i+1})
        if len(matched)<2 or len(matched)<math.ceil(len(rows)/2):continue
        score=sum(v['score'] for v in matched);rpm=float(np.median([v['rpm'] for v in matched]))
        clusters.append((score,rpm,matched))
    if not clusters:return {}
    score,rpm,matched=max(clusters,key=lambda v:v[0]); rivals=[v for v in clusters if abs(v[1]/rpm-1)>.025 and v[0]>=score*.8]
    return {'certainty':'Tentative' if rivals else 'Possible','ambiguous':bool(rivals),'measured_rpm':round(rpm,2),'period_s':round(60/rpm,5),'matched_sections':len(matched),'tested_sections':len(rows),'excerpts':matched}

def _rotational_noise_window(audio, original_rate, diagnostics=None, music_profile=None, envelope_sink=None):
    """Find recurring broadband noise texture, independent of discrete clicks.

    Compare high-band envelope autocorrelation with music-band modulation;
    require agreement between two bands and across successive turns.
    """
    fs=SAMPLE_RATE/2
    if len(audio)<SAMPLE_RATE*12 or original_rate<10000:return []
    x=signal.resample_poly(np.asarray(audio[:,0],dtype=np.float32),1,2)
    hop=int(fs*.005); rate=fs/hop
    top=min(10000.,original_rate*.46,fs*.46)
    bands=[(400,2200),(max(2300.,top*.45),top*.92),(max(3000.,top*.65),top)]
    if any(b<=a for a,b in bands):return []
    curves=[]; envelopes=[]
    for lo,hi in bands:
        y=signal.sosfilt(signal.butter(3,[lo,hi],fs=fs,btype='bandpass',output='sos'),x)
        z=y[:len(y)//hop*hop].reshape(-1,hop)
        power=np.mean(z*z,axis=1)
        # Reject nearly empty/encoder-suppressed bands rather than measuring numerical residue.
        if np.mean(power)<1e-12 or (envelopes and np.mean(power)<base_power*1e-6):return []
        if not envelopes:base_power=np.mean(power)
        e=np.log(power+1e-15);e-=ndimage.median_filter(e,size=41)
        e=np.clip(e,*np.percentile(e,[2,98]));e-=e.mean()
        envelopes.append(e)
    if envelope_sink is not None:
        envelope_sink.append((rate,np.asarray(envelopes)))
    # Event screening and all pair comparisons finish before computing AC.
    events=_noise_event_patterns(envelopes,rate)
    profile=music_profile if music_profile is not None else onset_profile(audio)
    rejected=[]; accepted=[]
    for v in events['patterns']:
        check=fit_screen(v['noise_alignment']['event_times_s'],v['period_s'],[{'profile':profile}],noise=True)
        v['musical_screen']=check
        if check.get('rhythm_like'):rejected.append({'method':'noise bursts','rpm':v['rpm'],**check})
        else:accepted.append(v)
    events['patterns']=accepted;events['rhythm_rejected']=rejected
    if diagnostics is not None:diagnostics.update(events)
    for e in envelopes:
        c=signal.correlate(e,e,method='fft')[len(e)-1:]
        if c[0]<1e-9:return []
        curves.append(c[:int(rate*5.0)+5]/c[0])
    low,a,b=curves; high=(a+b)/2
    def nearby(v,k,r=2):return float(np.max(v[max(0,k-r):k+r+1]))
    out=[]
    for k in signal.find_peaks(high)[0]:
        if not 25<=60*rate/k<=100:continue
        one=min(nearby(a,k),nearby(b,k)); two=min(nearby(a,2*k),nearby(b,2*k))
        music=nearby(low,k); contrast=one-max(0,music)
        standard=any(abs((60*rate/k)/rpm-1)<=.025 for rpm in (100/3,45,78,80))
        if one<(.07 if standard else .085) or two<(.055 if standard else .065) or contrast<(.04 if standard else .045):continue
        rhythm,beat=beat_match(profile,k/rate)
        if rhythm>=.52 and music>=.09:
            rejected.append({'method':'continuous noise','rpm':round(60*rate/k,3),'rhythm_score':round(rhythm,3),'related_bpm':round(60/beat,1) if beat else None})
            continue
        score=.65*one+.35*two
        out.append({'rpm':round(float(60*rate/k),3),'period_s':round(float(k/rate),5),'correlation':round(one,4),'second_turn_correlation':round(two,4),'music_correlation':round(music,4),'score':round(score,4)})
    candidates=sorted(out,key=lambda v:v['score'],reverse=True)[:12]
    for v in candidates:
        near=[p for p in events['patterns'] if abs(p['rpm']/v['rpm']-1)<=.018]
        matched=max(near,key=lambda p:p['score']) if near else None
        v['noise_alignment']=matched['noise_alignment'] if matched else {}
        if matched:v['event_alignment_period_s']=matched['period_s']
        v['alignment_method']='event_first'
    return candidates


def _consolidate_rotational_noise(windows):
    """Only score a stable texture across independently sampled excerpts."""
    rows=[w.get('rotational_noise') or [] for w in windows]
    clusters=[]
    for seed in [v for row in rows for v in row]:
        matched=[]
        for i,row in enumerate(rows):
            near=[v for v in row if abs(v['rpm']/seed['rpm']-1)<=.010]
            if near:matched.append({**max(near,key=lambda v:v['score']),'excerpt':i+1})
        if len(matched)<2 or len(matched)<math.ceil(len(rows)/2):continue
        strongest=max(v['correlation'] for v in matched)
        standard=any(abs(seed['rpm']/rpm-1)<=.025 for rpm in (100/3,45,78,80))
        if strongest<(.15 if standard and len(matched)>=3 else .19):continue
        score=sum(v['score'] for v in matched)
        rpm=float(np.median([v['rpm'] for v in matched]))
        clusters.append((score,rpm,matched))
    if not clusters:return {}
    score,rpm,matched=max(clusters,key=lambda v:v[0])
    # An autocorrelation also peaks every second turn. Prefer a shorter
    # supported period when its score is nearly as good; never assume 78 RPM.
    faster=[v for v in clusters if abs(v[1]/rpm-2)<.045 and v[0]>=score*.78 and len(v[2])>=len(matched)-1]
    if faster:score,rpm,matched=max(faster,key=lambda v:v[0])
    # Reject similarly strong unrelated repetition rates.
    for rival,other,_ in clusters:
        ratio=max(rpm,other)/min(rpm,other)
        if abs(rpm/other-1)>.035 and abs(ratio-round(ratio))>.045 and rival>=score*.85:return {}
    strength='High' if len(matched)>=3 and max(v['correlation'] for v in matched)>=.27 else 'Possible'
    return {'certainty':strength,'measured_rpm':round(rpm,2),'period_s':round(60/rpm,5),'matched_sections':len(matched),'tested_sections':len(rows),'excerpts':matched}


def _upper_band_disc_screen(audio, original_rate, music_profile=None):
    """Supplementary quiet-passage crackle and stereo-difference rotation.

    Disjoint upper bands retain impulses lost at 16 kHz downsampling. The
    difference signal reduces common music. No nominal RPM is used to select
    the autocorrelation peak; weak candidates need three separate excerpts.
    """
    fs=SAMPLE_RATE
    if original_rate<32000 or len(audio)<fs*12:return {}
    band_limits=((3800,7800),(8000,14000))
    a=np.asarray(audio,dtype=np.float32)
    n=len(a)//(fs//2); frame=fs//2
    raw=a[:n*frame].reshape(n,frame,-1)
    rms=np.sqrt(np.mean(raw*raw,axis=1))
    quiet=(rms<.65*np.median(rms,axis=0))&(rms>.0002)
    flags=quiet.copy()
    side_curves=[]; hop=220; rate=fs/hop
    stereo=a.shape[1]>1 and not np.array_equal(a[:,0],a[:,1])
    def curve(y,peak):
        z=y[:len(y)//hop*hop].reshape(-1,hop)
        e=np.log((np.max(np.abs(z),axis=1) if peak else np.sqrt(np.mean(z*z,axis=1)))+1e-7)
        e-=ndimage.median_filter(e,101)
        if peak:e=np.clip(e,0,3)
        e-=e.mean(); c=signal.correlate(e,e,method='fft')[len(e)-1:]
        return c/max(float(c[0]),1e-12)
    for lo,hi in band_limits:
        h=signal.sosfilt(signal.butter(3,[lo,hi],fs=fs,btype='bandpass',output='sos'),a,axis=0)
        frames=h[:n*frame].reshape(n,frame,-1)
        power=np.mean(frames*frames,axis=1)
        kurt=np.mean(frames**4,axis=1)/np.maximum(power**2,1e-25)
        flags &= (kurt>=20)&(np.sqrt(power)>=.008*rms)&(power>1e-10)
        if stereo:
            side=(h[:,0]-h[:,1])/2
            if np.mean(side*side)>1e-10:side_curves.append(curve(side,True))
    qcount=int(np.max(flags.sum(axis=0)))
    result={'quiet_impulsive_frames':qcount,'quiet_frames_tested':int(np.max(quiet.sum(axis=0))),'rotation':[]}
    if len(side_curves)!=2:return result
    mid=a.mean(axis=1)
    low=curve(signal.sosfilt(signal.butter(2,[300,3000],fs=fs,btype='bandpass',output='sos'),mid),False)
    x,y=side_curves; c=np.minimum(x,y)
    peaks=[int(k) for k in signal.find_peaks(c[:round(rate*2.4)+1])[0] if .6<=k/rate<=2.4]
    if not peaks:return result
    k=max(peaks,key=lambda k:c[k]);one=float(c[k]);two=float(c[2*k]);music=float(low[k])
    rival=max((float(c[j]) for j in peaks if abs(j/k-1)>.035),default=0.)
    # A dominant peak in BOTH disjoint bands, above the common music
    # envelope and random competing lags; a second turn must remain positive.
    if one>=.075 and two>=.015 and one-max(0.,music)>=.04 and one>=1.55*max(rival,.01):
        rhythm,beat=beat_match(music_profile if music_profile is not None else onset_profile(audio),k/rate)
        if rhythm>=.52 and music>=.09:
            result['rhythm_rejected']=[{'method':'stereo-difference noise','rpm':round(60*rate/k,3),'rhythm_score':round(rhythm,3),'related_bpm':round(60/beat,1) if beat else None}];return result
        result['rotation']=[{'rpm':round(60*rate/k,3),'period_s':round(k/rate,5),'correlation':round(one,4),'second_turn_correlation':round(two,4),'music_correlation':round(music,4),'score':round(.65*one+.35*two,4),'noise_alignment':{},'alignment_method':'stereo_difference','band_correlations':[round(float(x[k]),4),round(float(y[k]),4)]}]
    return result


def _consolidate_side_rotation(windows):
    rows=[(w.get('upper_disc') or {}).get('rotation',[]) for w in windows]
    clusters=[]
    for seed in [v for row in rows for v in row]:
        matched=[{**v,'excerpt':i+1} for i,row in enumerate(rows) for v in row if abs(v['rpm']/seed['rpm']-1)<=.006]
        if len(matched)>=3 and len(matched)>=math.ceil(len(rows)*.75):
            clusters.append(matched)
    if not clusters:return {}
    best=max(clusters,key=lambda row:sum(v['score'] for v in row))
    rpm=float(np.median([v['rpm'] for v in best]))
    return {'certainty':'Possible','measured_rpm':round(rpm,2),'period_s':round(60/rpm,5),'matched_sections':len(best),'tested_sections':len(rows),'excerpts':best,'method':'stereo_difference'}


def _consolidate_surface(windows):
    """Conservative qualitative disc-noise conclusion from independent clues."""
    reports = [w["surface"] for w in windows]
    quiet = sum(r["quiet_frames"] for r in reports)
    broad = sum(r["crackly_frames"] for r in reports)
    clicks = sum(r["clicks"] for r in reports if r["irregular"])
    broad_sections = sum(r["crackly_frames"] >= 9 for r in reports)
    irregular_sections = sum(r["irregular"] for r in reports)
    # Most convincing: irregular impulses and granular non-Gaussian HF noise
    # *during quiet passages*, which are less likely to be drums.
    if quiet >= 3 and broad >= 8 and irregular_sections >= 1:
        strong_disc = quiet >= 5 and broad >= 25 and clicks >= 12
        detail = (f"Detected irregular short clicks ({clicks} in qualifying sections) "
                  f"and a crackling high-frequency texture in {broad} half-second frames. "
                  f"Importantly, {quiet} noisy frames occurred during quieter passages, "
                  "where ordinary musical percussion is less likely to explain them. "
                  "This strongly suggests a transferred grooved disc (vinyl or shellac); "
                  "it does not reveal record RPM or prove the last playback device was a turntable.")
        return verdict("Disc crackle found", "High" if strong_disc else "Possible", detail)
    upper=[w.get('upper_disc') or {} for w in windows]
    q=sum(v.get('quiet_impulsive_frames',0) for v in upper)
    supported=sum(v.get('quiet_impulsive_frames',0)>=3 for v in upper)
    granular=[w.get('granular_disc') or {} for w in windows]
    gq=sum(v.get('granular_quiet_events',0) for v in granular)
    gs=sum(v.get('granular_quiet_events',0)>=4 for v in granular)
    gf=sum(v.get('granular_frames',0) for v in granular)
    # Broad short impulses in near-quiet lead-ins and fades are more useful
    # than dense musical attacks. Require independent excerpts for full credit.
    loud_quiet=sum(v.get('granular_quiet_events',0)>=4 and (v.get('granular_quiet_median_dbfs') or -150)>=-65 for v in granular)
    if gs>=2 and gq>=12 and loud_quiet>=2:
        return {**verdict('Disc-like granular crackle','Possible',f'{gq} short broadband impulses in quiet passages across {gs} excerpts, plus {gf} half-second frames of granular impulses. This supports a disc transfer; other impulsive noise can imitate it.'),'metrics':{'granular_quiet_events':gq,'granular_supported_sections':gs,'granular_frames':gf}}
    if q>=10 and supported>=2:
        return {**verdict('Disc-like surface crackle','Possible',f'{q} quiet half-second frames in {supported} excerpts contain short, strongly impulsive energy in two separate upper-frequency bands (3.8–7.8 and 8–14 kHz). This is compatible with disc crackle, although other impulsive noise can imitate it.'),'metrics':{'upper_band_quiet_frames':q,'upper_band_supported_sections':supported,'upper_band_tested_sections':len(upper)}}
    if (irregular_sections >= 2 and broad_sections >= 2 and broad >= 20) or (
        quiet >= 3 and broad >= 14):
        return verdict(
            "Disc-like surface crackle", "Tentative",
            f"Random short impulses and a granular high-frequency texture appear in "
            f"{broad} half-second frames, including {quiet} quiet frames. "
            "These are consistent with a disc transfer but could be noise from another source.",
        )
    if irregular_sections and broad >= 12:
        return verdict(
            "Some surface-crackle evidence", "Tentative",
            f"Irregular impulsive noise and high-frequency transients appear in {broad} "
            "half-second frames, but quiet-section corroboration is insufficient.",
        )
    if gq>=8 and loud_quiet>=1:
        return {**verdict('Some granular surface crackle','Tentative',f'{gq} short broadband impulses in quiet passages; possible disc noise, but not uniquely vinyl.'),'metrics':{'granular_quiet_events':gq,'granular_supported_sections':gs,'granular_frames':gf}}
    return verdict(
        "No distinctive disc crackle found", "Not detected",
        "No sufficiently corroborated irregular broadband crackle appeared "
        "in the sections analyzed. Clean records may produce none.",
    )


def _consolidate_vinyl(windows):
    hits=[w['vinyl'] for w in windows if w['vinyl']]
    if not hits:
        return verdict('No reliable RPM clue','Not detected',
            'No sufficiently repeatable groups of sharp clicks aligned with 33⅓, 45 or 78 RPM. ' 
            'Random surface crackle can indicate a record without giving its speed.')
    # Prefer better-supported speeds across excerpts without averaging distinct speeds.
    ranked_pool=[h for h in hits if not h.get('rhythm_like')] or hits
    totals={}
    for h in ranked_pool:
        totals[h['rpm']]=totals.get(h['rpm'],0)+h.get('rank_score',h['score']*(1.15 if not h.get('relaxed') else 1.))
    ranked=sorted(totals.items(), key=lambda kv:kv[1],reverse=True)
    if len(ranked)>1 and ranked[0][1] < ranked[1][1]*1.24:
        return verdict('Possible turntable pattern','Tentative',
            'Several rotation speeds fit similarly. Short rhythmic musical sounds may be responsible.')
    rpm=ranked[0][0]
    matched=[h for h in ranked_pool if h['rpm']==rpm]
    best=max(matched,key=lambda h:h.get('rank_score',h['score']))
    events=best['events']
    name=('33⅓' if abs(rpm-33.333)<.2 else f'{rpm:g}')
    high_match = any(not h.get('rhythm_like') and not h.get('relaxed') and h['events'] >= 10 and h.get('short_links',h['pairs']) >= 7 for h in matched)
    good_match = bool(any(not h.get('relaxed') for h in matched) or any(h['events'] >= 7 and h.get('short_links',h['pairs']) >= 5
                                    and h['fit_ms'] <= 16 for h in matched))
    label = f'Likely {name} RPM' if good_match else f'Possible {name} RPM'
    detail = (f'{events} quick clicks match the timing of a {name} RPM disc in the strongest excerpt; '
              f'{len(best.get("phase_groups") or [])} recurring click group(s), {len(matched)} matching excerpt(s). '
              'Music or repeated drum sounds can sometimes imitate this pattern. Competing harmonic fits may represent equally spaced defects or alternate turns.')
    result=verdict(label, 'High' if high_match else 'Possible' if good_match else 'Tentative', detail)
    if best.get('rhythm_like'):
        result.update(certainty='Tentative',result=f'Possible {name} RPM (rhythmic pattern)')
        result['detail']+=' Musical attack timing or repeated extended waveforms resemble percussion; this click fit is not scored as vinyl.'
    result['nominal_rpm']=rpm
    ratio=(60/best['period'])/rpm
    if abs(ratio-1)>.025 and not best.get('rhythm_like'):
        result.update(result=f'Best guess: {name} RPM (off nominal)',certainty='Possible' if high_match or good_match else 'Tentative')
    result['detail']+=f' Actual fitted speed {60/best["period"]:.3f} RPM; relative to {name} RPM this implies {(ratio-1)*100:+.2f}% difference from the nominal RPM, if that interpretation is correct. This is a rotation-timing measurement, not an independent playback-speed estimate.'
    return result


def _recover_click_rotation(rotation,duration):
    """Recover cross-excerpt timing without assuming any noise-derived RPM.

    The already accepted excerpt fits need no redundant second search. For
    unresolved clicks, fit bounded windows of both screened timestamp sets
    separately; different detection thresholds must not double-count events.
    """
    if rotation.get('click_matches') and rotation.get('nominal_rpm') is not None and rotation.get('certainty') in ('High','Possible'):
        return
    candidates=[]
    for rows,blocks in ((rotation.get('full_file_screen',[]),rotation.get('full_file_music_blocks',[])),(rotation.get('click_candidates_by_excerpt',[]),rotation.get('excerpt_music_blocks',[]))):
        merged=[]
        for t in sorted(t for row in rows for t in row.get('click_times_s',[]) if math.isfinite(t)):
            if not merged or t-merged[-1]>.008:merged.append(t)
        if not 7<=len(merged)<=1800:continue
        times=np.array(merged)
        for start in np.arange(0,max(1,duration-8),32.):
            part=times[(times>=start)&(times<start+48.)]
            if not 7<=len(part)<=350:continue
            good,_=_rotation_channel(part)
            for v in good:
                check=fit_screen(v['click_times_s'],v['period'],blocks)
                candidates.append({**v,'channel':'L/R full-file','rank_score':_rotation_rank(v)*(.20 if check.get('rhythm_like') else 1),'musical_screen':check,'rhythm_like':check.get('rhythm_like',False)})
    pool={}
    for v in candidates:
        if v['rpm'] not in pool or v['rank_score']>pool[v['rpm']]['rank_score']:pool[v['rpm']]=v
    ranked=_adjust_rotation_aliases(list(pool.values()))
    for fit in ranked:
        trial={'start_seconds':float(min(fit['click_times_s'])),'rpm':fit['rpm'],'period_s':round(fit['period'],5),'measured_rpm':round(60/fit['period'],3),'fit_error_ms':fit['fit_ms'],'channel':'L/R full-file','score':fit['score'],'rank_score':fit['rank_score'],'strict':not fit['relaxed'],'tentative_fit':False,'wide_search':bool(fit.get('wide_search')),'phase_groups':fit['phase_groups'],'click_times_s':fit['click_times_s'],'linked_pairs':fit['linked_pairs'],'missing_turns':fit['missing_turns'],'candidate_count':fit['candidate_count'],'speed_error_percent':round((60/fit['period']/fit['rpm']-1)*100,3),'correction_percent':round((fit['rpm']*fit['period']/60-1)*100,3),'full_file_fit':True,'waveform_unchecked':not bool(fit.get('musical_screen')),'musical_screen':fit.get('musical_screen',{}),'rhythm_like':fit.get('rhythm_like',False),'ambiguous':len(ranked)>1 and ranked[0]['rank_score']<ranked[1]['rank_score']*1.24}
        rotation.setdefault('speed_trials',[]).append(trial)
    # Retain the best independently fitted timing, even if only tentative.
    # Do not pick a weaker alternative just because it matches the noise.
    eligible=[v for v in rotation.get('speed_trials',[]) if not v.get('ambiguous') and not v.get('rhythm_like') and v.get('period_s',0)>0 and not v.get('alias_of_nominal_rpm')]
    if not eligible:return
    qualified=[v for v in eligible if not v.get('tentative_fit')]
    choices=qualified or eligible
    by_nominal={}
    for v in choices:
        if v['rpm'] not in by_nominal or v.get('rank_score',v['score'])>by_nominal[v['rpm']].get('rank_score',by_nominal[v['rpm']]['score']):by_nominal[v['rpm']]=v
    order=sorted(by_nominal.values(),key=lambda v:v.get('rank_score',v['score']),reverse=True)
    best=order[0]
    if len(order)>1 and best.get('rank_score',best['score'])<1.24*order[1].get('rank_score',order[1]['score']):return
    n=len(best.get('click_times_s',[])); measured=best['measured_rpm']
    if n<4:return
    corroborated=any(v and not v.get('ambiguous') and abs(measured/v['measured_rpm']-1)<=.02 for v in (rotation.get('surface_rotation'),rotation.get('event_rotation')))
    # A sparse candidate is not a rotation finding without supporting timing.
    if best.get('tentative_fit') and not corroborated:return
    existing=rotation.get('click_matches') or []
    if existing:
        previous=max(existing,key=lambda v:v.get('rank_score',v.get('score',0)))
        if best.get('rank_score',best['score'])<=previous.get('rank_score',previous.get('score',0)):return
        if previous.get('rpm')!=best.get('rpm') and previous.get('rank_score',previous.get('score',0))>=best.get('rank_score',best['score'])/1.24:
            rotation['detail']+=' Competing cross-excerpt click fits make the result tentative.'
            rotation['certainty']='Tentative';return
    good=bool(not best.get('tentative_fit') and not best.get('rhythm_like') and n>=9 and best.get('fit_error_ms',999)<=16 and corroborated)
    name='33⅓' if abs(best['rpm']-100/3)<.2 else f"{best['rpm']:g}"
    rotation.update(result=f'Possible {name} RPM',certainty='Possible' if good else 'Tentative',nominal_rpm=best['rpm'],click_matches=[best],display_only_guess=not good,
                    detail=f'{n} actual clicks fit {measured:.2f} RPM. '+('The noise timing agrees; timing and onset checks cannot establish the medium by themselves.' if good else 'This timing-only candidate is tentative; musical rhythm or coincidences may imitate it.'))
    _finish_rpm_guess(rotation,{})


def _combine_rotation_evidence(rotation):
    """Preserve all measurements; prioritize qualified clicks, then bursts,
    then continuous texture. Agreement is not independent-source proof."""
    texture=rotation.get('surface_rotation') or {}; event=rotation.get('event_rotation') or {}
    nominal=rotation.get('nominal_rpm')
    fits=[v for v in rotation.get('click_matches',[]) if v.get('rpm')==nominal]
    fits=[v for v in fits if not v.get('rhythm_like')] or fits
    best=max(fits,key=lambda v:v.get('rank_score',v.get('score',0)),default=None)
    measures={k:v for k,v in [('clicks',best.get('measured_rpm') if best else None),('noise bursts',event.get('measured_rpm')),('surface noise',texture.get('measured_rpm'))] if v}
    agreements=[]; conflicts=[]; harmonics=[]
    for i,(k,v) in enumerate(measures.items()):
        for l,w in list(measures.items())[i+1:]:
            (agreements if abs(v/w-1)<=.02 else harmonics if harmonic_ratio(v,w) else conflicts).append([k,l])
    rotation['rotation_agreement']={'measurements':measures,'agreeing_pairs':agreements,'conflicting_pairs':conflicts,'harmonic_pairs':harmonics,'relative_weights':{'clicks':5,'noise bursts':1.5,'surface noise':1}}
    if best:
        if conflicts or harmonics or event.get('ambiguous'):
            rotation['certainty']='Tentative'
            rotation['detail']+=' Rotation methods disagree, have related harmonic alternatives or competing fits; treat the result as tentative.'
        elif agreements:rotation['detail']+=' The rotation methods agree within 2%; they measure the same recording and may reflect the same defect.'
        return
    if event and not event.get('ambiguous'):
        rotation.update(result=f"Possible rotation at {event['measured_rpm']:.1f} RPM (noise events)",certainty='Tentative',display_only_guess=True,detail='Similar measured noise bursts suggest this speed. '+('Continuous-noise autocorrelation agrees.' if agreements else 'No agreeing continuous-noise pattern; the result remains tentative.'))
    elif texture:
        rotation.update(result=f"About {texture['measured_rpm']:.1f} RPM (surface noise)",certainty='Tentative',nominal_rpm=None,detail=f"Recurring noise texture every {texture['period_s']:.3f} s in {texture['matched_sections']} of {texture['tested_sections']} excerpts; no distinct repeating clicks were confirmed.")
    if conflicts:rotation['certainty']='Tentative'


def _finish_rpm_guess(rotation,source):
    vinyl=any(s.get('source')=='Vinyl / Record' for s in source.get('supported_stages',[])) and not ((source.get('metrics') or {}).get('source_rank')=='Vinyl / Record' and (source.get('metrics') or {}).get('score_leader_only'))
    trials=rotation.get('speed_trials') or []
    if rotation.get('nominal_rpm') is None and vinyl and trials and not rotation.get('rotation_validation') and not (rotation.get('rotation_agreement') or {}).get('measurements'):
        # Prefer qualified trials; pool evidence across excerpts, do not assume
        # click phase continuity across unsampled gaps. Independent vinyl is
        # required before suggesting an RPM from these unaccepted fits.
        eligible=[t for t in trials if not t.get('tentative_fit') and not t.get('ambiguous') and not t.get('rhythm_like') and not t.get('alias_of_nominal_rpm') and t.get('candidate_count',0)<100 and abs(t.get('measured_rpm',0)/t['rpm']-1)<=.03]
        if not eligible:return
        totals={}
        for t in eligible:totals[t['rpm']]=totals.get(t['rpm'],0)+t.get('rank_score',t['score'])
        ranked=sorted(totals,key=totals.get,reverse=True);rpm=ranked[0]
        chosen=[t for t in eligible if t['rpm']==rpm]
        best=max(chosen,key=lambda t:t.get('rank_score',t['score']))
        name='33⅓' if abs(rpm-33.333)<.2 else f'{rpm:g}'
        rotation.update(result=f'Best guess: {name} RPM',certainty='Tentative',nominal_rpm=rpm,
                        display_only_guess=True,click_matches=chosen,
                        detail=(f'Other recording evidence supports vinyl. The strongest remaining click candidate fits {best["measured_rpm"]:.3f} RPM, '
                                f'nearest supported nominal interpretation {name} RPM. '
                                'The pattern is sparse or has competing matches; this is a best guess, not a unique RPM finding, and added no points to the origin score.'))
    rpm=rotation.get('nominal_rpm')
    fits=[v for v in rotation.get('click_matches',[]) if v['rpm']==rpm]
    fits=[v for v in fits if not v.get('rhythm_like')] or fits
    if not fits:return
    best=max(fits,key=lambda v:v.get('rank_score',v['score']))
    rotation.setdefault('metrics',{}).update(phase_group_count=len(best['phase_groups']),linked_pairs=best['linked_pairs'],
        missing_turns=best['missing_turns'],candidate_count=best['candidate_count'],measured_rpm=best['measured_rpm'],
        nominal_rpm=rpm,rpm_speed_error_percent=best['speed_error_percent'],rpm_correction_percent=best['correction_percent'],
        click_events=len(best['click_times_s']),fitted_rotation_period_s=best['period_s'],click_fit_error_ms=best['fit_error_ms'])


def _consolidate_electrical(windows):
    return power_assessment(windows)


def _consolidate_broadcast(windows):
    """TV only. FM certainty never promotes a TV observation."""
    findings=[]
    for name,label in [('625-line TV','PAL/SECAM-type TV interference'),('525-line TV','NTSC-type TV interference')]:
        reports=[w.get('broadcast',{}).get(name) for w in windows]
        strong=matching_cluster([r for r in reports if r and r.get('pass')],3.)
        weak=matching_cluster([r for r in reports if r and (r.get('pass') or r.get('tentative'))],3.)
        group=strong or weak
        if not group:continue
        level=2 if len(strong)>=2 or (len(windows)==1 and strong) else 1 if strong or len(weak)>=2 or len(windows)==1 else 0
        if not level:continue
        hz=float(np.median([r['freq'] for r in group])); snr=float(np.median([r['snr'] for r in group]))
        certainty='High' if level==2 and snr>=18 else 'Possible' if level==2 else 'Tentative'
        nominal=15625. if name=='625-line TV' else 15734.26
        relative=round(float(np.median([r['relative'] for r in group])),1) if all('relative' in r for r in group) else None
        if abs(hz-nominal)>4. or (relative is not None and relative < -85):certainty='Tentative'
        findings.append({'name':name,'label':label,'certainty':certainty,'frequency_hz':round(hz,3),'prominence_db':round(snr,1),'relative_db':relative,'matching_sections':len(group),'tested_sections':len(windows),'frequency_span_hz':round(max(r['freq'] for r in group)-min(r['freq'] for r in group),3)})
    if not findings:
        cutoff=max((w.get('cutoff') or 0) for w in windows)
        return verdict('No TV scan tone found' if cutoff>=15000 else 'TV frequencies unavailable','Not detected' if cutoff>=15000 else 'Not measurable','No consistent TV scan-frequency line was established.')
    findings.sort(key=lambda r:({'High':3,'Possible':2,'Tentative':1}[r['certainty']],r['prominence_db']),reverse=True)
    best=findings[0]
    return {**verdict(('Likely ' if best['certainty']=='High' else 'Possible ')+best['label'],best['certainty'],f"A recurring narrow TV-related line at {best['frequency_hz']:.2f} Hz in {best['matching_sections']}/{len(windows)} excerpts. It may be from nearby TV equipment."+(f" Relative spectral level: {best['relative_db']:.1f} dB/Hz; faint lines receive reduced origin weight." if best.get('relative_db') is not None else '')),'tv_findings':findings,'metrics':{'measured_hz':best['frequency_hz'],'prominence_db':best['prominence_db'],'relative_db':best.get('relative_db'),'matching_sections':best['matching_sections'],'frequency_span_hz':best['frequency_span_hz']}}


def _consolidate_fm_pilot(windows, original_rate):
    """Combine consistent standard detections; retain low-level traces separately."""
    if original_rate < 38470:
        return verdict('19 kHz unavailable','Not measurable',
            f'Original sample rate {original_rate:,} Hz gives a Nyquist limit of {original_rate/2:,.0f} Hz; the full 19 kHz search is unavailable.')
    reports=[w.get('broadcast',{}).get('FM stereo pilot') for w in windows]
    strong_all=[r for r in reports if r and r.get('pass')]
    usable=[r for r in reports if r and (r.get('pass') or r.get('tentative')) and r.get('persistent',True)]
    measured=matching_cluster(usable,3.)
    strong=[r for r in measured if r.get('pass')]
    weak=[r for r in measured if not r.get('pass')]
    if len(strong_all)>1 and len(strong)<2:
        return {**verdict('Conflicting pilot-like frequencies','Not detected','Separate excerpts contain different narrow lines; they are not averaged into a pilot.'),'metrics':{'candidate_frequencies_hz':[round(r['freq'],3) for r in strong_all],'sampled_sections':len(windows)}}
    if not strong and len(measured)<2:
        traces=[w.get('broadcast',{}).get('FM residual screen') for w in windows]
        traces=[r for r in traces if r]
        qualified=[r for r in traces if r.get('residual_qualified')]
        cluster=matching_cluster(qualified,3.)
        # A single well-measured excerpt may support a tentative residual,
        # but conflicting frequencies cannot establish one persistent signal.
        single_ok=bool(len(cluster)==1 and len(qualified)==1 and
            abs(cluster[0]['freq']-19000)<=4 and cluster[0]['matching_frames']>=max(6,math.ceil(.75*cluster[0]['frames'])))
        accepted=bool(cluster and (len(cluster)>=2 or single_ok or
            (len(windows)==1 and cluster[0]['matching_frames']>=3)))
        best=max(cluster if accepted else traces,key=lambda r:(r['residual_qualified'],r['level_dbfs'],r['snr']),default=None)
        if best and (accepted or not measured):
            freq=float(np.median([r['freq'] for r in cluster])) if accepted else best['freq']
            trace=bool(not accepted and abs(freq-19000)<=4 and (
                (best['level_dbfs']>=-145 and best['snr']>=18 and best['matching_frames']>=max(6,math.ceil(.75*best['frames']))) or
                (best['level_dbfs']>=-120 and best['snr']>=16 and best['isolation_db']>=3 and best['matching_frames']>=max(2,math.ceil(.75*best['frames'])))))
            tier='residual' if accepted else 'unqualified_trace'
            confidence=('Possible' if len(cluster)>=2 and abs(freq-19000)<=4 and best['level_dbfs']>=-120 and best['snr']>=18 else 'Tentative') if accepted else 'Tentative' if trace else 'Not detected'
            metrics={'measured_hz':round(freq,2),'nominal_hz':19000,'deviation_hz':round(freq-19000,2),
                'prominence_db':round(best['snr'],1),'residual_level_dbfs':round(best['level_dbfs'],1),
                'residual_isolation_db':round(best['isolation_db'],1),'residual_matching_frames':best['matching_frames'],
                'residual_tested_frames':best['frames'],'residual_matching_excerpts':len(cluster),
                'sampled_sections':len(windows),'residual_channel':best.get('channel',1),'pilot_tier':tier}
            detail=(f'{freq:,.2f} Hz at {best["level_dbfs"]:.1f} dBFS, {best["snr"]:.1f} dB prominence, '
                f'{best["matching_frames"]}/{best["frames"]} stable frames. ')
            detail+=('Isolated residual pilot candidate; not a speed reference.' if accepted else
                'Tentative pilot-like observation; isolation, level or persistence is insufficient for verified FM evidence. Codec or electronic residue remains plausible. No FM origin points.' if trace else 'Insufficient evidence for a stable pilot. No FM origin points.')
            return {'result':'Possible residual FM pilot' if accepted else 'Tentative pilot-like trace' if trace else 'No pilot found (unqualified trace)',
                'certainty':confidence,'detail':detail,'metrics':metrics}
        if not measured:
            return verdict('No pilot found','Not detected','Neither screen found a stable isolated 19 kHz line; receivers and encoders can remove the pilot.')
    obs=float(np.median([r['freq'] for r in measured])); deviation=obs-19000
    mean_snr=float(np.median([r['snr'] for r in measured])); relative=float(np.median([r['relative'] for r in measured]))
    repeated=len(measured)>=2 or (len(windows)==1 and bool(strong))
    near=abs(deviation)<=4
    # Strong and weak observations at the same frequency corroborate each
    # other. Absolute level is screened upstream; do not impose -90 dB again.
    reliable=bool(near and repeated and strong and mean_snr>=18)
    confidence='High' if reliable else 'Possible' if near and (repeated or strong) and mean_snr>=12 else 'Tentative'
    return {'result':'FM pilot likely' if reliable else 'Possible FM pilot','certainty':confidence,
        'detail':f'{obs:,.2f} Hz ({deviation:+.2f} Hz offset), {mean_snr:.1f} dB prominence, {relative:.1f} dB relative level. {len(strong)} strong and {len(weak)} weaker matching excerpts of {len(windows)}; '+('persistent near-standard line supports FM.' if near else 'shifted line requires independent speed corroboration.'),
        'metrics':{'measured_hz':round(obs,3),'nominal_hz':19000,'deviation_hz':round(deviation,3),
            'prominence_db':round(mean_snr,1),'relative_db':round(relative,1),'strong_sections':len(strong),
            'possible_sections':len(weak),'sampled_sections':len(windows)}}


def _consolidate_phase(windows, channels):
    if channels == 1:
        return stereo_phase(np.empty((0,2)),channels=1)
    valid=[w['phase'] for w in windows if w.get('phase') and w['phase'].get('metrics')]
    if not valid:
        return verdict('Cannot assess phase','Not measurable','Not enough correlated channel content to estimate a timing relationship.')
    # A multi-section conclusion must not hide inconsistent channel structure.
    names=[x['result'] for x in valid]
    best=max(set(names),key=lambda n:(names.count(n),-names.index(n)))
    typical=next(x for x in valid if x['result']==best)
    valid_corr=[x['metrics']['zero_corr'] for x in valid if x['metrics']['zero_corr'] is not None]
    r=float(np.median(valid_corr)) if valid_corr else None
    delay=float(np.median([v['metrics']['delay_ms'] for v in valid]))
    conflict=len(set(names))>1
    detail=(f'Measured {len(valid)} excerpt(s); median zero-lag stereo correlation '
            f'{r:+.3f} and median strongest short interchannel lag {delay:+.3f} ms. '
            f'Most common channel classification: {best}. ' +
            ('Channel behaviour changes between excerpts; see the separate peak/delay plot. ' if conflict else '')+
            typical['detail'])
    return {'result':best if not conflict else f'{best} (varies)',
            'certainty':'Tentative' if conflict else typical['certainty'],
            'detail':detail,'metrics':{**typical['metrics'],'sampled_sections':len(valid),
                                      'median_zero_corr':round(r,4) if r is not None else None,
                                      'median_delay_ms':round(delay,4), 'band_correlation_excerpts':[v['metrics'].get('band_corr') or {} for v in valid]}}


def _consolidate_tuning(windows):
    known=[w['tuning'] for w in windows if w.get('tuning',{}).get('metrics',{}).get('deviation_cents') is not None]
    if not known:
        return verdict('No coherent tuning clue','Not measurable',
            'The analyzer could not find a repeatable semitone-grid offset across enough pitched spectral peaks. Percussion and noise do not establish tuning.')
    measurements=[r['metrics']['deviation_cents'] for r in known]
    if max(measurements)-min(measurements)>18:
        return verdict('Tuning varies across excerpts','Unclear',
            'Pitched-note estimates disagree by more than 18 cents between excerpts; a uniform speed change is not supported.')
    best=max(known,key=lambda r:r['metrics']['votes'])
    return {**best,'detail':f'{len(known)} sampled excerpt(s) supported a comparable tuning pattern. '+best['detail']}


def _consolidate_wow(windows):
    measured=[w['wow'] for w in windows if w.get('wow')]
    if not measured:
        return verdict('No trackable reference','Not measurable',
            'Neither a technical reference nor multiple coherent musical partials could be tracked reliably.')
    # An apparent change of multiple semitones in a nominal electrical/TV
    # reference generally indicates an incorrect tone lock or musical masking,
    # not measurable gentle wow. Do not promote it to a mechanical finding.
    plausible=[w for w in measured if 0 <= float(w.get('rms_cents',999)) <= 35.0
               and 0 <= float(w.get('modulation_amplitude_cents',999)) <= 60.0]
    if not plausible:
        best=min(measured,key=lambda w:float(w.get('rms_cents',999)))
        rms=float(best.get('rms_cents',0))
        return {'result':'Reference pitch track unreliable',
                'certainty':'Not measurable',
                'detail':(f'A candidate reference tone varied by {rms:.1f} cents RMS '
                          'and could not be followed reliably. Such a large deviation may '
                          'mean the tracker followed musical sound or the wrong harmonic; '
                          'it is not accepted as evidence of tape/record speed wobble.'),
                'metrics':{'rejected_rms_cents':round(rms,2),
                           'candidate_tone_hz':best.get('tone_hz'),
                           'sampled_sections':len(measured)}}
    measured=plausible
    technical=[w for w in measured if w.get('reference_type')!='musical_harmonics']
    if technical:measured=technical
    periodic=[w for w in measured if w['result'] in ('Periodic wow','Possible flutter','Tentative musical pitch wobble')]
    if periodic:
        best=max(periodic,key=lambda w:w['prominence_db'])
    else:
        best=max(measured,key=lambda w:w['rms_cents'])
    info={k:v for k,v in best.items() if k not in ('curve_seconds','curve_cents','mod_freq_hz','mod_power_db')}
    info['metrics']={k:best[k] for k in ('rms_cents','rate_hz','modulation_amplitude_cents',
                                         'prominence_db','tone_hz','nominal_hz','slow_rms_cents','fast_rms_cents','slow_peak_hz','fast_peak_hz','slow_prominence_db','fast_prominence_db','valid_fast_band_hz','reference_type','musical_partials_hz','musical_partial_count','independent_pitch_pair','track_duration_s','track_start_s','pitch_pair_correlation') if k in best}
    info['detail']=(f'{len(measured)} of {len(windows)} sampled excerpts provided usable reference-tone tracks. '+info['detail'])
    return info

def _consolidate_ndr(windows):
    """Clearly distinguish an observed spectral notch from attribution to NDR.

    An NDR-style notch is a *frequency response* finding, not proof that NDR
    broadcast the song. Strong repeatability may justify strong confidence in
    the measured notch while its historical provenance remains unverified.
    """
    entries = [w.get('ndr') for w in windows]
    available = [r for r in entries if r and r.get('freq') is not None]
    # Require the same trough across excerpts, not unrelated minima. A
    # short recording can qualify only from a strong, internally repeated dip.
    candidates = [r for r in available if r.get('possible')]
    possible = max(([q for q in candidates if 0<=q['freq']-r['freq']<=90]
                    for r in candidates), key=lambda group:(len(group),sum(q['depth_db'] for q in group)), default=[])
    required = max(2, math.ceil(len(entries)*.5))
    if len(entries)==1:
        possible = [r for r in possible if r.get('supported') and r.get('frames',0)>=3 and r.get('occurrence',0)>=.9]
    elif len(possible)<required:
        possible=[]
    strong = [r for r in possible if r.get('supported')]
    if not strong and not possible:
        best = max(available, key=lambda r: r.get('depth_db', 0.), default=None)
        if best:
            return {
                'result': 'No confirmed persistent 10 kHz dip',
                'certainty': 'Not detected',
                'detail': (f'The strongest candidate around {best["freq"]:,.0f} Hz '
                           f'was {best["depth_db"]:.2f} dB deep, but did not meet '
                           'the required two-sided depth, persistence and cross-excerpt agreement tests. '
                           'A smooth high-frequency roll-off is not a notch.'),
                'metrics': {'notch_candidate_hz': best['freq'],
                            'notch_depth_db': best['depth_db'],
                            'notch_sections': 0,
                            'notch_bilateral_db': best.get('bilateral_db'),
                            'notch_occurrence_percent': round(100*best.get('occurrence',0),1),
                            'notch_control_advantage_db': round(best['depth_db']-best.get('control95',best['depth_db']),2),
                            'notch_tested_sections': len(entries)},
            }
        return verdict('10 kHz region unavailable', 'Not measurable',
            'The file lacks enough upper-frequency content for a meaningful two-sided notch measurement.')

    centers = np.array([r['freq'] for r in possible], dtype=float)
    depths = np.array([r['depth_db'] for r in possible], dtype=float)
    median_center = float(np.median(centers))
    best = max(possible, key=lambda r: r['depth_db'])
    spread = float(np.ptp(centers)) if len(centers) > 1 else 0.0
    confirmed = len(strong) >= 2 and len(possible) >= 2
    certainty = 'High' if confirmed else 'Possible' if strong else 'Tentative'
    return {
        'result': 'Persistent 10 kHz dip detected (NDR-compatible)',
        'certainty': certainty,
        'detail': (f'A repeated dip near {median_center:,.0f} Hz measures '
                   f'{float(np.median(depths)):.2f} dB below nearby frequencies '
                   f'(strongest: {best["depth_db"]:.2f} dB). '
                   f'Detected in {len(possible)} of {len(entries)} sampled sections '
                   f'({len(strong)} high-strength). The measured centres vary '
                   f'by {spread:.0f} Hz. This is an observable filter notch, not '
                   'proof the recording was broadcast on NDR.'),
        'metrics': {'notch_median_hz': round(median_center, 2),
                    'notch_depth_db': round(float(best['depth_db']), 2),
                    'notch_sections': len(possible),
                    'notch_tested_sections': len(entries),
                    'notch_occurrence_percent': round(float(best['occurrence'])*100, 1),
                    'notch_bilateral_db': best.get('bilateral_db'),
                    'notch_control_advantage_db': round(best['depth_db']-best.get('control95',best['depth_db']),2)},
    }

def _stereo_format(windows, channels):
    if channels == 1:
        return verdict("Mono", "High", "The uploaded audio has one channel; the original studio may differ.")
    values = [w["stereo_corr"] for w in windows if w.get("stereo_corr") is not None]
    if not values:
        return verdict("Cannot assess", "Not measurable", "Low channel levels prevent stereo measurement.")
    corr=float(np.median(values))
    if corr >= .998:
        result=verdict("Dual mono / near-mono", "High", "Two channels are nearly identical.")
    else:
        result=verdict("Stereo", "High", "The uploaded channels differ measurably.")
    result['metrics']={'median_correlation':round(corr,5),'tested_sections':len(values)}
    return result

def _dropout_details(audio):
    """Measure brief near-silent interruptions (50 ms bins)."""
    block = int(SAMPLE_RATE * .05)
    n = len(audio) // block
    if n < 100:
        return {'tested':0,'events':[]}
    frames = audio[:n * block].reshape(n, block, 2)
    rms = np.sqrt(np.mean(frames * frames, axis=(1, 2)))
    typical = ndimage.median_filter(rms, size=41, mode="reflect")
    quiet = (rms < typical * .10) & (typical > .003)
    labels, count = ndimage.label(quiet)
    found = []
    for idx in range(1, count + 1):
        points = np.flatnonzero(labels == idx)
        if not 2 <= len(points) <= 12:
            continue
        first, last = int(points[0]), int(points[-1])
        if first < 2 or last + 3 >= n:
            continue
        if rms[first-2:first].mean() > typical[first] * .55 and \
           rms[last+1:last+3].mean() > typical[last] * .55:
            depth=20*np.log10(max(float(np.median(typical[points])),1e-12)/max(float(np.median(rms[points])),1e-12))
            found.append({'start':round(first*.05,3),'end':round((last+1)*.05,3),'loss_db':round(float(depth),1),'floor_dbfs':round(20*np.log10(max(float(np.median(rms[points])),1e-12)),1)})
    return {'tested':n,'events':found}


def _dropout_candidates(audio):
    return len(_dropout_details(audio)['events'])


def _pilot_variation_hz(audio):
    """Estimate frequency scatter of a strong 19 kHz tone, without diagnosing tape speed."""
    mono = np.mean(audio, axis=1, dtype=np.float64)
    n = int(SAMPLE_RATE * 2)
    if len(mono) < n * 5:
        return None
    freqs = np.fft.rfftfreq(n, d=1/SAMPLE_RATE)
    band = (freqs >= 18960) & (freqs <= 19040)
    positions = np.where(band)[0]
    estimates = []
    for start in range(0, len(mono) - n + 1, n):
        chunk = mono[start:start+n]
        fft = np.abs(np.fft.rfft(chunk * np.hanning(n)))
        j = positions[np.argmax(fft[band])]
        surrounding = np.concatenate((fft[max(0,j-30):max(0,j-9)], fft[j+10:j+31]))
        if len(surrounding) < 15 or fft[j] < max(float(np.median(surrounding)) * 10, 1e-8):
            continue
        # Parabolic refinement of peak location.
        if 1 <= j < len(fft)-1:
            y = np.log(np.maximum(fft[j-1:j+2], 1e-15))
            denom = y[0] - 2*y[1] + y[2]
            correction = .5 * (y[0] - y[2]) / denom if abs(denom) > 1e-12 else 0.0
            correction = float(np.clip(correction, -.5, .5))
        else:
            correction = 0.0
        estimates.append((j + correction) * SAMPLE_RATE / n)
    if len(estimates) < 6:
        return None
    values = np.asarray(estimates)
    return float(np.median(np.abs(values - np.median(values))) * 1.4826)


def _bandwidth_window(audio, original_rate):
    """Measure a moving filter edge, broadband reach and residual upper-band energy.

    250 Hz median bins suppress isolated pilots/scan tones. A filter must have
    usable lower-side energy, a local steep decline, and a sustained upper shelf.
    The raw reach and estimated edge are separate: a tape noise bed above a radio
    cutoff is not the same as surviving programme bandwidth.
    """
    ceiling=min(20000., original_rate/2.)
    if ceiling<3500: return None
    measures=[]
    for ch in range(1 if audio.shape[1]==2 and np.array_equal(audio[:,0],audio[:,1]) else audio.shape[1]):
        data=audio[:,ch].astype(np.float64)
        if float(np.mean(data**2))<1e-12: continue
        f,power=signal.welch(data,fs=SAMPLE_RATE,nperseg=8192,noverlap=4096,scaling='density',average='median')
        bins=np.arange(0,ceiling+250,250.)
        hz=[]; energy=[]
        for left,right in zip(bins[:-1],bins[1:]):
            if right>ceiling: continue
            inside=(f>=left)&(f<right)
            if np.count_nonzero(inside)<8: continue
            hz.append((left+right)/2); energy.append(float(np.median(power[inside])))
        if len(hz)<14: continue
        hz=np.asarray(hz); log=10*np.log10(np.maximum(energy,1e-23))
        refband=log[(hz>=500)&(hz<3000)]
        if len(refband)<6 or np.max(refband)<-120: continue
        rel=log-float(np.percentile(refband,75))
        active=(hz>=1500)&(rel>-47)
        if not np.any(active): continue
        reach=float(hz[active][-1]+125)/1000
        def median(lo,hi):
            v=rel[(hz>=lo)&(hz<hi)]
            return float(np.median(v)) if len(v)>=2 else None
        def edge_candidates(lo,hi,min_drop, all_edges=False):
            out=[]
            for edge in np.arange(lo,hi+1,250.):
                if edge+1500>ceiling: continue
                before=median(edge-1250,edge-250)
                after=median(edge+250,edge+1250)
                if before is None or after is None or before-after<min_drop or after>-23: continue
                # A quiet but measurable treble shelf can precede a real FM
                # filter. Relax the level gate only for a large, localized
                # step, not for an ordinary gradual rolloff or numerical floor.
                if before<-40:
                    left=median(edge-500,edge); right=median(edge,edge+500)
                    if not ((lo>=11500 or all_edges) and before>=-55 and before+float(np.percentile(refband,75))>=-125
                            and before-after>=35 and left is not None and right is not None and left-right>=20):
                        continue
                tail=rel[(hz>=edge+1000)&(hz<ceiling)]
                if len(tail)<3: continue
                # A notch with recovered broad content above it is not a cutoff.
                if not all_edges and np.percentile(tail,80)>max(-26,before-16): continue
                local_left=median(edge-500,edge); local_right=median(edge,edge+500)
                local=(local_left-local_right) if local_left is not None and local_right is not None else 0
                score=min(before-after,45)+max(0,local)*1.2+before*1.5
                out.append((score,edge,before-after,before,after))
            return sorted(out,reverse=True) if all_edges else max(out,key=lambda v:v[0]) if out else None
        fm=edge_candidates(13000,17500,18)
        extended=edge_candidates(11500,int(min(19500,ceiling-1500)),18)
        steps=edge_candidates(2000,int(min(18500,ceiling-1500)),18,all_edges=True)
        unique_steps=[]
        for step in steps:
            if not any(abs(step[1]-v[1])<1000 for v in unique_steps):unique_steps.append(step)
        filter_steps=[{"edge_khz":round(v[1]/1000,2),"drop_db":round(v[2],1)} for v in unique_steps[:5]]
        # Inspect a possible inner shoulder using bins wholly below the
        # outer edge, so the outer stopband cannot manufacture a second step.
        # Diagnostic only: programme spectra and codecs can mimic it.
        inner=[]
        if fm and 15500<=fm[1]<=17500:
            for e in np.arange(14000,min(15500,fm[1]-1000)+1,250.):
                lo=median(e-500,e); hi=median(e,e+500)
                if lo is not None and hi is not None and lo>=-55 and lo-hi>=6:
                    inner.append({'edge_khz':round(e/1000,2),'local_drop_db':round(lo-hi,1),'residual_relative_db':round(hi,1)})
        inner_shoulder=max(inner,key=lambda v:v['local_drop_db'],default=None)
        am=edge_candidates(2000,10500,15)
        # Require adequate data above the candidate; AM may be screened even
        # with a low sample rate, but a Nyquist-imposed edge never qualifies.
        if fm and am:
            if fm[0]>=am[0]: am=None
            else: fm=None
        chosen=fm or am
        end=float(chosen[1])/1000 if chosen else reach
        hi=median(18000,min(20000,ceiling))
        lo=median(11500,14500)
        high_broad=bool(hi is not None and hi>-36 and (lo is None or hi>=lo-18))
        # Examine the guard band just above ordinary FM programme audio as
        # well as the existing 18–20 kHz band. Medians ignore isolated tones.
        guard_hi=median(16500,min(18000,ceiling)) if ceiling>=17500 else None
        guard_broad=bool(guard_hi is not None and guard_hi>-36 and (lo is None or guard_hi>=lo-18))
        # Use one spectrogram for both noise-bed checks; do not count a weak,
        # flat, uncorrelated residual noise shelf as programme content.
        upper_noise=False; upper_flat=None; upper_spread=None; upper_corr=None
        upper_stationary=False; guard_stationary=False
        guard_noise=False
        if (high_broad and ceiling>=19500) or guard_broad:
            ff,tt,pp=signal.spectrogram(data,fs=SAMPLE_RATE,nperseg=4096,noverlap=0,scaling='density')
            mb=pp[(ff>=500)&(ff<3000)]
            def noise_metrics(low,high,level):
                hb=pp[(ff>=low)&(ff<min(high,ceiling))]
                if not hb.size or not mb.size:return False,None,None,None,False
                flat=float(np.median(np.exp(np.mean(np.log(hb+1e-30),axis=0))/(np.mean(hb,axis=0)+1e-30)))
                hv=10*np.log10(np.mean(hb,axis=0)+1e-30); mv=10*np.log10(np.mean(mb,axis=0)+1e-30)
                spread=float(np.percentile(hv,75)-np.percentile(hv,25))
                corr=float(np.corrcoef(hv,mv)[0,1]) if np.std(hv)>1e-6 and np.std(mv)>1e-6 else 0.
                # A steady structured interference shelf may have low spectral
                # flatness (e.g. a pilot or receiver leakage). Do not call it
                # programme audio solely because it is non-flat. Require a
                # changing mid-band and a much more stable upper band.
                mid_spread=float(np.percentile(mv,75)-np.percentile(mv,25))
                stationary=bool(level<=-18 and spread<=1.0 and abs(corr)<=.25 and mid_spread>=3.)
                return bool(level<=-15 and flat>=.42 and spread<=3.0 and abs(corr)<=.25),flat,spread,corr,stationary
            if high_broad and ceiling>=19500:
                upper_noise,upper_flat,upper_spread,upper_corr,upper_stationary=noise_metrics(18000,20000,hi)
                if upper_noise:high_broad=False
            if guard_broad:
                guard_noise,_,_,_,guard_stationary=noise_metrics(16500,18000,guard_hi)
                if guard_noise:guard_broad=False
        # A broad upper-band shelf, not a single spectral line, can exclude
        # ordinary AM. Compare with midrange and require a substantial level.
        am_hi=median(12000,min(14500,ceiling)) if ceiling>=13500 else None
        am_lo=median(8000,11000)
        above_12=bool(am_hi is not None and am_hi>-36 and (am_lo is None or am_hi>=am_lo-18))
        # Smooth spectral decay is distinct from mere limited spectral reach.
        # Broad 1 kHz medians reduce sensitivity to notes and narrow lines.
        centers=[]; levels=[]
        for k in range(3000,int(min(18000,ceiling))-999,1000):
            v=median(k,k+1000)
            if v is not None:
                centers.append((k+500)/1000);levels.append(v)
        slope=None; residual=None; gradual=False
        if len(levels)>=6:
            slope,intercept=np.polyfit(centers,levels,1)
            residual=float(np.median(np.abs(np.asarray(levels)-(slope*np.asarray(centers)+intercept))))
            gradual=bool(not chosen and not high_broad and slope<=-1.0 and levels[0]-levels[-1]>=12 and residual<=5 and np.max(np.abs(np.diff(levels)))<=12)
        # Compare bands entirely below the measured edge, not the codec stopband.
        top=min(7500.,end*1000*.80,ceiling-250)
        mid=median(500,1250); pre=median(max(1800.,top*.68),top) if top>=3000 else None
        pre_decay=mid-pre if mid is not None and pre is not None else None
        # Narrow pilot lines have negligible effect on the band medians.
        if fm and high_broad: fm=None; end=reach
        before=median(12500,14750); after=median(16000,18000)
        fixed_drop=before-after if before is not None and after is not None else None
        measures.append({'range_khz':round(min(end,ceiling/1000),2),'raw_reach_khz':round(reach,2),
                         'sharp_fm':bool(fm),'sharp_am':bool(am),
                         'fm_edge_khz':round(float(fm[1])/1000,2) if fm else None,'am_edge_khz':round(float(am[1])/1000,2) if am else None,
                         'fm_edge_drop_db':round(fm[2],1) if fm else None,'am_edge_drop_db':round(am[2],1) if am else None,
                         'upper_band_db_relative':round(hi,1) if hi is not None else None,'broad_high_content':high_broad,
                         'broad_above_fm':guard_broad,'above_fm_db_relative':round(guard_hi,1) if guard_hi is not None else None,'above_fm_noise_like':guard_noise,'above_fm_stationary':guard_stationary,
                         'filter_steps':filter_steps,'inner_fm_shoulder':inner_shoulder,'extended_edge_khz':round(extended[1]/1000,2) if extended else None,'extended_edge_drop_db':round(extended[2],1) if extended else None,'upper_noise_like':upper_noise,'upper_stationary':upper_stationary,'upper_flatness':round(upper_flat,3) if upper_flat is not None else None,'upper_variation_db':round(upper_spread,2) if upper_spread is not None else None,'upper_mid_correlation':round(upper_corr,3) if upper_corr is not None else None,
                         'drop_db':round(fixed_drop,1) if fixed_drop is not None else None,
                         'broad_above_12':above_12,'above_12_db_relative':round(am_hi,1) if am_hi is not None else None,
                         'pre_edge_decay_db':round(pre_decay,2) if pre_decay is not None else None,'gradual_rolloff':gradual,'rolloff_slope_db_per_khz':round(float(slope),2) if slope is not None else None,
                         'rolloff_residual_db':round(residual,2) if residual is not None else None})
    if not measures: return None
    # Wider of two channels prevents a narrow channel disguising wide audio.
    best=max(measures,key=lambda v:(v['broad_high_content'],v['broad_above_12'],v['range_khz']))
    # Do not alter the existing AM/edge/channel selection for this extra FM test.
    if not best['broad_above_fm']:
        guard=max((v for v in measures if v['broad_above_fm']),key=lambda v:v['above_fm_db_relative'],default=None)
        if guard:
            best.update({k:guard[k] for k in ('broad_above_fm','above_fm_db_relative','above_fm_noise_like','above_fm_stationary')})
    best['upper_band_character']=upper_band_character(audio,original_rate)
    if best.get('fm_edge_khz') is not None:
        best.update(spectral_edge_stability(audio,original_rate,best['fm_edge_khz']))
    return best


def _bandwidth_verdict(windows, metadata, broadcast):
    features=[w['bandwidth_feature'] for w in windows if w.get('bandwidth_feature')]
    if not features: return verdict('No range evidence','Not measurable','Not enough usable sound to measure a filter or spectral range.')
    limit=metadata['input_rate']/2000
    n=len(features); cutoff=float(np.median([w['range_khz'] for w in features])); required=max(1,math.ceil(n*.5))
    def med(key):
        x=[w[key] for w in features if w.get(key) is not None]
        return round(float(np.median(x)),2) if x else None
    def consensus(kind):
        edges=[{'freq':w[kind+'_edge_khz'],'drop':w.get(kind+'_edge_drop_db')} for w in features if w.get(kind+'_edge_khz') is not None]
        if not edges: return None,0,None
        group=matching_cluster(edges,.75)
        center=float(np.median([r['freq'] for r in group])); drops=[r['drop'] for r in group if r['drop'] is not None]
        return round(center,2),len(group),round(float(np.median(drops)),1) if drops else None
    fm_edge,fm_count,fm_depth=consensus('fm'); am_edge,am_count,am_depth=consensus('am')
    high_count=sum(bool(w.get('broad_high_content')) for w in features)
    sharp=fm_count>=required and high_count<required
    am_sharp=am_count>=required
    if sharp: cutoff=fm_edge
    elif am_sharp: cutoff=am_edge
    bitrate=metadata.get('file_history',{}).get('facts',{}).get('bitrate_kbps')
    mp3_compressed=(metadata['codec']=='mp3' and bitrate is not None and bitrate<=160)
    fm_present=('pilot' in broadcast.get('result','').lower() and broadcast.get('certainty') in ('High','Possible','Tentative'))
    metrics={'estimated_cutoff_khz':round(cutoff,2),'nyquist_khz':round(limit,2),
             'sharp_sections':fm_count,'tested_sections':n,'median_15khz_drop_db':med('drop_db'),
             'codec_bitrate_kbps':bitrate,'fm_edge_khz':fm_edge,'fm_edge_drop_db':fm_depth,
             'am_edge_khz':am_edge,'am_edge_drop_db':am_depth,'am_sharp_sections':am_count,
             'broad_high_sections':high_count,'upper_band_db_relative':med('upper_band_db_relative'),
             'broad_above_fm_sections':sum(bool(w.get('broad_above_fm')) for w in features),
             'above_fm_db_relative':med('above_fm_db_relative'),
             'above_fm_noise_like_sections':sum(bool(w.get('above_fm_noise_like')) for w in features),
             'upper_noise_like_sections':sum(bool(w.get('upper_noise_like')) for w in features),
             'upper_stationary_sections':sum(bool(w.get('upper_stationary') and w.get('broad_high_content')) for w in features),
             'above_fm_stationary_sections':sum(bool(w.get('above_fm_stationary') and w.get('broad_above_fm')) for w in features),
             'upper_flatness':med('upper_flatness'),'upper_variation_db':med('upper_variation_db'),'upper_mid_correlation':med('upper_mid_correlation'),
             'broad_above_12_sections':sum(bool(w.get('broad_above_12')) for w in features),
             'above_12_db_relative':med('above_12_db_relative'),
             'gradual_rolloff_sections':sum(bool(w.get('gradual_rolloff')) for w in features),
             'rolloff_slope_db_per_khz':med('rolloff_slope_db_per_khz'),'rolloff_residual_db':med('rolloff_residual_db'),
             'raw_reach_khz':med('raw_reach_khz'),'excerpt_measurements':features,
             'response_kind':'FM-band steep edge' if sharp else 'AM-band steep edge' if am_sharp else 'Spectral reach only',
             'frequency_scan_ceiling_khz':round(min(20000.,metadata['input_rate']/2)/1000,2),
             'sample_rate_limited':bool(limit<18 and cutoff>=limit-1.2),'stored_codec':metadata.get('codec')}
    shoulders=[v['inner_fm_shoulder'] for v in features if v.get('inner_fm_shoulder')]
    cluster=matching_cluster([{'freq':v['edge_khz'],**v} for v in shoulders],.5)
    if len(cluster)>=max(2,math.ceil(n*2/3)):
        metrics['inner_fm_shoulder']={'edge_khz':round(float(np.median([v['edge_khz'] for v in cluster])),2),
            'local_drop_db':round(float(np.median([v['local_drop_db'] for v in cluster])),1),
            'residual_relative_db':round(float(np.median([v['residual_relative_db'] for v in cluster])),1),
            'matching_sections':len(cluster),'tested_sections':n}
    metrics.update(metadata.get("encoder_filter") or {})
    metrics["codec_fingerprint"]=compare_codec(metrics, metadata)
    def result(label,certainty,detail):
        r=verdict(label,certainty,detail); r['metrics']=metrics; return r
    if limit<18 and cutoff>=limit-1.2:
        return result(f'Sample rate limits audio to ~{limit:g} kHz','High','The file sampling rate imposes this ceiling; it cannot establish a broadcast filter.')
    if sharp:
        label='Codec-compatible cutoff' if metrics['codec_fingerprint'].get('sfb21_aligned') or metrics['codec_fingerprint'].get('adaptive_codec_candidate') else 'Sharp cutoff'
        return result(f'{label} (~{cutoff:g} kHz)','Possible',f'An adaptive edge at {cutoff:g} kHz appears in {fm_count}/{n} excerpts, with a median local drop of {metrics["fm_edge_drop_db"]:.1f} dB. Broadcast or later digital filtering is possible.')
    if am_sharp or cutoff<=10.5:
        text=f'Audio is restricted near {cutoff:g} kHz.'
        if am_sharp: text+=f' A consistent steep edge was measured in {am_count}/{n} excerpts.'
        return result(f'Narrow range (~{cutoff:g} kHz)','Possible',text+' AM reception, tape, voice-band filters or compression may explain it.')
    if cutoff<=16.5: return result(f'Limited highs (~{cutoff:g} kHz)','Possible','High-frequency energy is weak; tape, radio or digital filtering may contribute.')
    if cutoff>=18: return result(f'Wide range (~{cutoff:g} kHz)','High','Broad upper-band energy or residual noise was measured. Strong broad energy above the FM range weighs against ordinary FM programme audio.')
    return result(f'Audio reaches ~{cutoff:g} kHz','High','Audio or noise energy extends beyond the usual FM audio band; no persistent broadcast-like edge was confirmed.')


def _source_guess(rotation, surface, broadcast, ndr, dropout, bandwidth, meta, stereo=None):
    """Rank source *clues*, not original-provenance probabilities.

    A digital file may contain a record, tape or broadcast transfer. AM radio
    has no equivalent of the FM 19 kHz pilot; its guess is necessarily weak.
    """
    labels = ('Vinyl / Record', 'Cassette / Tape', 'FM radio', 'AM radio', 'Digital source')
    scores = {name: 0.25 for name in labels}
    added = {name: 0.0 for name in labels}
    facts = []

    def add(label, points, fact):
        added[label] += points
        scores[label] += points
        facts.append(fact)

    sr = str(surface.get('result', '')).lower()
    rot = str(rotation.get('result', ''))
    br = str(broadcast.get('result', ''))
    bw = str(bandwidth.get('result', ''))
    disc_weight = {'High': 6.5, 'Strong': 6.5, 'Possible': 3.7, 'Tentative': 1.7}
    if 'crackle' in sr and surface.get('certainty') in disc_weight:
        add('Vinyl / Record', disc_weight[surface['certainty']],
            'Sharp, irregular pops and crackle appear between musical sounds: a record-transfer clue.')
    if 'rpm' in rot.lower() and rotation.get('certainty') in disc_weight:
        strength = {'High': 5.5, 'Strong': 5.5, 'Possible': 3.0, 'Tentative': 1.2}
        rpm_match = re.search(r'(33[\u2153]|45|78)\s*RPM', rot, re.I)
        rpm_label = rpm_match.group(0) if rpm_match else 'record speed'
        add('Vinyl / Record', strength[rotation['certainty']],
            f'Sharp clicks repeat at about {rpm_label} timing; percussion can imitate this.')
    if 'FM radio pilot' in br and broadcast.get('certainty') in disc_weight:
        weight = {'High': 7.5, 'Strong': 7.5, 'Possible': 5.0, 'Tentative': 2.5}
        add('FM radio', weight[broadcast['certainty']],
            'A narrow 19 kHz pilot tone fits a stereo FM broadcast.')
    if any(k in br for k in ('NTSC', 'PAL', 'SECAM')):
        facts.append('A TV scanning tone was found. It may be from recording or later copying, not necessarily radio.')
    if ndr.get('certainty') in ('High', 'Strong', 'Possible', 'Tentative'):
        add('FM radio', 0.6,
            'A dip near 10 kHz resembles an old NDR radio-transfer clue, but is not unique to radio.')

    m = re.search(r'(\d+)', str(dropout.get('result', '')))
    drops = int(m.group(1)) if m else 0
    if drops >= 2:
        add('Cassette / Tape', min(3.6, 1.0 + 0.32*drops),
            f'{drops} brief dropouts could point to damaged tape; digital glitches are another possibility.')

    if 'FM-like cutoff' in bw:
        add('FM radio', 1.7,
            'High frequencies stop near 15 kHz, which fits FM broadcasting but can also be compression.')
    elif 'Sharp cutoff' in bw:
        facts.append('A sharp high-frequency cutoff could be FM transmission or digital filtering.')
    elif 'Limited highs' in bw:
        facts.append('Weak high frequencies can result from tape, radio or digital filtering.')
    elif 'MP3-like cutoff' in bw:
        facts.append('The high-frequency limit may come from MP3 encoding; MP3 alone does not identify the original source.')
    elif 'Wide range' in bw:
        facts.append('Wide frequency range was measured; record hiss can extend high too.')

    # AM mono broadcasts usually have restricted bandwidth, but similar
    # cutoffs occur with old tape, telephone and low-bitrate compression.
    # Never use the current MP3 codec as evidence of an *original* digital source.
    narrow = re.search(r'Narrow range \(\s*~([0-9.]+) kHz\)', bw)
    cutoff = float(narrow.group(1)) if narrow else None
    channels = meta.get('channels')
    stereo_name = str((stereo or {}).get('result', '')).lower()
    mono = channels == 1 or stereo_name in ('mono', 'dual mono / near-mono')
    bitrate = (meta.get('file_history') or {}).get('facts', {}).get('bitrate_kbps')
    low_bitrate = meta.get('codec') in ('mp3', 'aac', 'opus') and isinstance(bitrate, (int,float)) and bitrate <= 112
    input_rate = meta.get('input_rate')
    sample_limited = not isinstance(input_rate, (int,float)) or input_rate < 22050
    if cutoff is not None and cutoff <= 9.0 and not sample_limited:
        if low_bitrate:
            facts.append('The narrow audio range could come from low-bitrate encoding, so AM radio is not a firm guess.')
        elif mono:
            add('AM radio', 2.4 if cutoff <= 7.5 else 1.6,
                f'Audio fades above about {cutoff:g} kHz and is mono, as AM broadcasts often are. Old tape and filters can sound similar.')
        else:
            facts.append(f'Audio cuts off near {cutoff:g} kHz; AM is possible, but no mono/broadcast clue supports it.')

    # A clean wide-band file with no identifiable analog/broadcast artifacts
    # supports a *possible* digital source, not proof it was digitally recorded.
    if max(added.values()) < 1.0 and 'Wide range' in bw and drops == 0:
        add('Digital source', 1.4,
            'The sound reaches high frequencies and no distinctive disc, tape or radio artifact stood out. Even clean analog transfers can do this too.')

    if max(added.values()) <= 0.0:
        # A source *guess* is requested even when evidence is uninformative.
        # Never present this default as a positive digital detection or attach
        # a made-up probability: the source of clean analog transfers is often
        # unknowable from this file alone.
        facts.append('No characteristic record pops, tape dropouts, or FM pilot provided a usable source match.')
        facts.append('Digital is the default low-confidence guess only; a clean record or tape copy could look identical.')
        return {'result': 'Best guess: Digital source', 'certainty': 'Tentative',
                'detail': 'No source-specific signature was found. Digital is only a fallback guess, not a measured origin.',
                'evidence': facts, 'guess_percent': None,
                'alternative': 'Vinyl / Record or Cassette / Tape', 'fallback_guess': True}

    winner = max(scores, key=scores.get)
    pct = round(100 * scores[winner] / (sum(scores.values()) + 0.8))
    points = added[winner]
    if winner == 'Vinyl / Record':
        label = 'Likely Vinyl / Record' if points >= 2.5 else 'Possible Vinyl / Record'
    elif winner == 'Cassette / Tape':
        label = 'Likely Cassette / Tape' if points >= 2.5 else 'Possible Cassette / Tape'
    elif winner == 'FM radio':
        label = 'Likely FM Radio' if points >= 2.4 else 'Possible FM Radio'
    elif winner == 'AM radio':
        label = 'Possible AM Radio'  # bandwidth + mono are never definitive
    else:
        label = 'Possible Digital Source'
    strength = ('High' if points >= 6.0 and pct >= 64 else
                'Possible' if points >= 2.3 else 'Tentative')
    other = sorted(((k, v) for k,v in scores.items() if k != winner),
                   key=lambda kv: kv[1], reverse=True)
    facts.append('Clue scores are rough comparisons, not true odds; one recording may pass through several media.')
    return {'result': label, 'certainty': strength,
            'detail': ' '.join(facts), 'evidence': facts,
            'guess_percent': pct, 'alternative': other[0][0] if other else None}


def _diagnostics(windows):
    clips = [w["clipped"] for w in windows]
    cutoffs = [w["cutoff"] for w in windows if w["cutoff"]]
    dropouts = sum(w["dropouts"] for w in windows)
    pilot = [w["pilot_jitter"] for w in windows if w.get("pilot_jitter") is not None]
    return {"near_full_scale_percent": round(float(np.mean(clips) * 100), 3),
            "spectral_upper_energy_khz": round(float(np.median(cutoffs)) / 1000, 1) if cutoffs else None,
            "possible_interruptions": dropouts,
            "pilot_frequency_scatter_hz": round(float(np.median(pilot)),2) if pilot else None,
            "sampled_sections": len(windows)}

def analyze_path(path, file_name=None, *, charts=False, mode="adaptive"):
    """Read selected portions of a 4--300 second file, return (rows, metadata)."""
    with tempfile.TemporaryDirectory(prefix="audiocheq_previews_") as plot_dir:
        return _analyze_path(path, file_name, charts=charts, plot_dir=Path(plot_dir), mode=mode)


def _analyze_path(path, file_name=None, *, charts=False, plot_dir, mode="adaptive"):
    path = Path(path)
    if path.suffix.lower() not in EXTENSIONS:
        raise ValueError("Upload MP3, MPEG audio, WAV, FLAC, OGG or M4A audio.")
    if path.stat().st_size > MAX_BYTES:
        raise ValueError("Maximum file size is 100 MB.")
    started=time.perf_counter()
    metadata = _probe(path)
    timings={"File validation":time.perf_counter()-started}
    optional_issues = []

    def guarded(stage, operation, fallback):
        tick=time.perf_counter()
        try:
            return operation()
        except Exception as exc:
            LOGGER.exception("Optional audio check failed: %s", stage)
            optional_issues.append(f"{stage}: {type(exc).__name__}")
            return fallback
        finally:
            timings[stage]=timings.get(stage,0.)+time.perf_counter()-tick

    metadata["file_history"] = guarded(
        "digital file history", lambda: inspect_file(path, metadata),
        {**verdict("History unavailable", "Not measurable", "File-history parsing failed."), "facts":{}})
    metadata["encoder_filter"] = guarded("MP3 encoder filter", lambda: encoder_filter(path, metadata), {})
    metadata["embedded_metadata"] = guarded(
        "metadata tags", lambda: inspect_metadata(path, metadata),
        {"result":"Tags unavailable", "certainty":"Not measurable", "tags":[],
         "detail":"The file's metadata fields could not be read."})
    metadata["rds"] = guarded(
        "RDS inspection", lambda: inspect_rds(path, metadata, metadata["embedded_metadata"]),
        {"result":"RDS inspection unavailable", "certainty":"Not measurable", "metrics":{},
         "detail":"RDS inspection was unavailable for this recording."})
    analyzed = []
    plot_sections = [] if charts else None
    analyzed_seconds = 0.0
    analyzed_intervals = []
    if mode not in ("adaptive", "standard", "deep"):raise ValueError("Unknown analysis mode")
    standard_intervals = guarded("Excerpt selection",lambda:_standard_windows(path,metadata["duration"]),_windows(metadata["duration"]))
    intervals = _deep_windows(standard_intervals, metadata["duration"]) if mode=="deep" else standard_intervals
    metadata["analysis_mode"]=mode
    intervals=list(intervals)
    adaptive_added=False
    noise_samples={}
    for start, seconds in intervals:
        tick=time.perf_counter()
        audio = _decode_window(path, start, seconds)
        timings["Excerpt decoding"]=timings.get("Excerpt decoding",0.)+time.perf_counter()-tick
        if np.sqrt(float(np.mean(audio * audio))) < 1e-6:
            del audio
            continue
        tick=time.perf_counter()
        mains, air, cutoff = _spectrum_window(audio, metadata["input_rate"])
        timings["Broadcast and mains spectra"]=timings.get("Broadcast and mains spectra",0.)+time.perf_counter()-tick
        a, b = audio[::60].T
        stereo_corr = (float(np.corrcoef(a,b)[0,1])
                       if np.std(a) > 1e-6 and np.std(b) > 1e-6 else None)
        fm = air.get("FM stereo pilot")
        pilot_jitter = (guarded("pilot stability", lambda: _pilot_variation_hz(audio),None)
                        if fm and fm["pass"] and fm.get("persistent") else None)
        phase = guarded("phase", lambda: stereo_phase(audio, metadata['channels']), None)
        from phase_delay import measure as measure_phase_delay
        precise_phase = guarded("Coherent cross-spectral phase delay",
            lambda: measure_phase_delay(audio, metadata['channels'], metadata['input_rate']), {})
        tuning = guarded("musical tuning", lambda: pitch_tuning(audio), {})
        preview = {'mains':mains,'broadcast':air}
        refs = guarded("reference frequencies", lambda: reference_candidates([preview]), [])
        refs.sort(key=lambda r:(r['reference_grade'],r['prominence_db']),reverse=True)
        wobble = (guarded("wow/flutter", lambda: track_reference_tone(
                      audio,refs[0]['observed'],refs[0]['nominal'],refs[0]['prominence_db']), None)
                  if refs else None)
        if not wobble or wobble.get('certainty')=='Not measurable' or wobble.get('rms_cents',0)>35:
            wobble=guarded("musical harmonic wobble",lambda:track_musical_wow(audio),None)
        drop_detail=guarded("interruption measurements",lambda:_dropout_details(audio),{'tested':0,'events':[]})
        analog_window=guarded("analog wear measurements",lambda:measure_window(audio,metadata['input_rate'],metadata['channels']),{})
        rotation_diagnostics={}; click_cache=[]; noise_events={}; envelope_sink=[]
        music_profile=guarded("musical onset screening",lambda:onset_profile(audio),{})
        bandwidth_feature=guarded("audio bandwidth",lambda:_bandwidth_window(audio,metadata["input_rate"]),None)
        analyzed.append({
            "digital_lines":guarded("spectral line precision",lambda:measure_precision(audio,SAMPLE_RATE),{}),
            "digital_repeats":guarded("repeated musical waveforms",lambda:repeated_waveforms(audio,music_profile.get("precise_onsets") or music_profile.get("onsets"),SAMPLE_RATE),{}),
            "music_tempo":guarded("tempo estimate",lambda:tempo_window(music_profile),{}),
            "music_key":guarded("musical key",lambda:key_window(audio,SAMPLE_RATE,(tuning.get("metrics") or {}).get("deviation_cents",0)),{}),
            "music_signal":guarded("additional signal measurements",lambda:signal_window(audio,metadata["channels"],SAMPLE_RATE),{}),
            "rotation_diagnostics":rotation_diagnostics,"noise_events":noise_events,
            "granular_disc":guarded("granular crackle",lambda:measure_crackle(audio,metadata["input_rate"],music_profile,bandwidth=bandwidth_feature),{}),
            "rotational_noise":guarded("rotational surface noise",lambda:_rotational_noise_window(audio,metadata["input_rate"],noise_events,music_profile,envelope_sink if mode=="adaptive" else None),[]),
            "upper_disc":guarded("upper-band disc screen",lambda:_upper_band_disc_screen(audio,metadata["input_rate"],music_profile),{}),
            "analog":analog_window,"dropout_detail":drop_detail,
            "quiet_tail":guarded("quiet-tail counter-evidence",lambda:quiet_tail_window(audio,SAMPLE_RATE),{}),
            "vinyl": guarded("vinyl rotation",lambda: _vinyl_window(audio,rotation_diagnostics,click_cache,music_profile),None),
            "surface":guarded("surface noise",lambda: _surface_noise_window(audio,click_cache),
                {"quiet_frames":0,"crackly_frames":0,"frames":0,"clicks":0,
                 "quiet_clicks":0,"irregular":False,"high_frequency_ratio":0.0}),
            "hiss":guarded("background hiss",lambda:_hiss_window(audio,metadata["input_rate"],bandwidth_feature),None),
            "mains":mains,"broadcast":air,"cutoff":cutoff,
            "fm_reception":guarded("stereo reception noise", lambda: stereo_reception_window(audio, metadata["input_rate"], metadata["channels"], programme_khz=(bandwidth_feature or {}).get("range_khz")), {}),
            "bandwidth_feature":bandwidth_feature,
            "dropouts":len(drop_detail['events']),
            "clipped":float(np.mean(np.abs(audio) >= .998)),
            "pilot_jitter":pilot_jitter,"stereo_corr":stereo_corr,
            "phase":phase,"precise_phase":dict(precise_phase,start=start),"tuning":tuning,"wow":wobble,
            "ndr":guarded("10 kHz notch",lambda: _ndr_notch_window(
                    audio,metadata["input_rate"]),None)})
        if charts:
            # Bounded real excerpts; retained temporarily only until plots render.
            # Use a centred part of each sampled section so every chosen clue can
            # display evidence from its own window, not an unrelated excerpt.
            preview_len = min(len(audio), SAMPLE_RATE * 18)
            offset = max(0, (len(audio) - preview_len) // 2)
            preview_path = plot_dir / f"preview_{len(plot_sections)}.npy"
            np.save(preview_path, audio[offset:offset + preview_len], allow_pickle=False)
            plot_sections.append({
                "audio_path": preview_path,
                "start": start + offset / SAMPLE_RATE,
                "mains": mains, "broadcast": air,
                "ndr": analyzed[-1]["ndr"],
                "bandwidth_feature": analyzed[-1]["bandwidth_feature"],
                "phase":phase, "tuning":tuning, "wow":wobble,
            })
        if envelope_sink:noise_samples[len(analyzed)]=envelope_sink[0]
        analyzed_seconds += len(audio)/SAMPLE_RATE
        analyzed_intervals.append((start, len(audio)/SAMPLE_RATE))
        del a, b, audio # Drop strided views as well as the backing decoded array.
        # One bounded additional nonoverlapping excerpt for degraded, pilot-free
        # recordings. Do not duplicate intervals or run a second full analysis.
        if mode in ("standard","adaptive") and not adaptive_added and len(analyzed_intervals)==len(intervals) and len(analyzed)>=2:
            features=[w.get('bandwidth_feature') or {} for w in analyzed]
            weak=sum((v.get('pre_edge_decay_db') or 0)>=15 or 0<(v.get('range_khz') or 0)<=9 for v in features)
            direct=any((w.get('broadcast',{}).get('FM stereo pilot') or {}).get('pass') for w in analyzed)
            if weak>=max(2,math.ceil(len(features)*.5)) and not direct:
                candidates=_deep_windows(intervals,metadata['duration'])[len(intervals):]
                if candidates:
                    a0,b0=candidates[0]; width=b0 if mode=="adaptive" else min(12.,b0)
                    intervals.append((a0+(b0-width)/2,width));adaptive_added=True
    metadata['adaptive_excerpt_added']=adaptive_added
    if not analyzed:
        raise ValueError("The audio was silent or too faint to analyze.")
    scan_label="Full-recording" if mode=="deep" else "Selected-excerpt"
    fingerprints=guarded(scan_label.lower()+" fingerprints",lambda:scan_file(path,metadata,_command,_click_candidates,_rotation_channel, intervals=None if mode=="deep" else [(a,min(b,8.)) for a,b in analyzed_intervals], scan_clicks=mode=="deep"),
        {**verdict(scan_label+' screening unavailable','Not measurable','The optional scan could not finish.'),'metrics':{},'known':[],'unidentified':[],'click_blocks':[]})
    standard_analyzed=[w for w,(a,b) in zip(analyzed,analyzed_intervals) if any(abs(a-x)<.01 and abs(b-y)<.1 for x,y in standard_intervals)]
    rotation = _consolidate_vinyl(analyzed)
    if mode=="deep" and standard_analyzed:
        base_rotation=_consolidate_vinyl(standard_analyzed)
        if base_rotation.get("certainty")=="High" and rotation.get("certainty") not in ("High", "Possible"):
            rotation=base_rotation
            rotation["detail"]+=" Strong standard-excerpt fit retained in deep analysis."
    surface = _consolidate_surface(analyzed)
    excerpt_electrical = _consolidate_electrical(analyzed)
    from mains_comb import scan_file as scan_mains
    electrical = guarded('whole-file harmonic comb',lambda:scan_mains(path),None)
    if electrical is None:
        electrical = excerpt_electrical
        electrical['detail'] += ' Full-recording scan unavailable; excerpt evidence only.'
    else:
        # A speed estimate needs the existing independently qualified technical
        # reference gate as well; a new weak/competing comb never supplies it.
        electrical['metrics']['excerpt_comparison'] = {'result':excerpt_electrical['result'],'families':excerpt_electrical['metrics']['families']}
        if electrical['speed_reference_hz'] != excerpt_electrical['speed_reference_hz']:
            electrical['speed_reference_hz'] = None
        electrical['metrics']['speed_reference_eligible'] = electrical['speed_reference_hz'] is not None
    broadcast = _consolidate_broadcast(analyzed)
    ndr = _consolidate_ndr(analyzed)
    from extended_spectral import scan_recording, apply_notch_screen
    extended = guarded("whole-file spectral persistence", lambda: scan_recording(path, metadata, _decode_window, _ndr_depth_curve), {})
    ndr = apply_notch_screen(ndr, extended)
    metadata["extended_spectral_screen"] = extended
    hiss = _consolidate_hiss(analyzed)
    pilot = _consolidate_fm_pilot(analyzed,metadata['input_rate'])
    if pilot.get('certainty') not in ('High','Possible') and (pilot.get('metrics') or {}).get('pilot_tier') in ('unqualified_trace','residual'):
        trace=guarded('extended faint pilot scan',lambda:faint_pilot_scan(path,metadata,_command),{})
        apply_faint_pilot(pilot,trace)
    phase_summary = _consolidate_phase(analyzed,metadata['channels'])
    if metadata['channels']==2:
        from phase_delay import summarize as summarize_phase_delay
        precise=guarded("Coherent phase summary",lambda:summarize_phase_delay(
            [w['precise_phase'] for w in analyzed if w.get('precise_phase')]),{})
        if precise:
            phase_summary['coherent_delay']=precise
    if polarity_suspected(phase_summary):
        phase_summary['metrics']['polarity_suspected']=True
        pm=phase_summary['metrics']
        pm['inverted_right_comparison']={'band_corr':{k:-v for k,v in (pm.get('band_corr') or {}).items() if isinstance(v,(int,float))},'zero_corr':-pm['zero_corr'] if pm.get('zero_corr') is not None else None,'side_mid_db':-pm['side_mid_db'] if pm.get('side_mid_db') is not None else None}

        phase_summary['detail']+=' Opposing shared channel content may be caused by polarity inversion. Stereo-difference origin evidence is treated cautiously; no audio is modified.'
        comp=pm['inverted_right_comparison']; phase_summary['detail']+=' Hypothetical right-channel inversion changes the representative band correlations to '+', '.join(f'{k}: {v:+.3f}' for k,v in comp['band_corr'].items())+'.'  
    tuning_summary = _consolidate_tuning(analyzed)
    wow_summary = _consolidate_wow(analyzed)
    diag = _diagnostics(analyzed)
    # Source guess combines measured disc/tape/FM/bandwidth clues rather than
    # duplicating surface crackle and dropouts as primary result cards.
    interruption_count = diag['possible_interruptions']
    dropout = (verdict(f'{interruption_count} brief interruptions', 'Tentative',
                       'Short losses in sound; not specific to tape.')
               if interruption_count else verdict('None found', 'Not detected', 'No brief interruptions.'))
    for w,(start,length) in zip(analyzed,analyzed_intervals):
        if w.get('bandwidth_feature'):
            w['bandwidth_feature'].update({'start_seconds':round(start,3),'duration_seconds':round(length,3)})
    bandwidth = _bandwidth_verdict(analyzed, metadata, pilot)
    history=prior_filter_history(bandwidth.get('metrics') or {},metadata)
    if history:
        metadata['file_history']['prior_filter_history']=history
        metadata['file_history']['detail']+=' '+history['detail']
    stereo = _stereo_format(analyzed, metadata['channels'])
    analog_data=consolidate_analog(analyzed,analyzed_intervals)
    analog_data["quiet_tail"]=summarize_quiet(analyzed,analyzed_intervals)
    # Independent bounded surface-only scan, not extra RPM or tape votes.
    # Do not repeat it when rotation already has a high-confidence fit.
    if rotation.get('certainty')!='High':
        scan=guarded('full recording surface scan',lambda:scan_surface(path,metadata['duration'],_decode_window,metadata['input_rate'],_bandwidth_window,onset_profile),{})
        if scan:
            analog_data['surface_scan']=scan
            surface.setdefault('metrics',{})['full_surface_scan']=scan
            if scan.get('grade',0)>=2:
                detail=(f"Full-recording scan: {scan['events']} short broadband impulses, {scan['quiet_events']} in qualifying quiet passages across {scan['qualified_sections']} independent blocks, {scan['off_onset_quiet_events']} away from detected musical onsets, and {scan['granular_frames']} granular half-second frames. Tested {scan['tested_seconds']:.1f} seconds. Compatible with disc surface noise; other impulsive interference remains possible.")
                # Preserve the original excerpt grade for rotation and fusion.
                # Full-file crackle gets its own single contribution in fusion.
                surface['detail']+=' '+detail

    # Save the actual fitted click positions, not hypothetical revolution ticks.
    click_matches=[]; candidate_rows=[]; trials=[]
    for w,(start,duration) in zip(analyzed,analyzed_intervals):
        fit=w.get('vinyl'); diagnostics=w.get('rotation_diagnostics') or {}
        def export_fit(fit):
            groups=[]
            for g in fit.get('phase_groups',[]):
                groups.append({**g,'click_times_s':[round(start+t,4) for t in g['click_times_s']]})
            return {'start_seconds':round(start,3),'rpm':round(fit['rpm'],3),'period_s':round(fit['period'],5),
                'measured_rpm':round(60/fit['period'],3),'fit_error_ms':round(fit['fit_ms'],2),'channel':fit.get('channel'),
                'strict':not fit['relaxed'],'score':round(fit['score'],2),'rank_score':round(fit.get('rank_score',fit['score']),3),
                'tentative_fit':bool(fit.get('tentative_fit')),'wide_search':bool(fit.get('wide_search')),
                'alias_of_nominal_rpm':fit.get('alias_of_nominal_rpm'),
                'speed_error_percent':round((60/fit['period']/fit['rpm']-1)*100,3),
                'correction_percent':round((fit['rpm']*fit['period']/60-1)*100,3),
                'candidate_count':fit.get('candidate_count'),'impulse_energy_fraction':fit.get('impulse_energy_fraction'),'quiet_click_fraction':fit.get('quiet_click_fraction'),'waveform_similarity':fit.get('waveform_similarity'),'musical_screen':fit.get('musical_screen',{}),'rhythm_like':fit.get('rhythm_like',False),
                'linked_pairs':fit.get('linked_pairs'),'missing_turns':fit.get('missing_turns'),'phase_groups':groups,
                'click_times_s':[round(start+t,4) for t in fit.get('click_times_s',[])]}
        if fit:click_matches.append(export_fit(fit))
        for trial in (diagnostics.get('speed_trials',[])+diagnostics.get('tentative_trials',[])):
            trials.append({**export_fit(trial),'ambiguous':bool(diagnostics.get('ambiguous'))})
        for ch in diagnostics.get('channels',[]):
            candidate_rows.append({'start_seconds':round(start,3),'duration_seconds':round(duration,3),'channel':ch['channel'],
                'click_times_s':[round(start+t,4) for t in ch['click_times_s']]})
    rotation['click_matches']=click_matches
    rotation['click_candidates_by_excerpt']=candidate_rows
    rotation['speed_trials']=trials
    winning_fits=[v for v in click_matches if v['rpm']==rotation.get('nominal_rpm')]
    if winning_fits:
        eligible_fits=[v for v in winning_fits if not v.get('rhythm_like')] or winning_fits
        top=max(eligible_fits,key=lambda f:f.get('rank_score',f['score']))
        rotation['metrics']={'phase_group_count':len(top['phase_groups']),'linked_pairs':top['linked_pairs'],
            'missing_turns':top['missing_turns'],'candidate_count':top['candidate_count'],'measured_rpm':top['measured_rpm'],'click_events':len(top['click_times_s'])}
    if any((w.get('rotation_diagnostics') or {}).get('ambiguous') for w in analyzed) and not click_matches:
        rotation.update(verdict('Ambiguous rotation pattern','Tentative','More than one RPM produced a similar click fit. No unique rotational speed established.'))
    rotation['full_file_screen']=fingerprints.get('click_blocks',[])
    rotation['full_file_music_blocks']=[{'start_seconds':v['start_seconds'],**v['music_block']} for v in rotation['full_file_screen'] if v.get('music_block')]
    rotation['excerpt_music_blocks']=[{'start_seconds':start,**w['rotation_diagnostics']['music_block']} for w,(start,_) in zip(analyzed,analyzed_intervals) if w['rotation_diagnostics'].get('music_block')]
    rotation['rhythm_rejected']=[{'excerpt':i+1,**v} for i,w in enumerate(analyzed) for v in (w.get('noise_events',{}).get('rhythm_rejected',[])+(w.get('upper_disc') or {}).get('rhythm_rejected',[]))]
    # Rotation-only extension: keep general-origin/technical measurements on
    # their original excerpts. Extra windows are disjoint and do not vote twice.
    noise_windows=list(analyzed)
    noise_intervals=list(analyzed_intervals)
    base_texture=_consolidate_rotational_noise(analyzed)
    extra_noise=[]
    if mode=='adaptive' and rotation.get('certainty')!='High' and metadata['input_rate']>=10000:
        def extend_noise():
            planned=_deep_windows(noise_intervals,metadata['duration'])[len(noise_intervals):]
            for start,length in planned:
                if length<12:continue # detector cannot measure shorter spans
                def measure_extra():
                    x=_decode_window(path,start,length)
                    if np.sqrt(float(np.mean(x*x)))<1e-6:return None
                    profile=onset_profile(x); events={}; env=[]
                    candidates=_rotational_noise_window(x,metadata['input_rate'],events,profile,env)
                    return ({'rotational_noise':candidates,'noise_events':events,'music_tempo':tempo_window(profile)},len(x)/SAMPLE_RATE,env)
                result=guarded('adaptive rotation excerpt',measure_extra,None)
                if result is None:continue
                row,duration,env=result
                if duration<12:continue
                noise_windows.append(row);noise_intervals.append((start,duration))
                if env:noise_samples[len(noise_windows)]=env[0]
                extra_noise.append({'start_seconds':round(start,3),'duration_seconds':round(duration,3)})
        extend_noise()
    metadata['adaptive_rotation_excerpts']=extra_noise
    metadata['rotation_coverage_seconds']=round(sum(b for _,b in noise_intervals),1)
    texture=_consolidate_rotational_noise(noise_windows)
    if extra_noise and base_texture:
        rotation['standard_texture_check']=base_texture
        if not texture:
            # Preserve the original observation, but do not promote a fit
            # that did not repeat across the extended coverage.
            rotation['standard_texture_conflict']=True
            rotation['adaptive_texture_not_reproduced']=True
        elif abs(texture['measured_rpm']/base_texture['measured_rpm']-1)>.025:
            rotation['standard_texture_conflict']=True
    if mode=='deep' and standard_analyzed:
        base_texture=_consolidate_rotational_noise(standard_analyzed)
        if base_texture:
            rotation['standard_texture_check']=base_texture
            if not texture:
                texture={**base_texture,'retained_standard':True}
            elif abs(texture['measured_rpm']/base_texture['measured_rpm']-1)>.025:
                rotation['standard_texture_conflict']=True
    side_texture=_consolidate_side_rotation(analyzed)
    if not texture and side_texture and not rotation.get('adaptive_texture_not_reproduced'):texture=side_texture
    # Only promote granular repetition when independently supported disc noise
    # exists. Never force the known record speed or replace a stronger fit.
    if not texture and not rotation.get('adaptive_texture_not_reproduced') and surface.get('certainty') in ('High','Possible','Tentative'):
        granular_texture=_consolidate_rotational_noise([{'rotational_noise':(w.get('granular_disc') or {}).get('rotation',[])} for w in analyzed])
        if granular_texture:
            granular_texture.update(certainty='Possible' if surface.get('certainty') in ('High','Possible') else 'Tentative',method='granular_crackle')
            texture=granular_texture
    rotation['granular_rotation_trials']=[{'excerpt':i+1,'candidates':(w.get('granular_disc') or {}).get('rotation',[])} for i,w in enumerate(analyzed)]
    event_fit=_consolidate_noise_events(noise_windows)
    rotation['event_rotation']=event_fit
    rotation['noise_event_trials']=[{'excerpt':i+1,'start_seconds':round(start,3),**w.get('noise_events',{})} for i,(w,(start,duration)) in enumerate(zip(noise_windows,noise_intervals))]
    for v in event_fit.get('excerpts',[]):v['start_seconds']=round(noise_intervals[v['excerpt']-1][0],3)
    if texture:
        texture['event_first_agreement']=bool(event_fit and not event_fit.get('ambiguous') and abs(event_fit['measured_rpm']/texture['measured_rpm']-1)<=.02)
        texture['event_first_conflict']=bool(event_fit and abs(event_fit['measured_rpm']/texture['measured_rpm']-1)>.02)
        # AC-only or conflicting patterns retain support but not high confidence.
        if not texture['event_first_agreement']:texture['certainty']='Possible'
    rotation['rotation_noise_trials']=[{'excerpt':i+1,'start_seconds':round(start,3),'duration_seconds':round(duration,3),'candidates':w.get('rotational_noise') or []} for i,(w,(start,duration)) in enumerate(zip(noise_windows,noise_intervals))]
    for v in texture.get('excerpts',[]):
        v['start_seconds']=round(noise_intervals[v['excerpt']-1][0],3)
    # Do not let a noise finding suppress the independent click search.
    if texture:rotation['surface_rotation']=texture
    # Associate timing with the local measured musical profile, not global BPM.
    for fit in (event_fit,texture):
        if not fit:continue
        local=[]
        for row in fit.get('excerpts',[]):
            idx=row['excerpt']-1
            mt=noise_windows[idx].get('music_tempo') or {}; base=mt.get('fit') or {}
            bpm=base.get('bpm'); rpm=row.get('rpm')
            if bpm and rpm and base.get('matched_attacks',0)>=7:
                local.append({'excerpt':idx+1,'bpm':bpm,'rpm':rpm,'matched_attacks':base['matched_attacks'],'jitter_ms':base.get('jitter_ms'),'related':any(abs(rpm/(bpm*q)-1)<=.015 for q in (.25,1/3,.5,2/3,.75,1,4/3,1.5,2,3,4))})
        fit['local_tempo_checks']=local

    if texture and rotation.get('standard_texture_conflict'):
        texture['ambiguous']=True
        texture['certainty']='Tentative'
    guarded("full-file click fitting",lambda:_recover_click_rotation(rotation,metadata['duration']),None)
    periodic_music_blocks=rotation.pop('full_file_music_blocks',None) or rotation.get('excerpt_music_blocks',[])
    rotation.pop('excerpt_music_blocks',None)
    for block in rotation['full_file_screen']:block.pop('music_block',None)
    _combine_rotation_evidence(rotation)
    rotation['musical_tempo']=guarded('tempo summary',lambda:tempo_summary(analyzed,rotation),{})
    analog_data['digital_precision']=guarded('digital precision summary',lambda:summarize_precision(analyzed,rotation['musical_tempo']),{})
    # Reject a nominal fit that is demonstrably a subdivision of a strong
    # musical rhythm, unless there is independent impulsive/quiet evidence.
    rotation['rotation_validation']=validate_click_rotation(rotation)
    matched=[f for f in rotation.get('click_matches',[]) if f.get('rpm')==rotation.get('nominal_rpm')]
    if matched and all(f.get('rhythm_like') for f in matched):
        rotation.update(result='Musical timing pattern; no reliable record RPM',certainty='Not detected',nominal_rpm=None,display_only_guess=True)
        rotation['detail']='Recurring transients align with the measured musical rhythm. No reliable record rotation or speed reference.'
        rotation['rhythm_rejected_fits']=matched
        rotation['click_matches']=[]
        rotation['metrics']={}
        rotation['rotation_validation']={'status':'tentative','detail':'Musical timing, not a validated record rotation.'}
    elif rotation['rotation_validation']['status']=='tentative':
        tempo=(rotation.get('musical_tempo') or {}).get('metrics') or {}
        bpm=tempo.get('bpm') or 0
        def musical_fit(f):
            m=f.get('musical_screen') or {}; rpm=f.get('measured_rpm') or 0
            return ((m.get('related_bpm') or bpm)>0 and rpm>0 and (m.get('rhythm_score',0)>=.70 or ((analog_data.get('digital_precision') or {}).get('precise_rhythm') and m.get('rhythm_score',0)>=.45) or (tempo.get('tempo_stability')=='Very steady' and (tempo.get('grid_jitter_ms') or 999)<=10 and (tempo.get('tempo_spread_percent') if tempo.get('tempo_spread_percent') is not None else 999)<=.5 and m.get('rhythm_score',0)>=.35 and m.get('music_onset_fraction',0)>=.20)) and m.get('sharp_fraction',f.get('impulse_energy_fraction',1))<.30 and m.get('quiet_fraction',f.get('quiet_click_fraction',1))<.15 and any(abs(rpm/((m.get('related_bpm') or bpm)*q)-1)<.025 for q in (.25,1/3,.5,2/3,.75,1,4/3,1.5,2)))
        if matched and all(musical_fit(f) for f in matched):
            for f in matched:f['rhythm_like']=True
            rotation.update(result='Musical timing pattern; no reliable record RPM',certainty='Not detected',nominal_rpm=None,display_only_guess=True,metrics={},click_matches=[],rhythm_rejected_fits=matched,detail='The timing fits a measured musical subdivision; matched transients are not isolated surface clicks.')
    if rotation.get('rhythm_rejected_fits'):
        rejected=rotation['rhythm_rejected_fits']
        for trial in rotation.get('speed_trials',[]):
            if any(trial.get('rpm')==v.get('rpm') and abs(trial.get('start_seconds',0)-v.get('start_seconds',0))<.01 for v in rejected):trial['rhythm_like']=True
        # Rebuild timing agreement without rejected musical clicks.
        old_result,old_detail=rotation['result'],rotation['detail']
        _combine_rotation_evidence(rotation)
        if not rotation.get('surface_rotation') and not rotation.get('event_rotation'):rotation.update(result=old_result,detail=old_detail,certainty='Not detected')
    if rotation['rotation_validation']['status']=='tentative' and rotation.get('nominal_rpm') is not None:
        rotation.update(certainty='Tentative',display_only_guess=True)
        if rotation.get('nominal_rpm') is not None:
            nominal=rotation['nominal_rpm'];name='33⅓' if abs(nominal-100/3)<.2 else f'{nominal:g}'
            rotation['result']=f'Tentative timing candidate: {name} RPM'
        rotation['detail']+=' '+rotation['rotation_validation']['detail']
    from rhythm_screen import reject_tempo_noise_rotation
    reject_tempo_noise_rotation(rotation)
    # If selected windows missed a click train while noise fits compete, scan
    # the remaining recording in bounded chunks, without rerunning all detectors.
    if mode in ('standard','adaptive') and (rotation.get('surface_rotation') or rotation.get('event_rotation')) and not rotation.get('nominal_rpm'):
        def extra_clicks():
            rows=[]; blocks=[]; shapes=[]
            for start in np.arange(0,metadata['duration'],24.):
                seconds=min(24.,metadata['duration']-start)
                if seconds<4:continue
                x=_decode_window(path,float(start),seconds)
                t=np.unique(np.concatenate([_click_candidates(x[:,ch],SAMPLE_RATE,min_seconds=2.5) for ch in range(2)]))
                if len(t)>600:continue
                profile=onset_profile(x)
                from rhythm_screen import event_features
                rows.append({'start_seconds':float(start),'duration_seconds':seconds,'click_times_s':[float(start+v) for v in t]})
                blocks.append({'start_seconds':float(start),'profile':profile,'events':event_features(x,t,profile)})
                for q in waveform_fingerprints(x,t):q['time']+=float(start);shapes.append(q)
            return rows,blocks,shapes
        extra=guarded('adaptive click screening',extra_clicks,None)
        if extra:
            rows,periodic_music_blocks,shapes=extra
            rotation['full_file_screen']=rows
        else:shapes=[]
    else:shapes=[]
    guarded("clock-like click family",lambda:apply_periodic_clicks(rotation,periodic_music_blocks),None)
    family=rotation.get('periodic_click_family') or {}
    if family:
        def shape_check():
            if shapes:return summarize_shapes(family,shapes)
            records=[]
            for run in family['runs']:
                for start in np.arange(max(0.,run['start_seconds']-.1),run['end_seconds']+.1,20.):
                    seconds=min(20.15,metadata['duration']-start)
                    if seconds<4:continue
                    x=_decode_window(path,float(start),seconds)
                    ts=[v-start for v in run['click_times_s'] if start<=v<start+seconds]
                    for q in waveform_fingerprints(x,ts):q['time']+=float(start);records.append(q)
            return summarize_shapes(family,records)
        family['waveform_fingerprints']=guarded('click waveform fingerprints',shape_check,{})
    # Scan the full recording for short, localized defects when the prior
    # excerpt-based detector has not established RPM. Require disc-like noise
    # before upgrading a local timing observation to a physical RPM finding.
    from local_rotation import scan_file as scan_local_rotation, apply_local
    if (rotation.get('rotation_validation') or {}).get('status')!='supported' and surface.get('certainty') in ('High','Strong','Possible','Tentative') and 'crackle' in surface.get('result','').lower():
        local=guarded('localized rotation clicks',lambda:scan_local_rotation(path,metadata['duration'],_decode_window),{})
        if local and apply_local(rotation,local,surface,analog_data.get('digital_precision')):
            _finish_rpm_guess(rotation,{})
            _combine_rotation_evidence(rotation)
            if rotation.get('certainty')=='Tentative':rotation['local_rotation_grade']='Tentative'
    rotation['observed_timing_clusters']=observed_timing_clusters(rotation)
    rotation['mechanical_interpretation']=mechanical_rotation_evidence(rotation,surface,analog_data,wow_summary)
    # Broaden shifted technical searches only when another qualified timing
    # family independently predicts the shifted frequency. Never alter RPM.
    # A separate continuous scan can recover a line that was missed by
    # excerpt sampling. Require strong, persistent isolated native-rate lines.
    for feature in fingerprints.get('known',[]):
        if feature.get('type')!='tone' or feature.get('frames',0)<3 or feature.get('prominence_db',0)<24 or feature.get('level_dbfs',-200)<-100:continue
        hz=feature['frequency_hz']; nom=feature.get('nominal_hz')
        if nom==19000 and abs(hz-19000)<=4 and (pilot.get('certainty')=='Not detected' or (pilot.get('metrics') or {}).get('pilot_tier')=='unqualified_trace'):
            if pilot.get('result')=='Conflicting pilot-like frequencies':continue
            pilot={**verdict('Possible persistent FM pilot','Tentative',f"{scan_label} screening found a stable {hz:.2f} Hz line in {feature['frames']}/{feature['tested_frames']} frames."),'metrics':{'measured_hz':hz,'nominal_hz':19000,'prominence_db':feature['prominence_db'],'pilot_tier':'full_scan','strong_sections':feature['frames']}}
        if nom in (15625,15734.26) and abs(hz-nom)<=4 and broadcast.get('certainty') not in ('High','Possible'):
            name='NTSC-type' if nom==15734.26 else 'PAL/SECAM-type'
            broadcast={**verdict('Possible '+name+' TV interference','Tentative',f"{scan_label} screening found a stable {hz:.2f} Hz line."),'metrics':{'measured_hz':hz,'prominence_db':feature['prominence_db'],'persistent_frames':feature['frames']}}
    base_refs=reference_candidates(analyzed,selected_hum=electrical["speed_reference_hz"])
    wide_refs=wide_reference_candidates(fingerprints,base_refs,rotation)
    if wide_refs:
        for r in wide_refs:
            if r['kind']=='FM stereo pilot' and pilot.get('certainty') not in ('High','Possible'):
                pilot={**verdict('Possible shifted FM pilot','Possible',f"A persistent {r['observed']:.2f} Hz line agrees with the independently measured {r['corroborated_by']} timing offset."),'metrics':{'measured_hz':r['observed'],'nominal_hz':19000,'prominence_db':r['prominence_db'],'pilot_tier':'corroborated_shifted','strong_sections':r['sections']}}
            if 'TV' in r['kind'] and broadcast.get('certainty') not in ('High','Possible'):
                name='NTSC-type' if '525' in r['kind'] else 'PAL/SECAM-type'
                broadcast={**verdict('Possible '+name+' TV interference','Possible',f"A shifted {r['observed']:.2f} Hz line agrees with {r['corroborated_by']} timing."),'metrics':{'measured_hz':r['observed'],'prominence_db':r['prominence_db']}}
    speed=speed_assessment(analyzed,tuning_summary,rotation,additional_refs=wide_refs,selected_hum=electrical["speed_reference_hz"],base_refs=base_refs)
    low_sections=(analog_data.get('low_frequency_lines') or {}).get('sections',[])
    fingerprints['low_frequency_lines']=low_sections
    half=[h for sec in low_sections for h in sec.get('half_rate_families',[])]
    if half:
        speed['half_rate_candidates']=half
        speed['detail']+=' Low-frequency odd-harmonic families near '+', '.join(str(x) for x in sorted({h['base_hz'] for h in half}))+' Hz could reflect a half-rate reference or other machinery; no independent nominal reference establishes a large speed change.'
    # Adjust cutoff interpretation only for a corroborated non-pitch offset.
    sm=speed.get('metrics') or {}; ratio=sm.get('speed_ratio') or 1.
    technical=[r for r in speed.get('speed_tests',[]) if r.get('used') and r.get('basis')=='technical_reference' and not r.get('conditional')]
    if technical and len([r for r in speed.get('speed_tests',[]) if r.get('used') and r.get('basis')!='musical_pitch' and not r.get('conditional')])>=2 and .88<=ratio<=1.12 and abs(ratio-1)>.002:
        bm=bandwidth.get('metrics') or {}
        bm['speed_reference_ratio']=ratio
        for key in ('fm_edge_khz','am_edge_khz'):
            if bm.get(key) is not None:bm['speed_adjusted_'+key]=round(bm[key]/ratio,3)
        if bm.get('fm_edge_khz') is None or not 13<=bm.get('speed_adjusted_fm_edge_khz',0)<=17.5:
            extended=[v for v in bm.get('excerpt_measurements',[]) if v.get('extended_edge_khz') is not None and 13<=v['extended_edge_khz']/ratio<=17.5]
            cluster=matching_cluster([{'freq':v['extended_edge_khz'],'drop':v['extended_edge_drop_db']} for v in extended],.75)
            if len(cluster)>=max(1,math.ceil(bm.get('tested_sections',0)*.5)):
                observed=float(np.median([v['freq'] for v in cluster]));bm.update(fm_edge_khz=round(observed,3),speed_adjusted_fm_edge_khz=round(observed/ratio,3),fm_edge_drop_db=float(np.median([v['drop'] for v in cluster])),sharp_sections=len(cluster))
    reception = consolidate_reception(analyzed)
    bandwidth["fm_reception"] = reception
    stationary = extended.get("stationary_upper") or {}
    if stationary:
        bandwidth.setdefault("metrics", {})["stationary_upper_screen"] = stationary
        if stationary.get("qualified"):
            bandwidth["detail"] += (f" A persistent noise-like 13–15 kHz shelf varies by only {stationary['level_spread_db']:.2f} dB across five-second blocks; this energy is not demonstrated musical bandwidth. The shelf alone cannot identify radio, tape or digital processing.")
    from low_rotation import scan as scan_low, select as select_low, transport, compare_speed
    analog_data["transport_notes"]=guarded("Transport comparisons",lambda:transport(analog_data,analyzed),[])
    if metadata['channels']==2 and metadata['duration']>=24 and not polarity_suspected(phase_summary):
        low_fit=guarded('Stereo rumble timing',lambda:scan_low(path,notes=analog_data["transport_notes"]),{})
        if low_fit:rotation['low_rotation']=low_fit
    score_started=time.perf_counter()
    source = score_origin(rotation=rotation, surface=surface, broadcast=broadcast,
                         pilot=pilot, ndr=ndr, dropout=dropout, bandwidth=bandwidth,
                         metadata=metadata, stereo=stereo, phase=phase_summary,
                         wow=wow_summary, power=electrical, speed=speed,
                         rds=metadata["rds"], hiss=hiss, analog=analog_data, fingerprints=fingerprints)
    speed['shifted_disc_candidate']=(source.get('metrics') or {}).get('shifted_disc_candidate') or {}
    shifted_support=(source.get('metrics') or {}).get('shifted_pilot_support') or {}
    if shifted_support:
        pilot['metrics']['shifted_origin_support']=shifted_support
        pilot['detail']+=' Origin assessment supports '+('Likely' if source['metrics'].get('fm_shifted_likely') else 'Tentative')+' FM with measured tape-compatible or separate timing support; not a verified pilot.'
    timings['Origin fusion']=time.perf_counter()-score_started
    # Display the graded scan separately after rotation and origin fusion.
    surface_grade=(source.get('metrics') or {}).get('surface_scan_grade',0)
    if surface_grade>=2 and surface.get('certainty') not in ('High','Possible'):
        surface.update(result='Disc-like granular crackle',certainty='Possible' if surface_grade>=3 else 'Tentative')
    # Keep weak/ambiguous candidate guesses out of the origin scoring itself.
    # Once vinyl has independent support, give the best available nominal RPM.
    had_click_fit=bool(rotation.get('click_matches'))
    if not blocks_physical_timing(rotation):_finish_rpm_guess(rotation,source)
    if not had_click_fit and rotation.get('click_matches'):_combine_rotation_evidence(rotation)
    rotation['mechanical_interpretation']=mechanical_rotation_evidence(rotation,surface,analog_data,wow_summary)
    from click_chance import click_chance
    rotation['click_chance']=guarded('click random timing screen',lambda:click_chance(rotation),{'status':'unavailable','reason':'Statistical screen did not complete.'})
    if mode=='adaptive' and rotation.get('surface_rotation') and not rotation['surface_rotation'].get('rhythm_like') and rotation['click_chance'].get('status')!='measured':
        from adaptive_noise import texture_chance
        rotation['texture_chance']=guarded('surface texture random timing screen',lambda:texture_chance(rotation['surface_rotation'],noise_samples),{'status':'unavailable','reason':'Texture permutation screen did not complete.'})
    if rotation.get('local_click_scan'):
        rotation['local_click_scan'].pop('candidate_rows',None)
    if mode=='adaptive' and (rotation.get('surface_rotation') or rotation.get('event_rotation')):
        rotation['adaptive_noise_record_support']=any(v.get('source')=='Vinyl / Record' and v.get('certainty') in ('Likely','Clear') for v in source.get('supported_stages',[])) or bool((rotation.get('mechanical_interpretation') or {}).get('texture_record') or (rotation.get('mechanical_interpretation') or {}).get('event_record'))
    # Finalization adds display metrics only; the validated speed reference is unchanged.
    from forensics import shared_tuning
    tuning_summary=shared_tuning(analyzed,tuning_summary)
    guarded('Rumble comparison',lambda:select_low(rotation,source),None)
    guarded("Rumble speed comparison",lambda:compare_speed(rotation,speed),None)
    # Experimental groove diagnostics are retained in both the RPM card and
    # saved origin evidence, but do not change established origin/RPM scores.
    from groove_evidence import scan as scan_groove, surface_profile
    from disc_material import suspected_stages
    stages=suspected_stages(source)
    disc_present=bool(stages and any(s.get('source')=='Vinyl / Record' for s in stages))
    rotation['groove_diagnostics']=guarded('Groove echo and swish',lambda:scan_groove(path,metadata['input_rate'],material=disc_present),
        {'status':'unavailable','reason':'Optional groove scan did not complete.'})
    if disc_present:
        from disc_material import assess
        def compare_material():
            from evidence_ui import rotation_assessment
            view=rotation_assessment(rotation)
            rpm=None if view.get('clock_like') or view.get('conflict') or rotation.get('display_only_guess') else view.get('rpm')
            return assess(rotation['groove_diagnostics'].get('treble_profile'),stages,rpm)
        material=guarded('Disc material comparison',compare_material,{})
        source['disc_material']=material
    existing_surface=(analog_data.get('surface_scan') or {}).get('sections') or []
    rotation['groove_diagnostics']['surface_profile']=guarded('Surface noise profile',lambda:surface_profile(
        existing_surface or [dict(w.get('granular_disc') or {},start=start,duration_seconds=length)
            for w,(start,length) in zip(analyzed,analyzed_intervals) if w.get('granular_disc')],
        'Full-recording blocks' if existing_surface else 'Selected excerpts'),{})
    from analog_evidence import analog_card
    wear=analog_card(analog_data,source,surface,hiss,wow_summary,dropout)
    # Comparison-only: recover scattered matching timing candidates in strongly
    # separated music when the strict fit could not be established. No origin points.
    from provenance import sparse_phase_summary, scan_sparse_alignment
    phase_q=phase_summary.get('coherent_delay') or {}
    legacy_frames=(analog_data.get('alignment') or {}).get('frames',[])
    if metadata['channels']==2 and phase_q.get('status') not in ('stable','varying','aligned'):
        candidate=sparse_phase_summary(legacy_frames)
        if not candidate and mode=='adaptive' and any(abs(f.get('delay_ms',0))>=.10 and f.get('high_corr',0)-f.get('high_zero_corr',0)>=.10 for f in legacy_frames):
            candidate=guarded('Sparse provenance phase scan',lambda:scan_sparse_alignment(path,metadata['duration'],metadata['input_rate']),{})
        if candidate:wear['provenance_alignment']=candidate

    # The frequency response supports the source guess, not an independent origin.
    source["rotation_evidence"] = rotation
    source["frequency_clue"] = bandwidth
    source["analog_wear"] = wear
    source["channel_format"] = stereo
    rows=[
        ('Likely audio source',source),
        ('Analog wear / transport',wear),
        ('Vinyl rotation',rotation),
        ('Likely power system',electrical),
        ('Radio / TV signals',broadcast),
        ('FM stereo pilot',pilot),
        ('NDR-style 10 kHz dip',ndr),
        ('Disc surface noise',surface),
        ('Background hiss',hiss),
        ('Possible tape dropouts',dropout),
        ('Playback speed',speed),
        ('Pitch / musical tuning',tuning_summary),
        ('Musical tempo',rotation['musical_tempo']),
        ('Musical key',guarded('key summary',lambda:key_summary(analyzed),{})),
        ('Signal quality checks',guarded('signal summary',lambda:signal_summary(analyzed),{})),
        ('Wow and flutter',wow_summary),
        ('Stereo phase / delay',phase_summary),
        ('Audio bandwidth',bandwidth),
        ('Digital file history',metadata['file_history']),
        ('Embedded metadata',metadata['embedded_metadata']),
        ('RDS / RadioText',metadata['rds']),
        ('Stereo format',stereo),
        ('Spectral fingerprints',fingerprints),
    ]
    guarded("measured descriptions",lambda: enrich_findings(rows, analyzed, metadata, analyzed_intervals),None)
    # Retain the exact measured inputs for each concise origin section.
    source["test_findings"] = {key: item for key,item in rows if key in (
        "FM stereo pilot", "Radio / TV signals", "NDR-style 10 kHz dip",
        "RDS / RadioText", "Stereo phase / delay", "Stereo format")}
    source["test_findings"]["FM stereo reception"] = reception
    source["test_findings"]["Spectral fingerprints"] = fingerprints
    source["spectral_fingerprints"]=fingerprints
    metadata["full_scan_seconds"]=(fingerprints.get("metrics") or {}).get("scanned_seconds",0)
    if charts:
        def build_charts():
            from spectrograms import make_evidence_charts
            result=make_evidence_charts(plot_sections, rows, metadata["input_rate"])
            if electrical.get('metrics',{}).get('method')=='full-file harmonic comb':
                from mains_comb import render_full_spectrogram
                full=guarded('whole-file hum chart',lambda:render_full_spectrogram(path,electrical),None)
                if full and len(full['image_base64'])<=400000:
                    result.setdefault('Likely power system',[]).append(full)
            return result
        metadata["spectrograms"] = guarded("evidence graphs", build_charts,{})
        if any(issue.startswith("evidence graphs:") for issue in optional_issues):
            metadata["graph_warning"] = "Some evidence graphs could not be drawn. Measurements are still available."
        plot_sections.clear()  # Do not preserve decoded audio beyond this call.
    total=time.perf_counter()-started
    timings["Other processing"]=max(0.,total-sum(timings.values()))
    metadata["analysis_timing"]={"total_seconds":round(total,2),"stages":[{"stage":k,"seconds":round(v,2)} for k,v in sorted(timings.items(),key=lambda kv:-kv[1])]}
    LOGGER.warning("Analysis timing %.2fs: %s",total,", ".join(f"{k} {v:.2f}s" for k,v in sorted(timings.items(),key=lambda kv:-kv[1])[:6]))
    metadata["nonfatal_issues"] = optional_issues
    metadata["analyzer_version"] = ANALYZER_VERSION
    metadata["notch_detector_version"] = NOTCH_DETECTOR_VERSION
    metadata["ndr_screening"] = [
        {"start_seconds": round(start, 1),
         "centre_hz": (measure or {}).get("freq"),
         "depth_db": (measure or {}).get("depth_db"),
         "qualifying": bool(measure and measure.get("possible"))}
        for (start, _), measure in zip(analyzed_intervals, (w.get("ndr") for w in analyzed))
    ]
    metadata["analyzed_seconds"] = round(analyzed_seconds, 1)
    metadata["sampled_intervals"] = [{"start_seconds": round(a, 2), "duration_seconds": round(b, 2)} for a,b in analyzed_intervals]
    metadata["file_size_bytes"] = path.stat().st_size
    metadata["diagnostics"] = diag
    metadata.pop("stream_tags", None)
    metadata.pop("format_tags", None)
    return rows, metadata

def analyze(data: bytes, filename: str, *, charts=False, mode="adaptive"):
    """Bytes-oriented API wrapper; temporary file is always removed."""
    ext = Path(filename).suffix.lower()
    if ext not in EXTENSIONS:
        raise ValueError("Upload MP3, MPEG audio, WAV, FLAC, OGG or M4A audio.")
    if len(data) > MAX_BYTES:
        raise ValueError("Maximum file size is 100 MB.")
    with tempfile.TemporaryDirectory(prefix="audiocheck_") as tempdir:
        path = Path(tempdir) / ("upload" + ext)
        path.write_bytes(data)
        return analyze_path(path, filename, charts=charts, mode=mode)
