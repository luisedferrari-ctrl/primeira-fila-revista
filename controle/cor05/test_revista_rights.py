"""Synthetic fixtures; never factual or license approvals."""
import unittest
from test_editorial_gate import GateTest
from editorial_gate import check

class PressTermsTest(unittest.TestCase):
    def setUp(self):
        self.fixture=GateTest('test_80_percent_and_cover')
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.setUp()
        self.packet=self.fixture.packet
        self.unit=self.fixture.units[0]
        self.rights=self.unit['rights']
        self.rights.update(license='EDITORIAL USE TERMS',checked_at='2026-12-04T10:00:00-03:00',terms_excerpt='Synthetic terms allow editorial reproduction',terms_scope='Synthetic editorial website use',terms_reviewed=True,republication_allowed=True,restriction_conflict=False)
    def result(self):
        return check(self.packet,self.fixture.root,require_review=False)
    def test_general_terms(self):
        r=self.result(); self.assertEqual(r['verdict'],'PASS_PREVIEW_STRUCTURE',r)
    def reject(self):
        self.assertIn('RIGHTS_MISSING',[e['code'] for e in self.result()['errors']])
    def test_missing_excerpt(self): self.rights.pop('terms_excerpt'); self.reject()
    def test_no_permission(self): self.rights['republication_allowed']=False; self.reject()
    def test_wrong_channel(self): self.rights['channels']=['regular']; self.reject()
    def test_unreviewed(self): self.rights['terms_reviewed']=False; self.reject()
    def test_restriction(self): self.rights['restriction_conflict']=True; self.reject()
    def test_public_only(self): self.rights['license']='PUBLICLY AVAILABLE'; self.reject()
    def test_no_credit(self): self.rights.pop('credit'); self.reject()
    def test_ambiguous_date(self): self.rights['checked_at']='2026-12-04'; self.reject()
    def test_adaptation(self):
        self.unit['final_sha256']='a'*64; self.reject()
    def test_regular_not_inherited(self):
        p=self.fixture.regular(); p['units'][0]['rights']=dict(self.rights,channels=['regular'])
        r=check(p,self.fixture.root,{'used_sources':{}},False)
        self.assertIn('RIGHTS_MISSING',[e['code'] for e in r['errors']])
