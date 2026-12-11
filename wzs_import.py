"""Single-sample retrieval experiment; no cookies, scraping loops or bypasses."""
from dataclasses import dataclass
from html.parser import HTMLParser
from urllib.parse import urlsplit, urljoin
from io import BytesIO
import re, time, hashlib, threading
import requests
from mutagen.mp3 import MP3
from mutagen import MutagenError

HOSTS = {'www.watzatsong.com', 'watzatsong.com'}
PAGE = re.compile(r'/[a-z]{2}/name-that-tune/[0-9]{1,12}\.html')
MEDIA = re.compile(r'/uploads/samples/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_.-]+\.mp3', re.I)
CLOUD_MEDIA = re.compile(r'/cloud/media/samples/[A-Fa-f0-9]{32}\.mp3')
MAX_AUDIO = 12_000_000
MAX_PAGE = 2_000_000
DEFAULT_AGENT = "AudioCheQ-WatZatSong-Personal-Pilot/0.1"
COMPAT_AGENT = "Mozilla/5.0 (Android 14; Mobile; rv:128.0) Gecko/128.0 Firefox/128.0 AudioCheQ/3.4.9"
class ImportErrorWZS(Exception): pass

def validate(url, kind=None):
    if len(url) > 2048 or any(c.isspace() or ord(c)<32 for c in url):
        raise ImportErrorWZS('Invalid URL.')
    try: p = urlsplit(url)
    except ValueError as e: raise ImportErrorWZS('Invalid URL.') from e
    if p.scheme != 'https' or p.netloc.lower() not in HOSTS or p.fragment:
        raise ImportErrorWZS('Only HTTPS WatZatSong page or sample URLs on approved hosts are allowed.')
    found = 'page' if PAGE.fullmatch(p.path) else 'media' if MEDIA.fullmatch(p.path) or CLOUD_MEDIA.fullmatch(p.path) else None
    if not found or (kind and found != kind):
        raise ImportErrorWZS('Unrecognized WatZatSong page or MP3 sample path.')
    if p.query and not (CLOUD_MEDIA.fullmatch(p.path) and re.fullmatch(r'[0-9]{1,15}', p.query)):
        raise ImportErrorWZS('Only a bare numeric query parameter on a cloud MP3 sample is allowed.')
    return found

class SampleParser(HTMLParser):
    def __init__(self):
        super().__init__(); self.primary=[]; self.play=[]; self.audio=[]
    def handle_starttag(self, tag, attrs):
        a=dict(attrs); classes=set((a.get('class') or '').split()); sample=a.get('sample')
        if sample and {'play','sample-box-actions-play'} <= classes:
            self.play.append(sample)
            if {'play-focus','sample-box-actions-play2','sample-box-actions-big'} <= classes:
                self.primary.append(sample)
        if tag in ('audio','source') and a.get('src'):
            self.audio.append(a['src'])

def extract_sample(html, page_url):
    p=SampleParser(); p.feed(html)
    for group in (p.primary,p.play,p.audio):
        if not group: continue
        candidates=set()
        for v in group:
            try:
                url=urljoin(page_url,v); validate(url,'media'); candidates.add(url)
            except ImportErrorWZS: continue
        if len(candidates)==1: return candidates.pop()
        if len(candidates)>1: raise ImportErrorWZS('Multiple samples found; refusing to choose the wrong recording.')
        raise ImportErrorWZS('Player found, but its sample host or path is not approved.')
    raise ImportErrorWZS('No supported audio link in HTML. The player may require JavaScript, login, or a different media endpoint.')

class RateGate:
    def __init__(self): self.lock=threading.Lock(); self.next=0
    def acquire(self):
        with self.lock:
            now=time.monotonic()
            if now < self.next: raise ImportErrorWZS('Rate limit: wait 30 seconds between retrieval attempts on this server.')
            self.next=now+30
GATE=RateGate()

def fetch(session,url,kind,limit,log,*,follow_redirects=True):
    deadline=time.monotonic()+25
    for i in range(3):
        validate(url,kind)
        try:
            with session.get(url,timeout=(5,8),stream=True,allow_redirects=False) as r:
                log.append(f'{kind}: HTTP {r.status_code} | {r.headers.get("Content-Type","unknown")}')
                if r.status_code in (301,302,303,307,308):
                    if not follow_redirects: raise ImportErrorWZS('Diagnostic request returned a redirect; no further request attempted.')
                    if not r.headers.get('Location'): raise ImportErrorWZS('Redirect without destination.')
                    url=urljoin(url,r.headers['Location']); validate(url,kind); continue
                if r.status_code in (401,403,429,503):
                    raise ImportErrorWZS(f'HTTP {r.status_code}: access restricted or service unavailable. No bypass or automatic retry attempted.')
                if r.status_code != 200: raise ImportErrorWZS(f'HTTP {r.status_code}: retrieval unsuccessful.')
                ct=r.headers.get('Content-Type','').lower()
                if kind=='page' and 'html' not in ct: raise ImportErrorWZS('Page did not return HTML.')
                if kind=='media' and ('html' in ct or 'json' in ct or 'text/' in ct): raise ImportErrorWZS('Media endpoint returned text, not audio.')
                length=r.headers.get('Content-Length','')
                if length.isdigit() and int(length)>limit: raise ImportErrorWZS('Response exceeds size limit.')
                buf=bytearray()
                for chunk in r.iter_content(65536):
                    if time.monotonic()>deadline: raise ImportErrorWZS('Retrieval exceeded time limit.')
                    buf.extend(chunk)
                    if len(buf)>limit: raise ImportErrorWZS('Response exceeds size limit.')
                return bytes(buf),url
        except requests.RequestException as e:
            raise ImportErrorWZS(f'Network request failed ({type(e).__name__}).') from e
    raise ImportErrorWZS('Too many redirects.')

@dataclass
class Sample:
    source: str
    media: str
    audio: bytes
    seconds: float
    rate: int
    channels: int
    bitrate: int
    sha256: str

def inspect_audio(data, source, media):
    try: info=MP3(BytesIO(data)).info
    except (MutagenError, ValueError, EOFError) as e: raise ImportErrorWZS('Retrieved bytes are not a readable MP3.') from e
    if not 0<info.length<=300: raise ImportErrorWZS('Sample exceeds five-minute duration limit or has invalid duration.')
    return Sample(source,media,data,info.length,info.sample_rate,info.channels,info.bitrate,hashlib.sha256(data).hexdigest())

def retrieve(url,log,*,agent_test=False):
    url=url.strip(); kind=validate(url)
    if agent_test and kind != 'media':
        raise ImportErrorWZS('User-Agent diagnostic requires a direct WatZatSong MP3 URL.')
    GATE.acquire()
    with requests.Session() as s:
        s.trust_env=False
        s.headers.update({'User-Agent':COMPAT_AGENT if agent_test else DEFAULT_AGENT,'Accept':'*/*'})
        log.append('User-Agent: '+s.headers['User-Agent'])
        if kind=='page':
            raw,final=fetch(s,url,'page',MAX_PAGE,log)
            media=extract_sample(raw.decode('utf-8',errors='replace'),final)
            log.append('Found a unique allowed MP3 link in HTML.')
        else: media=url
        data,final=fetch(s,media,'media',MAX_AUDIO,log,follow_redirects=not agent_test)
        return inspect_audio(data,url,final)


def analyze_import(url, log, analyzer, *, mode='standard', agent_test=False):
    """Fetch the served MP3 and use the ordinary bytes analysis entry point.

    Only measurements and source provenance are returned, not audio bytes.
    The analyzer is responsible for its temporary-file cleanup.
    """
    if mode not in ('standard', 'deep'):
        raise ValueError('Unknown analysis mode')
    sample = retrieve(url, log, agent_test=True) if agent_test else retrieve(url, log)
    return analyze_sample(sample, log, analyzer, mode=mode)


def analyze_sample(sample, log, analyzer, *, mode='standard', transport='server'):
    if mode not in ('standard', 'deep'):
        raise ValueError('Unknown analysis mode')
    page = urlsplit(sample.source).path
    match = PAGE.fullmatch(page)
    name = ('WatZatSong ' + page.rsplit('/', 1)[-1][:-5] + '.mp3'
            if match else 'WatZatSong sample.mp3')
    log.append('MP3 validated; starting the normal AudioCheQ analyzer.')
    rows, meta = analyzer(sample.audio, name, charts=True, mode=mode)
    meta['watzatsong_import'] = {
        'source_url': sample.source, 'media_url': sample.media,
        'sample_rate': sample.rate, 'bitrate': sample.bitrate,
        'channels': sample.channels, 'size_bytes': len(sample.audio),
        'duration': sample.seconds, 'sha256': sample.sha256,
    }
    if transport == 'browser':
        meta['watzatsong_import']['transport'] = 'browser'
    log.append('Audio analysis completed.')
    return rows, meta, name


def import_notes(meta):
    """Warnings for both live and frozen reports; do not change engine scores."""
    source = meta.get('watzatsong_import')
    if not source:
        return []
    notes = [
        'Analyzed the MP3 served by WatZatSong, without additional re-encoding by AudioCheQ. It may differ from the original upload.',
        'Website compression or resampling can create spectral cutoffs, alter metadata and obscure analog fingerprints. A bandwidth cutoff alone is not proof of FM/AM reception; interpret Origins accordingly.',
    ]
    if source.get('transport') == 'browser':
        notes.append('MP3 bytes supplied by the user browser; the server did not independently verify their source. No additional re-encoding by AudioCheQ.')
    if source.get('sample_rate', 0) <= 38000:
        notes.append('The served sample rate is too low to reliably assess a 19 kHz FM stereo pilot. Its absence is not evidence against FM reception.')
    if source.get('duration', 0) < 60:
        notes.append('This short sample may limit repetition, persistence and origin measurements.')
    return notes
