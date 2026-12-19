"""Regression tests against the actual legacy edition and approved COR10 renderer."""
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from entressala_site_smoke import (
    TEMPLATE, Target, latest_edition, targets_for, validate
)

class SummerRelease(unittest.TestCase):
    def test_variant(self):
        from entressala_site_smoke import edition_markers
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            v=root/"visual_gate.json"
            v.write_text('{"template_version":"entressala-editorial-template-v1"}')
            self.assertEqual(edition_markers(root,"2027-01-14")[0], TEMPLATE)
            v.write_text('{"template_version":"entressala-editorial-template-v1","template_variant":"entressala-editorial-template-v1.1-verao"}')
            for day in ("2026-12-19","2027-01-21","2027-03-20"):
                marker,required=edition_markers(root,day)
                self.assertIn("v1.1-verao",marker)
                self.assertIn('id="verao"',required)
                self.assertIn('data-entressala-cover',required)
            self.assertEqual(edition_markers(root,"2027-03-21")[0],TEMPLATE)
            v.write_text('{"template_variant":"other"}')
            with self.assertRaises(ValueError):
                edition_markers(root,"2027-01-21")

class SmokeContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Copy, never modify the historical edition or main worktree.
        from revista_template import render_files, VERSION
        cls.repo = Path.cwd()
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.root = Path(cls.tmp.name)
        shutil.copyfile(cls.repo/"index.html", cls.root/"index.html")
        src = cls.repo/"edicoes/2026-12-05"
        cls.day = "2026-12-05"
        cls.edition = cls.root/"edicoes"/cls.day
        shutil.copytree(src, cls.edition)
        cls.legacy = targets_for(cls.root, cls.day)
        packet = json.loads((cls.edition/"editorial_gate.json").read_text())
        meta = json.loads((cls.edition/packet["edition_manifest"]).read_text())
        visual = json.loads((cls.edition/"visual_gate.json").read_text())
        visual["template_version"] = VERSION
        for rel, body in render_files(meta, packet, visual).items():
            (cls.edition/rel).parent.mkdir(parents=True, exist_ok=True)
            (cls.edition/rel).write_bytes(body.encode("utf-8"))
        cls.cor10 = targets_for(cls.root, cls.day)

    def test_actual_legacy_edition(self):
        layout, targets = self.legacy
        self.assertEqual(layout, "LEGADO")
        self.assertEqual(len(targets), 19)
        self.assertEqual(next(t.markers for t in targets if t.route.endswith("estilo.css")), ("cover",))

    def test_actual_cor10_render_without_old_marker(self):
        layout, targets = self.cor10
        self.assertEqual(layout, "COR10")
        css = next(t for t in targets if t.route.endswith("estilo.css"))
        self.assertNotIn("cover", css.path.read_text().lower())
        self.assertIsNone(validate(css, 200, css.path.read_bytes()))

    def test_actual_cor10_all_routes(self):
        layout, targets = self.cor10
        self.assertEqual(len(targets), 19)
        for t in targets:
            with self.subTest(t.route):
                self.assertIsNone(validate(t, 200, t.path.read_bytes()))

    def test_main_articles_and_compact_notes_are_distinguished(self):
        targets = self.cor10[1]
        primary = [t for t in targets if "/materias/" in t.route and "/destaque-" not in t.route]
        notes = [t for t in targets if "/materias/destaque-" in t.route]
        self.assertEqual((len(primary), len(notes)), (4, 11))
        self.assertTrue(all(TEMPLATE in t.markers for t in primary))
        self.assertTrue(all(TEMPLATE not in t.markers and t.exact for t in notes))

    def test_cor10_wrong_or_stale_css_rejected(self):
        t = next(t for t in self.cor10[1] if t.route.endswith("estilo.css"))
        self.assertIsNotNone(validate(t, 200, b".cover{color:red}"))
        self.assertIn("SHA-256", validate(t, 200, t.path.read_bytes()+b"\n"))

    def test_cor10_wrong_or_stale_article_rejected(self):
        t = next(t for t in self.cor10[1] if "/materias/" in t.route)
        self.assertIsNotNone(validate(t, 200, b"<html>ENTRESSALA</html>"))
        self.assertIn("SHA-256", validate(t, 200, t.path.read_bytes()+b"\n"))

    def test_noindex_and_http_error_still_block(self):
        t = self.cor10[1][1]
        self.assertIn("NOINDEX", validate(t, 200, t.path.read_bytes()+b'<meta name="robots" content="noindex">'))
        self.assertEqual(validate(t, 404, t.path.read_bytes()), "HTTP 404")

    def test_future_legacy_layout_rejected(self):
        future = self.root/"edicoes/2026-12-10"
        future.mkdir(exist_ok=True)
        (future/"index.html").write_text("ENTRESSALA")
        try:
            with self.assertRaisesRegex(ValueError, "COR10 obrigatoria"):
                targets_for(self.root, "2026-12-10")
        finally:
            shutil.rmtree(future)

    def test_legacy_marker_and_status_not_weakened(self):
        t = Target("/edicoes/old/estilo.css", self.edition/"estilo.css", ("cover",))
        self.assertIsNone(validate(t, 200, b".cover{color: red}"))
        self.assertIsNotNone(validate(t, 200, b".unrelated{color: red}"))
        self.assertIsNotNone(validate(t, 503, b".cover{color: red}"))

    def test_latest_edition(self):
        self.assertEqual(latest_edition(self.root), self.day)

    def test_legacy_primary_minimum_not_replaced_by_compact_notes(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            d = root/"edicoes/2026-12-03"
            d.mkdir(parents=True)
            (d/"index.html").write_text("ENTRESSALA")
            for n in range(4):
                p = d/f"materias/destaque-{n}/index.html"
                p.parent.mkdir(parents=True)
                p.write_text("ENTRESSALA")
            with self.assertRaisesRegex(ValueError, "tres reportagens principais"):
                targets_for(root, "2026-12-03")

if __name__ == "__main__":
    unittest.main(verbosity=2)
