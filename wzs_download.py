"""Extract user-supplied WatZatSong playback links. No network access."""
from dataclasses import dataclass
from html import unescape
from html.parser import HTMLParser
from urllib.parse import urlsplit, urljoin, urlunsplit
from wzs_import import validate, ImportErrorWZS, CLOUD_MEDIA

MAX_SOURCE = 2_000_000
BASE = 'https://www.watzatsong.com/'

@dataclass(frozen=True)
class DownloadLink:
    url: str
    original: str
    sample_id: str | None

class PlayerParser(HTMLParser):
    def __init__(self):
        super().__init__(); self.players = []; self.canonical = []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        classes = set((a.get('class') or '').split())
        if {'play', 'sample-box-actions-play'} <= classes and a.get('sample'):
            self.players.append((a['sample'], a.get('sample_id') or a.get('sample\\_id'), 'play-focus' in classes))
        if tag == 'link' and 'canonical' in (a.get('rel') or '').split() and a.get('href'):
            self.canonical.append(a['href'])

def page_id(page_url):
    validate(page_url, 'page')
    return urlsplit(page_url).path.rsplit('/', 1)[-1][:-5]

def source_address(page_url):
    page_id(page_url.strip())
    return 'view-source:' + page_url.strip()

def extract_download(source, page_url=''):
    if len(source) > MAX_SOURCE:
        raise ImportErrorWZS('Source is too large. Copy just the playback button section.')
    source = source.strip(); page_url = page_url.strip()
    expected = page_id(page_url) if page_url else None
    if not source:
        raise ImportErrorWZS('Paste the page source or a direct MP3 address.')
    if source.startswith('https://') and not any(c.isspace() for c in source):
        validate(source, 'media')
        original, sid = source, None
    else:
        parser = PlayerParser(); parser.feed(source); parser.close()
        if not parser.players and '&lt;' in source:
            parser = PlayerParser(); parser.feed(unescape(source)); parser.close()
        canonical_ids = set()
        for u in parser.canonical:
            try: canonical_ids.add(page_id(urljoin(BASE, u)))
            except (ImportErrorWZS, ValueError): continue
        if expected and canonical_ids and canonical_ids != {expected}:
            raise ImportErrorWZS('Copied source belongs to a different sample page.')
        if not expected and len(canonical_ids) == 1:
            expected = next(iter(canonical_ids))
        players = parser.players
        if expected:
            players = [p for p in players if p[1] == expected or (not p[1] and canonical_ids == {expected})]
        if not players:
            raise ImportErrorWZS('No matching playback button found. Copy the full source or the playback button containing sample= and sample_id=.')
        primary = [p for p in players if p[2]]
        candidates = set()
        for value, sid, _ in primary or players:
            try:
                url = urljoin(page_url or BASE, value)
            except ValueError as exc:
                raise ImportErrorWZS('Invalid playback URL in copied source.') from exc
            validate(url, 'media')
            if sid and (not sid.isascii() or not sid.isdecimal() or len(sid)>12):
                raise ImportErrorWZS('Invalid sample ID in the copied source.')
            candidates.add((url, sid or expected))
        if len(candidates) != 1:
            raise ImportErrorWZS('Multiple playback links found. Copy only the desired sample button.')
        original, sid = candidates.pop()
    parts = urlsplit(original)
    # The current cloud URL uses a bare numeric cache parameter; preserve the
    # original as an alternative if a parameter-free link is not accepted.
    clean = urlunsplit(parts._replace(query='')) if CLOUD_MEDIA.fullmatch(parts.path) else original
    return DownloadLink(clean, original, sid)
