'use strict';
// Ordinary CORS request only. No credentials, proxies, redirects or retries.
function validateMedia(raw) {
  if (typeof raw !== 'string' || raw.length > 2048 || /[\s\x00-\x1f]/.test(raw)) throw new Error('Invalid URL.');
  const match = /^https:\/\/(?:www\.)?watzatsong\.com(\/[^?#]+)(?:\?([0-9]{1,15}))?$/i.exec(raw);
  if (!match) throw new Error('Use a direct HTTPS WatZatSong MP3 URL.');
  const path = match[1], query = match[2];
  const cloud = /^\/cloud\/media\/samples\/[a-fA-F0-9]{32}\.mp3$/.test(path);
  const legacy = /^\/uploads\/samples\/(?:[A-Za-z0-9_-]+\/)*[A-Za-z0-9_.-]+\.mp3$/i.test(path);
  if (!(cloud || (legacy && !query))) throw new Error('Use an approved direct WatZatSong MP3 URL, not a song page.');
  return raw;
}
async function fetchSample(raw, limit, fetcher = fetch) {
  const url = validateMedia(raw);
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 25000);
  try {
    const response = await fetcher(url, {method:'GET',mode:'cors',credentials:'omit',redirect:'error',cache:'no-store',signal:controller.signal});
    if (response.type === 'opaque') throw new Error('Browser cannot read this response (CORS).');
    if (response.status !== 200) throw new Error('HTTP '+response.status+': retrieval stopped. No retry attempted.');
    const type = (response.headers.get('content-type') || '').toLowerCase();
    if (/html|json|text\//.test(type)) throw new Error('Endpoint returned text rather than audio.');
    const length = response.headers.get('content-length');
    if (length && Number(length) > limit) throw new Error('Sample exceeds 12 MB.');
    if (!response.body || !response.body.getReader) throw new Error('Streaming response unavailable in this browser.');
    const reader = response.body.getReader();
    const chunks = []; let size = 0;
    try {
      for (;;) {
        const {done,value} = await reader.read();
        if (done) break;
        size += value.byteLength;
        if (size > limit) { controller.abort(); throw new Error('Sample exceeds 12 MB.'); }
        chunks.push(value);
      }
    } finally { reader.releaseLock(); }
    if (!size) throw new Error('Empty media response.');
    return {url,size,blob:new Blob(chunks,{type:'audio/mpeg'})};
  } catch (e) {
    if (e.name === 'AbortError') throw new Error('Browser request timed out or was aborted. No retry attempted.');
    if (e instanceof TypeError) throw new Error('Browser request failed: CORS, network, or a blocked redirect. The browser does not expose the HTTP status. No retry attempted.');
    throw e;
  } finally { clearTimeout(timer); }
}
if (typeof module !== 'undefined') module.exports = {validateMedia,fetchSample};
