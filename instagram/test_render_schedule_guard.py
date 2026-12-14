"""Offline native scheduling regression; no GitHub writes or network."""
import io
import json
import os
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError

import render_schedule_guard as gate


class ScheduleTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 13, 12, 27, tzinfo=gate.TZ)
        self.run = {'id': 49074373976, 'event': 'schedule', 'head_branch': 'main',
                    'created_at': self.now.astimezone(timezone.utc).isoformat()}

    def check(self, now=None, cron=gate.CRON, run=None):
        return gate.check(cron, self.run if run is None else run, 49074373976,
                          now or self.now)

    def set_created(self, dt):
        self.run['created_at'] = dt.astimezone(timezone.utc).isoformat()

    def test_exact_slot_sunday(self):
        self.assertEqual(self.check(), (self.now, self.now))

    def test_actual_incident_and_late_rerun_remain_failure(self):
        early = self.now.replace(hour=2, minute=59, second=57)
        self.set_created(early)
        for now in (early, self.now, self.now.replace(hour=18)):
            with self.subTest(now=now), self.assertRaisesRegex(ValueError, 'outside slot'):
                self.check(now)

    def test_one_second_early(self):
        early = self.now - timedelta(seconds=1)
        self.set_created(early)
        with self.assertRaisesRegex(ValueError, 'outside slot'):
            self.check(early)

    def test_late_same_day_allowed(self):
        late = self.now.replace(hour=14)
        self.set_created(late)
        self.assertEqual(self.check(late + timedelta(minutes=5))[0], late)

    def test_previous_day_rerun_rejected(self):
        self.set_created(self.now - timedelta(days=1))
        with self.assertRaisesRegex(ValueError, 'different BRT'):
            self.check()

    def test_utc_midnight_uses_brt_date(self):
        late = self.now.replace(hour=22)
        self.set_created(late)
        self.assertEqual(self.check(late)[0].date().isoformat(), '2026-12-13')
        with self.assertRaisesRegex(ValueError, 'different BRT'):
            self.check(late + timedelta(hours=3))

    def test_reject_start_too_close_to_midnight(self):
        late = self.now.replace(hour=23, minute=39, second=59)
        self.set_created(late)
        self.assertEqual(self.check(late)[0], late)
        with self.assertRaisesRegex(ValueError, 'midnight'):
            self.check(late + timedelta(seconds=1))

    def test_weekdays_saturday_and_holiday(self):
        for day in (14, 19, 25):
            now = self.now.replace(day=day)
            self.set_created(now)
            with self.subTest(day=day):
                self.assertEqual(self.check(now), (now, now))

    def test_wrong_cron(self):
        with self.assertRaisesRegex(ValueError, 'cron'):
            self.check(cron='59 5 * * *')

    def test_wrong_identity_event_or_branch(self):
        for field, value in [('id', 1), ('event', 'push'), ('head_branch', 'other')]:
            with self.subTest(field=field), patch.dict(self.run, {field: value}), \
                    self.assertRaisesRegex(ValueError, 'identity'):
                self.check()

    def test_bad_or_missing_timestamp(self):
        for value in ('bad', None, '2026-12-13T15:27:00'):
            with self.subTest(value=value), patch.dict(self.run, created_at=value), \
                    self.assertRaises(ValueError):
                self.check()

    def test_future_timestamp(self):
        self.set_created(self.now + timedelta(seconds=1))
        with self.assertRaisesRegex(ValueError, 'future'):
            self.check()

    def test_missing_token_never_calls_api(self):
        with patch.object(gate, 'urlopen') as url, self.assertRaises(ValueError):
            gate.get_run('https://api.github.com', 'owner/repo', '123', '')
        url.assert_not_called()

    def test_api_metadata_read(self):
        with patch.object(gate, 'urlopen', return_value=io.BytesIO(json.dumps(self.run).encode())) as url:
            self.assertEqual(gate.get_run('https://api.github.com', 'owner/repo', '123', 'fake'), self.run)
        req = url.call_args.args[0]
        self.assertEqual(req.full_url, 'https://api.github.com/repos/owner/repo/actions/runs/123')
        self.assertEqual(req.get_method(), 'GET')

    def test_api_denied_fails_without_retry(self):
        error = HTTPError('https://example.invalid', 403, 'denied', {}, None)
        with patch.object(gate, 'urlopen', side_effect=error) as url, \
                self.assertRaisesRegex(ValueError, 'HTTP 403'):
            gate.get_run('https://api.github.com', 'owner/repo', '123', 'fake')
        url.assert_called_once()

    def test_transient_failure_then_success(self):
        with patch.object(gate, 'urlopen', side_effect=[URLError('offline'), io.BytesIO(json.dumps(self.run).encode())]), \
                patch.object(gate.time, 'sleep') as sleep:
            self.assertEqual(gate.get_run('https://api.github.com', 'owner/repo', '123', 'fake'), self.run)
        sleep.assert_called_once_with(3)

    def test_persistent_network_failure_is_not_success(self):
        with patch.object(gate, 'urlopen', side_effect=URLError('offline')), patch.object(gate.time, 'sleep'), \
                self.assertRaisesRegex(ValueError, 'network error'):
            gate.get_run('https://api.github.com', 'owner/repo', '123', 'fake')

    def test_main_returns_failure_for_early_schedule(self):
        self.set_created(self.now.replace(hour=2, minute=59))
        env = dict(GITHUB_EVENT_NAME='schedule', GITHUB_RUN_ID='49074373976',
                   GITHUB_API_URL='https://api.github.com', GITHUB_REPOSITORY='owner/repo',
                   GH_TOKEN='fake', NATIVE_CRON=gate.CRON)
        with patch.dict(os.environ, env, clear=True), patch.object(gate, 'get_run', return_value=self.run), \
                patch.object(gate, 'datetime', wraps=datetime) as clock, patch('builtins.print') as log, \
                self.assertRaises(SystemExit) as exit_code:
            clock.now.return_value = self.now
            gate.main()
        self.assertEqual(exit_code.exception.code, 1)
        self.assertIn('SCHEDULE_BLOCKED', log.call_args.args[0])
        self.assertNotIn('fake', log.call_args.args[0])

    def test_non_schedule_never_calls_api(self):
        with patch.dict(os.environ, {'GITHUB_EVENT_NAME': 'push'}, clear=True), \
                patch.object(gate, 'get_run') as api, patch('builtins.print'), self.assertRaises(SystemExit):
            gate.main()
        api.assert_not_called()


class WorkflowWiringTests(unittest.TestCase):
    def test_workflow_keeps_gate_order_and_failure_semantics(self):
        yml = (Path(__file__).resolve().parents[1] / '.github/workflows/entressala-imagens.yml').read_text()
        self.assertNotRegex(yml, r"(?m)^\s*(?:-\s*)?(schedule|cron)\s*:")
        self.assertIn("  workflow_dispatch:", yml)
        self.assertIn("  push:", yml)
        self.assertIn("'instagram/fila-editorial.json'", yml)
        self.assertIn("'instagram/contingencia/*.json'", yml)
        self.assertIn("python3 instagram/render_schedule_guard.py", yml)
        guard = yml.split("id: schedule_guard", 1)[1].split("      - name:", 1)[0]
        self.assertIn("SCHEDULE_BLOCKED", guard)
        self.assertIn("exit 1", guard)
        self.assertIn('if [[ "$GITHUB_EVENT_NAME" == push && "$GITHUB_REF_NAME" == main ]]; then', yml)
        self.assertEqual(yml.count("if: steps.scope.outputs.qa_only != 'true'"), 3)
        self.assertIn("if: github.event_name == 'schedule'", yml)
        self.assertIn('actions: read', yml)
        self.assertNotIn('continue-on-error:', yml)
        self.assertLess(yml.index('id: schedule_guard'), yml.index('instagram/render_fallback.py\n'))
        self.assertLess(yml.index('id: schedule_guard'), yml.index('run: python instagram/pipeline_preflight.py'))
        self.assertLess(yml.index('run: python instagram/pipeline_preflight.py'), yml.index('run: python instagram/render_social.py'))
        self.assertIn("'COR16 render ') && 35 || 20", yml)
        self.assertIn('fetch-depth: 2', yml)
        self.assertIn('cancel-in-progress: false', yml)
        self.assertIn('qa_only', yml)
        self.assertIn('SCHEDULE_BLOCKED', yml)
        self.assertIn('git push origin HEAD:entressala-piloto-2026-11', yml)
