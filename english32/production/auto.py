"""Run the paid EN32 queue on Linux and publish one verified movie per commit."""
import argparse
from datetime import datetime, timedelta
import fcntl
import json
import os
import subprocess
import sys
import time
from zoneinfo import ZoneInfo

import jobs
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
            r._record(c, folder, 'developer', api_key)
        except r.RecordingError as exc:
            if str(exc) != 'HTTP 429':
                raise
            continue
        if not r.ready(c, folder):
            raise r.RecordingError('Verification failed')
        print(r._now(), c['audio'], 'verified', flush=True)
        time.sleep(8)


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
        for n in range(1, 33):
            code = f'{n:02}'
            print(r._now(), 'EN32-' + code, flush=True)
            state = jobs.get(n)
            movie = f'movie/{code}.mp4'
            paths = [movie, f'queue/{code}.json', 'index.html', 'README.md']
            if (state['Q3'] == 'done' and state.get('movie') == movie
                    and os.path.isfile(movie) and jobs.sha(jobs.ROOT/movie) == state['movie_sha256']
                    and not git('status', '--porcelain', '--', *paths)):
                continue
            for c in r.script(r.lesson(n)):
                if 'audio' in c:
                    collect(c, folder, api_key)
            if git('rev-parse', 'HEAD') != head:
                raise RuntimeError('Local branch changed')
            run('queue_run.py', str(n), '--voiced')
            state = jobs.get(n)
            if (state['Q3'] != 'done' or state['movie'] != movie
                    or jobs.sha(jobs.ROOT/movie) != state['movie_sha256']):
                raise RuntimeError('Movie verification failed')
            run('catalog.py')
            git('add', '--', *paths)
            if git('diff', '--cached', '--name-only', '--', *paths):
                git('commit', '-m', 'Add verified Gemini narration to English lesson ' + code,
                    '--', *paths)
                head = git('rev-parse', 'HEAD')
            publish(head)
        run('check_set.py')
        print('32/32 complete', flush=True)


if __name__ == '__main__':
    main()
