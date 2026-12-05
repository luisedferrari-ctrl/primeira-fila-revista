"""Synthetic magazine integration, no production output."""
import unittest
import test_editorial_gate as base
from editorial_gate import check

def press(channel, source, credit="Divulgacao — Organizador Exemplo"):
    return {
        "license":"OFFICIAL PRESS RELEASE",
        "evidence_url":"https://example.org/official",
        "source_image_url":source,
        "channels":[channel],
        "distributor":"Organizador Exemplo",
        "release_id":"release-123",
        "source_credit":"Divulgacao",
        "credit":credit,
        "published_on":"2026-11-24",
        "checked_at":"2026-11-25T13:30:00-03:00",
        "distribution_evidence":"Synthetic fixture: press material offered for event coverage.",
        "asset_link_evidence":"Synthetic fixture: release links this exact image.",
        "basis_note":"Synthetic test of official promotional editorial distribution; not proof of an actual copyright license.",
        "source_is_official_press_material":True,
        "editorial_dissemination_supported":True,
        "express_permission":False,
        "editorial_only":True,
        "restriction_conflict":False,
        "photo_transform":"proportional resize only; no crop or overlays"
    }

class MagazinePressTest(unittest.TestCase):
    def setUp(self):
        self.f=base.GateTest("test_80_percent_and_cover")
        self.f.setUp();self.addCleanup(self.f.doCleanups)
        self.unit=self.f.units[0]
        self.unit["rights"]=press("revista",self.unit["source_url"],"Divulgacao — Credito fixture a0")
        self.unit["rights"]["evidence_url"]=self.unit["sources"][0]
        page=self.f.root/self.unit["page"]
        page.write_text(page.read_text().replace("Credito fixture a0","Divulgacao — Credito fixture a0"))
        page=self.f.root/"index.html"
        page.write_text(page.read_text().replace("Credito fixture a0","Divulgacao — Credito fixture a0"))
    def run_gate(self):
        return check(self.f.packet,self.f.root,require_review=False)
    def test_valid(self):
        r=self.run_gate();self.assertEqual(r["verdict"],"PASS_PREVIEW_STRUCTURE",r)
    def test_reject_altered(self):
        self.unit["final_sha256"]="a"*64
        self.assertIn("RIGHTS_MISSING",[e["code"] for e in self.run_gate()["errors"]])
    def test_reject_restriction(self):
        self.unit["rights"]["restriction_conflict"]=True
        self.assertIn("RIGHTS_MISSING",[e["code"] for e in self.run_gate()["errors"]])
    def test_reject_no_press_evidence(self):
        self.unit["rights"]["distribution_evidence"]=""
        self.assertIn("RIGHTS_MISSING",[e["code"] for e in self.run_gate()["errors"]])
