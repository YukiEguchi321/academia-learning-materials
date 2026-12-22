"""Single-model Gemini Developer API transport. Cache each paid response before use."""
import time
from zoneinfo import ZoneInfo
from datetime import timedelta
import base64
import hashlib
import io
import json
import math
from email.utils import parsedate_to_datetime
import os
from pathlib import Path
import re
import tempfile
import wave
from datetime import datetime, timezone
from email.message import Message
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener

def key(lang, text):
    return _sha((lang+text).encode())[:24]


MODEL = 'gemini-3.8-flash-lite-tts'
VOICE = 'Charon'
RATE = 24000
ENDPOINTS = {
    'developer': f'https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent',
}
STYLE = {
    'ja': ('Explain clearly in Japanese for a middle school geography class. '
           'Speak at a measured conversational pace. Read each paragraph exactly once, '
           'in order, with 1.5 seconds of silence between paragraphs. '
           'Use a shorter pause between sentences within a paragraph. Do not add any words.')
}
MAX_BYTES = 20 * 1024 * 1024


class RecordingError(Exception):
    """Only use controlled messages here. Do not expose response bodies or headers."""


class Throttled(RecordingError):
    def __init__(self, response):
        super().__init__('HTTP 429')
        delays = [0]
        self.daily = False
        header = (response.headers or {}).get('Retry-After', '')
        if header:
            try:
                delays.append(int(header) if header.isdecimal() else
                              (parsedate_to_datetime(header) - datetime.now(timezone.utc)).total_seconds())
            except (TypeError, ValueError, OverflowError):
                pass
        try:
            details = json.loads(response.read(65536))['error']['details']
            for item in details:
                delay = item.get('retryDelay', '')
                if re.fullmatch(r'[0-9]{1,9}(?:[.][0-9]+)?s', delay):
                    delays.append(float(delay[:-1]))
                for violation in item.get('violations', []):
                    self.daily |= 'PerDay' in violation.get('quotaId', '')
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass
        self.delay = math.ceil(max(delays))


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _now():
    return datetime.now(timezone.utc).isoformat()


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _body(c):
    lang, text = c['lang'], c['voice']
    if not text.strip() or c['audio'] != key(lang, text):
        raise RecordingError('Invalid recording plan')
    # Only send the spoken line; never attach the page, captions, or metadata.
    return json.dumps({
        'contents': [{'role': 'user', 'parts': [{
            'text': text, 'speechMetadata': {'style': STYLE[lang]},
        }]}],
        'generationConfig': {
            'responseModalities': ['AUDIO'],
            'speechConfig': {'voiceConfig': {'voice': VOICE}},
        },
    }, ensure_ascii=False, separators=(',', ':')).encode()


def _post(body, endpoint, api_key):
    req = Request(ENDPOINTS[endpoint], data=body, headers={
        'Content-Type': 'application/json', 'x-goog-api-key': api_key,
    })
    try:
        with build_opener(NoRedirect()).open(req, timeout=360) as response:
            if response.status != 200 or response.geturl() != req.full_url:
                raise RecordingError('Unexpected HTTP response')
            raw = response.read(MAX_BYTES + 1)
    except HTTPError as exc:
        if exc.code == 429:
            with exc:
                raise Throttled(exc) from None
        exc.close()
        raise RecordingError(f'HTTP {exc.code}') from None
    if len(raw) > MAX_BYTES:
        raise RecordingError('Unexpected response size')
    return json.loads(raw)


def _match_model(version):
    # Reject preview/other variants. Permit an exact model or its numbered release.
    return isinstance(version, str) and re.fullmatch(
        rf'(?:(?:publishers/google/)?models/)?{re.escape(MODEL)}(?:-[0-9]{{3}})?', version
    ) is not None


def _pcm(wav):
    with wave.open(io.BytesIO(wav), 'rb') as w:
        if (w.getframerate(), w.getnchannels(), w.getsampwidth()) != (RATE, 1, 2):
            raise RecordingError('Expected 24 kHz mono PCM16 WAV')
        frames = w.getnframes()
        data = w.readframes(frames)
        if len(data) != frames * 2 or not data or not any(data):
            raise RecordingError('Empty, silent or truncated WAV')
        return data


def _decode(result):
    for field in ('modelVersion', 'model'):
        if field in result and not _match_model(result[field]):
            raise RecordingError('Unexpected model metadata')
    for field in ('voice', 'voiceName'):
        if field in result and result[field] != VOICE:
            raise RecordingError('Unexpected voice metadata')
    candidate, = result['candidates']
    if candidate.get('finishReason', 'STOP') != 'STOP':
        raise RecordingError('Audio generation incomplete')
    part, = candidate['content']['parts']
    inline = part['inlineData']
    raw = base64.b64decode(inline['data'], validate=True)
    mime = Message()
    mime['Content-Type'] = inline['mimeType']
    if mime.get_content_type() in ('audio/wav', 'audio/x-wav', 'audio/wave'):
        raw = _pcm(raw)
    elif (mime.get_content_type() not in ('audio/l16', 'audio/pcm')
          or mime.get_param('rate') != str(RATE)
          or mime.get_param('channels', '1') != '1'
          or mime.get_param('codec', 'pcm').lower() not in ('pcm', 'pcm_s16le')):
        raise RecordingError('Unexpected PCM type or sample rate')
    if len(raw) % 2 or not any(raw):
        raise RecordingError('Empty, silent or malformed PCM')
    out = io.BytesIO()
    with wave.open(out, 'wb') as w:
        w.setparams((1, 2, RATE, 0, 'NONE', 'not compressed'))
        w.writeframes(raw)
    return out.getvalue()


def _identity(c):
    return dict(audio=c['audio'], lang=c['lang'], model=MODEL, voice=VOICE,
                rate=RATE, channels=1, request_sha256=_sha(_body(c)))


def ready(c, folder):
    """Read-only readiness check. Verify the exact request, receipt, and audio."""
    try:
        expected = _identity(c)
        base = folder / c['audio']
        receipt = json.loads(base.with_suffix('.json').read_bytes())
        if (receipt.get('status') != 'ready' or receipt.get('endpoint') not in ENDPOINTS
                or any(receipt.get(k) != v for k, v in expected.items())):
            return False
        for field in ('modelVersion', 'responseModel'):
            if receipt.get(field) is not None and not _match_model(receipt[field]):
                return False
        wav = base.with_suffix('.wav').read_bytes()
        return _sha(wav) == receipt['sha256'] and len(_pcm(wav)) == receipt['frames'] * 2
    except (RecordingError, OSError, ValueError, TypeError, KeyError, AttributeError,
            EOFError, wave.Error):
        return False


def _sync_dir(folder):
    # The pending marker must survive a power loss before any request goes out.
    fd = os.open(folder, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _store(file, data):
    file.write(data)
    file.flush()
    os.fsync(file.fileno())


def _update(path, receipt):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
        _store(file, json.dumps(receipt, indent=2).encode())
    os.replace(file.name, path)
    _sync_dir(path.parent)


def _record(c, folder, endpoint, api_key):
    receipt = dict(_identity(c), endpoint=endpoint, status='pending', started=_now())
    base = folder / c['audio']
    marker, wav = base.with_suffix('.json'), base.with_suffix('.wav')
    if ready(c, folder):
        return
    if marker.exists() or wav.exists():
        raise RecordingError('Unresolved receipt or audio')
    # Exclusive create guards concurrent workers; a killed worker leaves a marker.
    with marker.open('xb') as file:
        _store(file, json.dumps(receipt, indent=2).encode())
    _sync_dir(folder)
    try:
        result = _post(_body(c), endpoint, api_key)
        data = _decode(result)
        with wav.open('xb') as file:
            _store(file, data)
        receipt.update(status='ready', received=_now(), modelVersion=result.get('modelVersion'),
                       responseModel=result.get('model'), frames=len(_pcm(data)) // 2,
                       sha256=_sha(data))
        _update(marker, receipt)
    except Exception as exc:
        reason = str(exc) if isinstance(exc, RecordingError) else 'Unconfirmed request or response'
        if isinstance(exc, Throttled):
            receipt.update(rejected=_now(), delay=exc.delay, daily=exc.daily)
        receipt.update(status='unresolved', error=reason)
        _update(marker, receipt)
        raise RecordingError(reason) from None


PACIFIC = ZoneInfo('America/Los_Angeles')
JAPAN = ZoneInfo('Asia/Tokyo')


def deadline(receipt, failures):
    when = datetime.fromisoformat(receipt.get('rejected') or receipt['started'])
    # Legacy 429 receipts lack quota details. Wait for a full daily reset.
    daily = receipt.get('daily', True)
    delay = receipt.get('delay', 0)
    if daily and not delay:
        midnight = (when.astimezone(PACIFIC) + timedelta(days=1)).replace(
            hour=0, minute=0, second=0, microsecond=0)
        return midnight.timestamp() + 60
    backoff = min(3600, 60 * 2 ** min(6, failures))
    return when.timestamp() + max(backoff, delay + (60 if daily else 2))


def wait_for_quota(c, folder):
    marker = folder / (c['audio'] + '.json')
    if not marker.exists():
        return
    data = json.loads(marker.read_bytes())
    if (data.get('status') != 'unresolved' or data.get('error') != 'HTTP 429'
            or data.get('endpoint') != 'developer' or marker.with_suffix('.wav').exists()
            or any(data.get(k) != v for k, v in _identity(c).items())):
        raise RecordingError('Inspect receipt before any further submission')
    archive = folder / 'rejections'
    archive.mkdir(exist_ok=True)
    failures = len(list(archive.glob(c['audio'] + '.*.json')))
    resume = deadline(data, failures)
    print('HTTP 429', c['audio'], 'resume', datetime.fromtimestamp(resume, JAPAN), flush=True)
    while (remaining := resume - time.time()) > 0:
        time.sleep(min(300, remaining))
    if json.loads(marker.read_bytes()) != data or marker.with_suffix('.wav').exists():
        raise RecordingError('Receipt changed during wait')
    marker.rename(archive / f"{c['audio']}.{time.time_ns()}.json")
    _sync_dir(archive)
    _sync_dir(folder)


def collect(c, folder, api_key):
    while not ready(c, folder):
        wait_for_quota(c, folder)
        try:
            _record(c, folder, 'developer', api_key)
        except RecordingError as exc:
            if str(exc) != 'HTTP 429':
                raise
            continue
        if not ready(c, folder):
            raise RecordingError('Verification failed')
        print(_now(), c['audio'], 'verified', flush=True)
