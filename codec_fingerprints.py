"""Beta codec/filter comparison. Measurements are not source probabilities."""
from functools import lru_cache
from pathlib import Path
import json
import numpy as np

# MPEG-1 Layer III long-block upper scalefactor band boundary, in MDCT bins.
# LAME 3.99.5 quantize_pvt.c sfBandIndex; ISO MPEG-1 table B.8.
SFB21 = {44100: 418, 48000: 384, 32000: 550}

@lru_cache(maxsize=1)
def references():
    try:
        return json.loads(Path(__file__).with_name('codec_reference.json').read_text())['profiles']
    except (OSError, ValueError, KeyError):
        return []


def compare_codec(response, metadata):
    edge=response.get('fm_edge_khz')
    if edge is None: return {}
    rate=metadata.get('input_rate'); codec=str(metadata.get('codec','')).lower()
    rows=[v for v in response.get('excerpt_measurements',[]) if v.get('short_frames_usable',0)>0]
    n=len(rows); frames=sum(v['short_frames_usable'] for v in rows)
    spans=[v['short_edge_span_khz'] for v in rows if v.get('short_edge_span_khz') is not None]
    holeframes=sum(v.get('spectral_hole_frames',0) for v in rows)
    recover=sum(v.get('upper_recovery_frames',0) for v in rows)
    stable=sum(v.get('short_frames_with_edge',0) for v in rows)
    widths=[v['transition_width_khz'] for v in rows if v.get('transition_width_khz') is not None]
    band=rate*SFB21[rate]/1152000 if codec=='mp3' and rate in SFB21 else None
    aligned=bool(band is not None and abs(edge-band)<=.26 and response.get('sharp_sections',0)>=2 and rate/2000>=edge+1.5)
    # Match the observed stored-file frequency, not a speed-adjusted source edge.
    variable=int(sum(v.get('short_frames_with_edge',0)>=5 and (v.get('short_edge_span_khz') or 0)>=.75 for v in rows))
    gaps=int(sum(v.get('spectral_hole_frames',0)>=max(3,.2*v['short_frames_usable']) for v in rows))
    adaptive=bool(codec in ('mp3','aac','opus','vorbis') and variable>=2 and gaps>=2 and frames>=15)
    # Reference similarity is descriptive, not independent proof of encoding.
    bitrate=response.get('codec_bitrate_kbps'); matches=[]
    for p in references():
        if p['codec']!=codec or p['sample_rate']!=rate or p.get('edge_khz') is None:continue
        if abs(p['edge_khz']-edge)>.5:continue
        if bitrate and abs(p['bitrate_kbps']-bitrate)>max(35,.35*bitrate):continue
        matches.append(p)
    def distance(p):
        # Edge/bitrate screen followed by coarse shape similarity. The
        # synthetic corpus is not representative enough to assign probabilities.
        value=abs(p['edge_khz']-edge)+(abs(p['bitrate_kbps']-bitrate)/100 if bitrate else 0)
        if widths and p.get('transition_width_khz') is not None:value+=.2*abs(p['transition_width_khz']-float(np.median(widths)))
        if spans and p.get('edge_span_khz') is not None:value+=.1*abs(p['edge_span_khz']-float(np.median(spans)))
        if frames and p.get('usable_frames'):value+=.2*abs((p.get('hole_frames') or 0)/p['usable_frames']-holeframes/frames)
        return value
    matches.sort(key=distance)
    if aligned: finding='MP3 upper scalefactor-band alignment; encoding can explain this edge even below the declared filter.'
    elif adaptive: finding='Repeated moving edges and spectral gaps are compatible with adaptive lossy encoding.'
    elif matches: finding='Similar edge in controlled encoder reference; filtering remains ambiguous.'
    else: finding='No specific codec pattern established; a fixed edge can be broadcast or digital filtering.'
    return {'finding':finding,'sfb21_khz':round(band,3) if band is not None else None,'sfb21_aligned':aligned,'adaptive_codec_candidate':adaptive,
            'usable_frames':frames,'edge_frames':stable,'hole_frames':holeframes,'upper_recovery_frames':recover,
            'variable_excerpts':variable,'gap_excerpts':gaps,'tested_excerpts':n,
            'median_edge_span_khz':round(float(np.median(spans)),2) if spans else None,
            'median_transition_width_khz':round(float(np.median(widths)),2) if widths else None,
            'reference_matches':[{'setting':p['setting'],'signal':p['signal'],'edge_khz':p['edge_khz'],'bitrate_kbps':p['bitrate_kbps']} for p in matches[:3]]}
