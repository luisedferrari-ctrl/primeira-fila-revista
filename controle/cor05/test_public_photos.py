"""Isolated issue, real renderer + both gates. No real reviews or publication."""
import json
import unittest
from PIL import Image
import editorial_gate as gate
import editorial_origin as origin
import revista_visual as visual
import test_revista_template as template


class PublicPhotoTests(unittest.TestCase):
    def setUp(self):
        f = template.TemplateTests("test_exact_positive")
        f.setUp()
        self.addCleanup(f.doCleanups)
        self.f = f
        self.root, self.packet, self.v = f.root, f.packet, f.visual
        day = "2026-12-17"
        ident = "EC-" + day
        f.meta.update(id=ident, date=day)
        for row in f.meta["highlights"]:
            row.update(editionId=ident, editorialStatus="PUBLISHED")
        self.packet.update(id=ident, version=gate.VERSION, channel="revista", edition_manifest="edition.json")
        self.v.update(id=ident, version=visual.VERSION, density_target_note="Small test fixture solely for control flow, never distributed.",
                      email_units={k: True for k in "abcd"})
        (self.root/"assets").mkdir()
        for i, u in enumerate(self.packet["units"] + self.v["highlights"]):
            key = u["id"]
            path = self.root/u["final_file"]
            Image.new("RGB", (120, 85), (10 + 21*i, 40, 90)).save(path)
            u.pop("rights")
            u.update(source_key="item:"+key, source_url="https://photos.example.org/"+key+".jpg",
                     source_file=u["final_file"], source_sha256=gate.sha(path), final_sha256=gate.sha(path),
                     sources=["https://example.org/"+key], subject_specific=True, subject="Test "+key,
                     checked_at=day, service="Test only", page="materias/"+key+"/index.html")
            u["class"] = "event"
        self.cover = self.packet["units"][0]
        self.cover.update(credit="Foto A & B", source_page_url="https://example.org/story")
        (self.root/"edition.json").write_text(json.dumps(f.meta))
        f.write()
        pages, _, rejects = origin.expected_pages(self.root, f.meta, True)
        self.assertFalse(rejects)
        for rel, body in pages.items():
            target = self.root/rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(body)

    def test_real_template_preview_and_final_structure_without_rights(self):
        p = gate.check(self.packet, self.root, require_review=False)
        self.assertEqual(p["errors"], [])
        for file in ("index.html", "email-preview.html", "materias/a/index.html"):
            html = (self.root/file).read_text()
            self.assertIn("Foto A &amp; B", html)
            self.assertIn("Fonte: photos.example.org", html)
        self.assertIn("REVIEW_MISSING", [e["code"] for e in gate.check(self.packet, self.root)["errors"]])
        q = visual.check_visual(self.root, self.f.meta, self.packet, False,
                                gate.valid_editorial_rights, gate.legacy_rights_ok)
        def fixture(keys):
            return dict(decision="APPROVED", reviewer="ChatGPT test fixture only", reviewer_type="assistant",
                        checked_at="2026-12-17T10:00:00-03:00", browser_commit="a"*40,
                        findings={k: "Synthetic integration fixture only. "*3 for k in keys},
                        **{k:"https://example.org/test" for k in ("browser_run_url","evidence_url",
                           "mobile_screenshot_url","desktop_screenshot_url","email_screenshot_url")})
        self.v["review"] = fixture(["cover","density_rhythm","hierarchy","image_quality","mobile",
                                    "desktop","email","template_fidelity"])
        for k in ("package_sha256","metadata_sha256","email_sha256"):
            self.v["review"][k] = q[k]
        (self.root/"visual_gate.json").write_text(json.dumps(self.v))
        p = gate.check(self.packet, self.root, require_review=False)
        self.packet["review"] = fixture(["facts", "subject", "visual", "service", "dedupe"])
        for k in ("package_sha256","metadata_sha256"):
            self.packet["review"][k] = p[k]
        self.assertEqual(gate.check(self.packet, self.root)["errors"], [])
        (self.root/self.cover["final_file"]).write_bytes(b"corrupt")
        failures = {e["code"] for e in gate.check(self.packet, self.root)["errors"]}
        self.assertTrue({"HASH_MISMATCH","REVIEW_HASH_MISMATCH"} <= failures)

    def test_url_still_required(self):
        self.cover["source_url"] = ""
        errors = gate.check(self.packet, self.root, require_review=False)["errors"]
        self.assertIn("SUBJECT_OR_ORIGIN", {e["code"] for e in errors})

    def test_artwork_still_protected(self):
        self.cover.update(kind="authentic_artwork", artwork_reason="The work is the subject itself.")
        errors = gate.check(self.packet, self.root, require_review=False)["errors"]
        self.assertIn("RIGHTS_MISSING", {e["code"] for e in errors})
