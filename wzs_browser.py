"""User-initiated browser CORS transfer; never fetches from the server."""
import base64
import binascii
from pathlib import Path
from wzs_import import MAX_AUDIO, validate, inspect_audio, ImportErrorWZS, analyze_sample

_COMPONENT = None


def browser_picker(*, key):
    global _COMPONENT
    if _COMPONENT is None:
        from streamlit.components.v1 import declare_component
        frontend = Path(__file__).resolve().parent / 'wzs_browser_component'
        if not (frontend / 'index.html').is_file():
            raise RuntimeError('Browser importer frontend missing.')
        _COMPONENT = declare_component('audiocheq_wzs_browser', path=str(frontend))
    return _COMPONENT(key=key, max_bytes=MAX_AUDIO, default=None)


def analyze_browser_payload(payload, log, analyzer, *, mode='standard'):
    if not isinstance(payload, dict) or payload.get('kind') != 'wzs_audio' or payload.get('authorized') is not True:
        raise ImportErrorWZS('Browser transfer incomplete or authorization missing.')
    url, size, encoded = payload.get('url'), payload.get('size'), payload.get('data')
    if not isinstance(url, str):
        raise ImportErrorWZS('Missing sample URL.')
    validate(url, 'media')
    if type(size) is not int or not 0 < size <= MAX_AUDIO:
        raise ImportErrorWZS('Invalid browser transfer size (maximum 12 MB).')
    if not isinstance(encoded, str) or len(encoded) != 4 * ((size + 2) // 3):
        raise ImportErrorWZS('Invalid browser transfer length.')
    try:
        data = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error):
        raise ImportErrorWZS('Invalid browser transfer encoding.') from None
    if len(data) != size:
        raise ImportErrorWZS('Browser transfer size mismatch.')
    sample = inspect_audio(data, url, url)
    log.append(f'Browser supplied {size:,} MP3 bytes; server did not request WatZatSong.')
    return analyze_sample(sample, log, analyzer, mode=mode, transport='browser')
