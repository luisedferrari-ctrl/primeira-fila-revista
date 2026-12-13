"""Fail closed for native schedules; never authorizes render or publication."""
import json
import os
import time
from datetime import datetime, time as wall_time, timezone
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

TZ = ZoneInfo('America/Sao_Paulo')
CRON = '27 15 * * *'
SLOT = wall_time(12, 27)
# Native job timeout is 20 minutes; leave that entire budget before midnight.
LAST_SAFE_START = wall_time(23, 40)


def check(cron, run, expected_id, now):
    """Validate the original run creation and current local day/time.

    A late same-day schedule can still attempt recovery. A rerun of an early
    or previous-day schedule must not become a valid native slot.
    """
    if cron != CRON:
        raise ValueError('unexpected native cron expression')
    if (not isinstance(run, dict) or str(run.get('id')) != str(expected_id)
            or run.get('event') != 'schedule' or run.get('head_branch') != 'main'):
        raise ValueError('run identity, event or default branch mismatch')
    try:
        created = datetime.fromisoformat(run['created_at'].replace('Z', '+00:00'))
    except (KeyError, AttributeError, TypeError, ValueError):
        raise ValueError('missing or invalid run creation timestamp') from None
    if created.utcoffset() is None or now.utcoffset() is None:
        raise ValueError('timezone-aware timestamps required')
    created, now = created.astimezone(TZ), now.astimezone(TZ)
    if created > now:
        raise ValueError('run creation timestamp is in the future')
    if created.date() != now.date():
        raise ValueError('native run belongs to a different BRT calendar date')
    if created.time() < SLOT or now.time() < SLOT:
        raise ValueError('native run outside slot: created=' + created.isoformat()
                         + ' checked=' + now.isoformat() + ' expected >=12:27 BRT')
    if now.time() >= LAST_SAFE_START:
        raise ValueError('native run too near BRT midnight for the 20-minute job budget')
    return created, now


def get_run(api, repository, run_id, token):
    if not token or not str(run_id).isdigit():
        raise ValueError('missing Actions read credential or invalid run ID')
    request = Request(api.rstrip('/') + '/repos/' + repository + '/actions/runs/' + str(run_id),
                      headers={'Authorization': 'Bearer ' + token,
                               'Accept': 'application/vnd.github+json',
                               'X-GitHub-Api-Version': '2022-11-28'})
    for attempt in range(2):
        try:
            with urlopen(request, timeout=15) as response:
                return json.load(response)
        except HTTPError as exc:
            if attempt == 0 and (exc.code == 429 or 500 <= exc.code < 600):
                time.sleep(3)
                continue
            raise ValueError('run metadata unavailable: HTTP ' + str(exc.code)) from None
        except (URLError, TimeoutError):
            if attempt == 0:
                time.sleep(3)
                continue
            raise ValueError('run metadata unavailable: network error') from None
        except (ValueError, UnicodeError):
            raise ValueError('run metadata invalid JSON') from None
    raise ValueError('run metadata unavailable')


def main():
    try:
        # Only native schedule invokes this script. Guard against accidental reuse.
        if os.environ.get('GITHUB_EVENT_NAME') != 'schedule':
            raise ValueError('schedule guard invoked for a non-schedule event')
        run_id = os.environ['GITHUB_RUN_ID']
        run = get_run(os.environ['GITHUB_API_URL'], os.environ['GITHUB_REPOSITORY'],
                      run_id, os.environ.get('GH_TOKEN'))
        created, checked = check(os.environ.get('NATIVE_CRON'), run, run_id,
                                 datetime.now(timezone.utc))
        print('SCHEDULE_VERIFIED', run_id, created.isoformat(), checked.isoformat(),
              'editorial preflight still required')
    except (ValueError, KeyError) as exc:
        # Do not emit credentials or response bodies. A real failure, not QA_ONLY.
        print('::error title=SCHEDULE_BLOCKED::' + str(exc))
        raise SystemExit(1) from None


if __name__ == '__main__':
    main()
