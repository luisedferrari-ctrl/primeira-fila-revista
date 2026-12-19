"""COR16 offline tests using temporary fixture files, no remote writes."""
import json
import os
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
import render_fallback as gate


class FallbackTests(unittest.TestCase):
    def setUp(self):
        self.day = '2026-12-14'
        self.now = datetime(2026, 12, 14, 12, 27, tzinfo=gate.TZ)
        self.signal = dict(date=self.day, slot='12:27', candidate_id='TEST', queue_sha='a'*40)
        self.post = dict(publish_local_date=self.day, id='TEST', approved=True, eligibleForScheduling=True)
        self.changes = ['A\tinstagram/contingencia/' + self.day + '.json']

    def check(self, now=None):
        return gate.check(now or self.now, self.changes, self.signal, dict(posts=[self.post]), 'a'*40)

    def test_target(self):
        self.assertEqual(self.check(), 0)
        self.assertEqual(self.check(self.now.replace(hour=13, minute=26)), 0)

    def test_early_wait(self):
        self.assertEqual(self.check(self.now.replace(minute=12)), 900)
        self.assertEqual(self.check(self.now.replace(minute=26, second=59)), 1)

    def test_outside(self):
        for h, m in [(12,11),(13,27),(23,59),(4,41)]:
            with self.assertRaisesRegex(ValueError, 'outside'):
                self.check(self.now.replace(hour=h, minute=m))

    def test_weekend_has_same_time_and_date_guards(self):
        for d in (13, 19):
            now = self.now.replace(day=d)
            day = now.date().isoformat()
            with self.subTest(day=day):
                self.changes = ['A\t' + gate.PREFIX + day + '.json']
                self.signal['date'] = self.post['publish_local_date'] = day
                self.assertEqual(self.check(now), 0)
                with self.assertRaisesRegex(ValueError, 'outside'):
                    self.check(now.replace(minute=11))
                with patch.dict(self.post, publish_local_date=self.day), self.assertRaisesRegex(ValueError, 'missing'):
                    self.check(now)

    def test_holiday_weekday(self):
        self.signal['date'] = self.post['publish_local_date'] = '2026-12-25'
        self.changes = [self.changes[0].replace('12-14','12-25')]
        self.assertEqual(self.check(self.now.replace(day=25)), 0)

    def test_stale_or_mismatch(self):
        for key in ('candidate_id','date','slot','queue_sha','extra'):
            with patch.dict(self.signal,{key:'wrong'}), self.assertRaisesRegex(ValueError, 'invalid'):
                self.check()

    def test_no_duplicate_or_empty(self):
        for posts in ([],[self.post,self.post]):
            with self.assertRaisesRegex(ValueError, 'ambiguous'):
                gate.check(self.now,self.changes,self.signal,dict(posts=posts),'a'*40)

    def test_approval(self):
        for key in ('approved','eligibleForScheduling'):
            with patch.dict(self.post,{key:False}), self.assertRaisesRegex(ValueError, 'missing'):
                self.check()

    def test_overwrite_and_mixed_push(self):
        for changes in ([self.changes[0].replace('A','M')],self.changes+['M\tinstagram/fila-editorial.json']):
            with self.assertRaisesRegex(ValueError, 'single'):
                gate.check(self.now,changes,self.signal,dict(posts=[self.post]),'a'*40)

    def test_initial_push_unchanged(self):
        with patch.dict(os.environ, COR16_MARKED='false'), patch.object(gate,'git',return_value='M\tinstagram/fila-editorial.json') as git:
            gate.main()
            self.assertEqual(git.call_count,1)

    def test_head_moved(self):
        with patch.dict(os.environ,COR16_MARKED='true',GITHUB_REF_NAME=gate.BRANCH,GITHUB_SHA='x'), patch.object(gate,'git',side_effect=[self.changes[0],'new']):
            with self.assertRaisesRegex(ValueError,'revision'):
                gate.main()

    def test_signal_and_concurrent_change_during_wait(self):
        for tip in ('head','other'):
            with patch.dict(os.environ,COR16_MARKED='true',GITHUB_REF_NAME=gate.BRANCH,GITHUB_SHA='head',BEFORE='prev'), patch.object(gate,'git',side_effect=[self.changes[0],'head','prev','a'*40,tip]), patch.object(gate,'datetime') as clock, patch.object(gate.time,'sleep') as sleep, patch.object(Path,'read_text',side_effect=[json.dumps(self.signal),json.dumps(dict(posts=[self.post]))]):
                clock.now.side_effect=[self.now.replace(minute=24),self.now,self.now]
                if tip=='head':
                    gate.main()
                else:
                    with self.assertRaisesRegex(ValueError,'superseded'):
                        gate.main()
                sleep.assert_called_once_with(180)
