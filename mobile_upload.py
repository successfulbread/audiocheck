"""Alternative, bounded upload via Streamlit's bidirectional component API.

No file uploader HTTP endpoint, third-party storage, remote script, or new
service is used. The browser posts a JSON value over Streamlit's session
connection. The selected file is not added to the report or app session state.
"""
from __future__ import annotations

import base64
import binascii
from pathlib import Path

from upload_runtime import ALLOWED_SUFFIXES, _looks_like_audio

MOBILE_MAX_BYTES = 12 * 1024 * 1024
_COMPONENT = None


def mobile_picker(*, key: str):
    # Lazy registration: standard uploads still work even if the frontend
    # assets were omitted during deployment.
    global _COMPONENT
    if _COMPONENT is None:
        from streamlit.components.v1 import declare_component
        frontend = Path(__file__).resolve().parent / 'mobile_uploader'
        if not (frontend / 'index.html').is_file():
            raise RuntimeError('Mobile uploader frontend is missing.')
        _COMPONENT = declare_component('audiocheq_mobile_uploader', path=str(frontend))
    return _COMPONENT(key=key, max_bytes=MOBILE_MAX_BYTES, default=None)


def write_mobile_upload(payload, directory, max_bytes=MOBILE_MAX_BYTES):
    """Validate untrusted component JSON and write bounded blocks to a fixed path.

    Browser MIME declarations are intentionally not trusted: Android file
    providers sometimes label valid recordings generically. Require an
    allowed suffix, matching container signature, and then the existing
    engine's actual audio probe/decoding and duration checks.
    """
    if not isinstance(payload, dict) or payload.get('kind') != 'audio':
        raise ValueError('Mobile transfer was incomplete. Please choose the file again.')
    size = payload.get('size')
    name = payload.get('name')
    encoded = payload.get('data')
    limit = min(max_bytes, MOBILE_MAX_BYTES)
    if type(size) is not int or not 0 < size <= limit:
        raise ValueError('The selected file exceeds the 12 MB upload limit, is empty, or has an invalid size. Choose a smaller supported audio file.')
    if not isinstance(name, str) or not 1 <= len(name) <= 255:
        raise ValueError('Invalid audio filename.')
    # Never use an uploaded filename as a filesystem path.
    name = name.replace('\\', '/').split('/')[-1]
    if not name or any(ord(c) < 32 or ord(c) == 127 for c in name):
        raise ValueError('Invalid audio filename.')
    suffix = Path(name).suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise ValueError('Unsupported file type. Choose MP3, WAV, FLAC, OGG, OPUS, M4A or WebM audio.')
    expected_length = 4 * ((size + 2) // 3)
    if not isinstance(encoded, str) or len(encoded) != expected_length:
        raise ValueError('Mobile transfer length did not match the selected file. Please retry.')
    # Each block boundary is a multiple of four base64 characters. Reject
    # padding inside the stream so a forged size cannot hide trailing data.
    pad = (3 - size % 3) % 3
    if pad and not encoded.endswith('=' * pad):
        raise ValueError('Invalid mobile transfer encoding.')
    if encoded.find('=', 0, len(encoded) - pad) != -1:
        raise ValueError('Invalid mobile transfer encoding.')
    path = Path(directory) / ('upload' + suffix)
    written = 0
    try:
        with path.open('xb') as output:
            for offset in range(0, len(encoded), 256 * 1024):
                block = base64.b64decode(encoded[offset:offset + 256 * 1024], validate=True)
                written += len(block)
                if written > size:
                    raise ValueError('Mobile transfer was larger than declared.')
                output.write(block)
        if written != size or not _looks_like_audio(path):
            raise ValueError('The selected file does not match a supported audio format, or the transfer is incomplete.')
    except (ValueError, binascii.Error, UnicodeError):
        path.unlink(missing_ok=True)
        raise ValueError('Mobile transfer rejected: invalid audio signature or incomplete/corrupt data. Try a supported audio file.') from None
    except OSError:
        path.unlink(missing_ok=True)
        raise
    return path, name
