"""Run the paid EN32 queue on Linux and publish one verified movie per commit."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
import fcntl
import json
import os
import subprocess
import sys
import time
from zoneinfo import ZoneInfo

import jobs
import batch
import record as r

BRANCH = 'refs/heads/english32-production'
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
            or any(data.get(k) != v for k, v in r._identity(c).items())):
        raise r.RecordingError('Inspect receipt before any further submission')
    archive = folder / 'rejections'
    archive.mkdir(exist_ok=True)
    failures = len(list(archive.glob(c['audio'] + '.*.json')))
    resume = deadline(data, failures)
    print('HTTP 429', c['audio'], 'resume', datetime.fromtimestamp(resume, JAPAN), flush=True)
    while (remaining := resume - time.time()) > 0:
        time.sleep(min(300, remaining))
    if json.loads(marker.read_bytes()) != data or marker.with_suffix('.wav').exists():
        raise r.RecordingError('Receipt changed during wait')
    marker.rename(archive / f"{c['audio']}.{time.time_ns()}.json")
    r._sync_dir(archive)
    r._sync_dir(folder)


def collect(c, folder, api_key):
    while not r.ready(c, folder):
        wait_for_quota(c, folder)
        try:
            started = time.monotonic()
            r._record(c, folder, 'developer', api_key)
        except r.RecordingError as exc:
            if str(exc) != 'HTTP 429':
                raise
            continue
        if not r.ready(c, folder):
            raise r.RecordingError('Verification failed')
        print(r._now(), c['audio'], 'verified', flush=True)
        time.sleep(max(0, 8 - int(time.monotonic() - started)))


def git(*args):
    return subprocess.check_output(['git', *args], text=True, timeout=300).strip()


def publish(head):
    delay = 30
    while True:
        if git('rev-parse', 'HEAD') != head:
            raise RuntimeError('Local branch changed')
        try:
            remote = git('ls-remote', '--exit-code', 'origin', BRANCH).split()[0]
            if remote == head:
                print('GitHub verified', head, flush=True)
                return
            if subprocess.call(['git', 'merge-base', '--is-ancestor', remote, head]) != 0:
                raise RuntimeError('Remote changed. Reconcile branches before continuing.')
            git('push', 'origin', f'{head}:{BRANCH}')
            continue
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            print('GitHub unavailable, retry in', delay, flush=True)
            time.sleep(delay)
            delay = min(1800, delay * 2)


def run(*args):
    subprocess.run([sys.executable, 'production/' + args[0], *args[1:]], check=True)


def completed(n):
    state = jobs.get(n)
    movie = f'movie/{n:02}.mp4'
    dest = jobs.ROOT / movie
    return (state['Q3'] == 'done' and state.get('movie') == movie
            and dest.is_file() and jobs.sha(dest) == state.get('movie_sha256'))


def store_progress(n, head, status):
    """Publish one checked video or only the review status and catalog changes."""
    if git('rev-parse', 'HEAD') != head:
        raise RuntimeError('Local branch changed')
    paths = [f'queue/{n:02}.json', 'index.html', 'README.md']
    if status == 'done':
        paths.append(f'movie/{n:02}.mp4')
        message = 'Add verified Gemini narration to English lesson'
    else:
        jobs.update(n, Q3=status)
        message = 'Flag English lesson for review'
    run('catalog.py')
    git('add', '--', *paths)
    if git('diff', '--cached', '--name-only', '--', *paths):
        git('commit', '-m', f'{message} {n:02}', '--', *paths)
        head = git('rev-parse', 'HEAD')
        publish(head)
    return head


def verify_after_capture(n, folder, future):
    batch.verify(n, folder, future.result())


def process_queue(numbers, folder, api_key, head):
    # Only the main thread may change movie files, job records or Git.
    # One recording at a time; ASR and rendering can proceed during an API wait.
    holds = {}
    with ThreadPoolExecutor(max_workers=1) as speech, ThreadPoolExecutor(max_workers=1) as checks:
        futures = {}
        for n in numbers:
            if completed(n):
                if git('status', '--porcelain', '--', f'movie/{n:02}.mp4', f'queue/{n:02}.json'):
                    head = store_progress(n, head, 'done')
                continue
            take = speech.submit(batch.capture, n, folder, api_key, wait_for_quota, collect)
            futures[n] = checks.submit(verify_after_capture, n, folder, take)
        for n, future in futures.items():
            try:
                future.result()
            except Exception as exc:
                # Do not log untrusted API response bodies. The original markers remain
                # in place so even a restart cannot resubmit an ambiguous paid request.
                reason = str(exc) if isinstance(exc, r.RecordingError) else type(exc).__name__
                print(f'EN32-{n:02} audio review: {reason}', flush=True)
                holds[n] = 'needs_audio_review'
            else:
                try:
                    run('queue_run.py', str(n), '--voiced')
                    if not completed(n):
                        raise RuntimeError('Movie verification failed')
                except (subprocess.CalledProcessError, RuntimeError) as exc:
                    print(f'EN32-{n:02} render review: {type(exc).__name__}', flush=True)
                    holds[n] = 'needs_video_review'
            head = store_progress(n, head, holds.get(n, 'done'))
    return holds


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record-and-push', action='store_true', required=True)
    parser.parse_args()
    os.chdir(jobs.ROOT)
    folder = r._folder(None)
    folder.mkdir(parents=True, exist_ok=True)
    api_key = os.environ['GEMINI_API_KEY']
    if not api_key:
        raise r.RecordingError('Empty key')
    with (folder / 'worker.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        head = git('rev-parse', 'HEAD')
        publish(head)
        holds = process_queue(range(1, 33), folder, api_key, head)
        run('check_set.py')
        if holds:
            print(f'{32-len(holds)}/32 complete, review: {holds}', flush=True)
            return 2
        print('32/32 complete', flush=True)
        return 0


if __name__ == '__main__':
    sys.exit(main())
