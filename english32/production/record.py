"""Synthesize a reviewed lesson plan using Gemini TTS. Zero network access unless --record.

python production/record.py 2 3
python production/record.py 2 3 --record
python production/record.py all --record --vertex-express

Recordings and receipts live in EN32_WORK/gemini. An unresolved receipt or
orphaned WAV is a stop sign: reconcile billing and recover any paid result
before deciding whether another submission is warranted. Only auto.py may retry explicit HTTP 429 refusals.
"""
import argparse
import base64
import hashlib
import io
import json
import math
from email.utils import parsedate_to_datetime
import os
from pathlib import Path
import re
import sys
import tempfile
import wave
from datetime import datetime, timezone
from email.message import Message
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from plan import key, lesson, script

MODEL = 'gemini-3.8-flash-lite-tts'
VOICE = 'Charon'
RATE = 24000
ENDPOINTS = {
    'developer': f'https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent',
    'vertex-express': f'https://aiplatform.googleapis.com/v1/publishers/google/models/{MODEL}:generateContent',
}
STYLE = {
    'batch': ('Read each paragraph exactly once, in order. Leave one full second of '
              'silence between paragraphs. Warm Japanese classroom narration. '
              'Read English sentences clearly in American English, slightly slowly. '
              'Do not translate or add comments.'),
    'ja': 'Warm, clear Japanese classroom explanation. Pronounce English words naturally.',
    'en': 'Clear natural American English, slightly slower for a middle-school learner.',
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


def _folder(folder):
    return Path(folder) if folder is not None else Path(os.environ['EN32_WORK']) / 'gemini'


def _identity(c):
    return dict(audio=c['audio'], lang=c['lang'], model=MODEL, voice=VOICE,
                rate=RATE, channels=1, request_sha256=_sha(_body(c)))


def ready(c, folder=None):
    """Read-only readiness check. Verify the exact request, receipt, and audio."""
    try:
        expected = _identity(c)
        base = _folder(folder) / c['audio']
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


def _selection(values):
    if values == ['all']:
        return range(1, 33)
    if not all(s.isdecimal() and 1 <= int(s) <= 32 for s in values):
        raise RecordingError('Specify 1–32 or all')
    return list(dict.fromkeys(map(int, values)))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument('lessons', nargs='+')
    p.add_argument('--record', action='store_true', help='Submit paid requests for missing speech')
    p.add_argument('--vertex-express', action='store_true', help='Use the Vertex Express endpoint')
    args = p.parse_args(argv)
    current = 'preflight'
    try:
        folder = _folder(None)
        endpoint = 'vertex-express' if args.vertex_express else 'developer'
        todo, seen = [], set()
        blocked = False
        for number in _selection(args.lessons):
            for c in script(lesson(number)):
                if 'voice' not in c:
                    continue
                _identity(c)
                if c['audio'] in seen:
                    continue
                seen.add(c['audio'])
                if ready(c, folder):
                    continue
                todo.append(c)
                base = folder / c['audio']
                if any(base.with_suffix(ext).exists() for ext in ('.json', '.wav')):
                    print(f"Blocked EN32-{number:02} {c['audio']}: inspect existing files", file=sys.stderr)
                    blocked = True
        print(f'{len(seen) - len(todo)}/{len(seen)} unique recordings verified', flush=True)
        if blocked:
            return 2
        if not todo:
            return 0
        if not args.record:
            return 1
        api_key = os.environ.get('GEMINI_API_KEY')
        if not api_key:
            raise RecordingError('GEMINI_API_KEY is not set')
        folder.mkdir(parents=True, exist_ok=True)
        for c in todo:
            current = c['audio']
            _record(c, folder, endpoint, api_key)
            if not ready(c, folder):
                raise RecordingError('WAV or receipt verification failed')
            print(f'{current} verified', flush=True)
        return 0
    except Exception as exc:
        reason = str(exc) if isinstance(exc, RecordingError) else 'Check plan, EN32_WORK and receipt'
        print(f'Stopped at {current}: {reason}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
