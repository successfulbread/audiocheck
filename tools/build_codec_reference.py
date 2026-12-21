"""Offline synthetic reference generator; no runtime encoding or new dependencies.
Run from repository root: python tools/build_codec_reference.py
"""
import json, subprocess, tempfile, sys
from pathlib import Path
import numpy as np
from scipy import signal
from scipy.io import wavfile
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from analyzer import _bandwidth_window

def run(*args):return subprocess.check_output(args,stderr=subprocess.DEVNULL)

def main():
    rng=np.random.default_rng(322); fs=44100; t=np.arange(fs*12)/fs
    x=rng.normal(size=(len(t),2)); x=signal.lfilter([1],[1,-.65],x,axis=0)
    y=x*(.2+.8*np.sin(2*np.pi*.7*t)**2)[:,None]+.4*np.column_stack([np.sin(2*np.pi*330*t),np.sin(2*np.pi*440*t)])
    profiles=[]
    settings=[('mp3','libmp3lame',f'VBR V{q}',['-q:a',str(q)],'mp3') for q in (0,2,3,4,5,7)]
    settings += [('mp3','libmp3lame',f'CBR {b}',['-b:a',f'{b}k'],'mp3') for b in (96,128,160,192,320)]
    settings += [(c,e,f'{b} kbps',['-b:a',f'{b}k'],ext) for c,e,ext in [('aac','aac','m4a'),('opus','libopus','opus'),('vorbis','libvorbis','ogg')] for b in (64,128,192)]
    settings += [('mp3','libmp3lame','VBR V4 / 16 kHz lowpass',['-q:a','4','-cutoff','16000'],'mp3')]
    with tempfile.TemporaryDirectory() as d:
        d=Path(d)
        for kind,audio in [('broadband',x),('modulated broadband',y)]:
            wav=d/'source.wav'; wavfile.write(wav,fs,(audio/np.max(np.abs(audio))*.75).astype('float32'))
            for codec,encoder,setting,args,ext in settings:
                out=d/('encoded.'+ext)
                run('ffmpeg','-v','error','-y','-i',str(wav),'-c:a',encoder,*args,str(out))
                info=json.loads(run('ffprobe','-v','error','-show_streams','-show_format','-of','json',str(out)))
                st=info['streams'][0]; rate=int(st['sample_rate']); bitrate=round(float(st.get('bit_rate') or info['format']['bit_rate'])/1000)
                raw=run('ffmpeg','-v','error','-i',str(out),'-ac','2','-ar','44100','-f','f32le','-')
                samples=np.frombuffer(raw,np.float32).reshape(-1,2)
                m=_bandwidth_window(samples,rate) or {}
                profiles.append({'codec':codec,'encoder':encoder,'setting':setting,'signal':kind,'sample_rate':rate,'bitrate_kbps':bitrate,'edge_khz':m.get('fm_edge_khz'),'extended_edge_khz':m.get('extended_edge_khz'),'drop_db':m.get('fm_edge_drop_db'),'transition_width_khz':m.get('transition_width_khz'),'edge_span_khz':m.get('short_edge_span_khz'),'hole_frames':m.get('spectral_hole_frames'),'usable_frames':m.get('short_frames_usable')})
    data={'description':'Synthetic broadband references only; absence of a match is not evidence of FM. Actual output sample rates and bitrates are recorded. Not a validated classifier.', 'ffmpeg':run('ffmpeg','-version').decode().splitlines()[0],'profiles':profiles}
    (ROOT/'codec_reference.json').write_text(json.dumps(data,indent=2)+'\n')
    print(len(profiles),'profiles;',sum(p['edge_khz'] is not None for p in profiles),'FM-range edges')
if __name__=='__main__':main()
