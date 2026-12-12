"""COR16: a daily signal requests the existing preflight, never authorizes a post."""
import json
import os
import subprocess
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

TZ = ZoneInfo('America/Sao_Paulo')
PREFIX = 'instagram/contingencia/'
BRANCH = 'entressala-piloto-2026-11'


def git(*args):
    return subprocess.check_output(['git', *args], text=True).strip()


def check(now, changes, signal, queue, queue_sha):
    day = now.date().isoformat()
    if now.weekday() >= 5 or not (1212 <= now.hour * 100 + now.minute < 1327):
        raise ValueError('COR16 outside fallback window')
    if changes != ['A\t' + PREFIX + day + '.json']:
        raise ValueError('COR16 expected a single new signal for today')
    posts = [p for p in queue['posts'] if p.get('publish_local_date') == day
             and p.get('approved') is True and p.get('eligibleForScheduling') is True]
    if len(posts) != 1 or not posts[0].get('id'):
        raise ValueError('COR16 missing or ambiguous candidate')
    expected = dict(date=day, candidate_id=posts[0]['id'], queue_sha=queue_sha, slot='12:27')
    if signal != expected:
        raise ValueError('COR16 stale or invalid request')
    target = now.replace(hour=12, minute=27, second=0, microsecond=0)
    return max(0, (target - now).total_seconds())


def main():
    changes = git('diff', '--no-renames', '--name-status', 'HEAD^', 'HEAD').splitlines()
    marked = os.environ.get('COR16_MARKED') == 'true'
    if not marked and not any(('\t' + PREFIX) in row for row in changes):
        return
    if (not marked or os.environ['GITHUB_REF_NAME'] != BRANCH or
            git('rev-parse', 'HEAD') != os.environ['GITHUB_SHA'] or
            git('rev-parse', 'HEAD^') != os.environ['BEFORE']):
        raise ValueError('COR16 unexpected signal or revision')
    now = datetime.now(TZ)
    path = Path(PREFIX + now.date().isoformat() + '.json')
    queue = 'instagram/fila-editorial.json'
    signal = json.loads(path.read_text(encoding='utf-8'))
    feed = json.loads(Path(queue).read_text(encoding='utf-8'))
    digest = git('rev-parse', 'HEAD:' + queue)
    delay = check(now, changes, signal, feed, digest)
    if delay:
        time.sleep(delay)
    if check(datetime.now(TZ), changes, signal, feed, digest):
        raise ValueError('COR16 still early')
    if git('ls-remote', '--exit-code', 'origin', 'refs/heads/' + BRANCH).split()[0] != os.environ['GITHUB_SHA']:
        raise ValueError('COR16 superseded during wait')
    print('COR16_SIGNAL_VERIFIED', datetime.now(TZ).isoformat(), digest, 'preflight still required')


if __name__ == '__main__':
    main()
