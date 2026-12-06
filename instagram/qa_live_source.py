"""Read-only origin integration. Synthetic test packets never enter the production queue."""
from copy import deepcopy
from pathlib import Path
import json, unittest
from pipeline_preflight import latest_edition, inspect_queue, SITE
from editorial_origin import validate_origin_membership
from test_image_policy import post

SOURCE = Path("canonical-source")
TODAY = "2026-12-07"
EDITION = "EC-2026-12-05"

class LiveSourceCompatibility(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.edition = latest_edition(SOURCE, TODAY)
        cls.manifest = json.loads((SOURCE/"edicoes/2026-12-05/dados/edicao-2026-12-05.json").read_text())

    def test_latest_verified_public_issue(self):
        self.assertEqual(self.edition["id"], EDITION)
        self.assertEqual(len(self.edition["articles"]), 4)
        self.assertEqual(len(self.edition["highlights"]), 11)
        self.assertEqual(self.edition["excluded_highlights"], {})
        self.assertEqual(self.edition["publication_evidence"], "https://github.com/luisedferrari-ctrl/primeira-fila-revista/actions/runs/47601239008")

    def test_every_real_origin_is_accepted(self):
        for article in self.edition["articles"]:
            validate_origin_membership({"source_edition_id": EDITION,
                "source_article_url": self.edition["url"]+"materias/"+article+"/"}, self.edition)
        for ident, h in self.edition["highlights"].items():
            validate_origin_membership({"source_edition_id": EDITION,
                "source_item_kind": "highlight", "source_item_id": ident,
                "source_article_url": h["url"], "factual_sources": [h["factual_source"]]}, self.edition)

    def fixture(self):
        p = post("TEST-ONLY-NEVER-PUBLISH", TODAY)
        h = self.edition["highlights"]["danca"]
        p.update(source_edition_id=EDITION,source_item_kind="highlight",source_item_id="danca",
                 source_article_url=h["url"],verified_at=TODAY,valid_through_local_date="2026-12-12")
        # Deliberately synthetic caption/photo from existing fixtures; this
        # proves structure and origin only, not current facts or image rights.
        p["factual_sources"].append(h["factual_source"])
        return p

    def gate(self, posts):
        return inspect_queue({"brand":"ENTRESSALA","channel":"@entressala_","posts":posts},self.edition,TODAY)

    def test_structural_candidate(self):
        self.assertEqual(self.gate([self.fixture()]),"TEST-ONLY-NEVER-PUBLISH")

    def test_wrong_edition_or_source_rejected(self):
        p=self.fixture(); p["source_edition_id"]="EC-2026-12-03"
        with self.assertRaises(ValueError): self.gate([p])
        p=self.fixture(); p["source_article_url"]=self.edition["url"]+"#destaques"
        with self.assertRaises(ValueError): self.gate([p])
        p=self.fixture(); p["factual_sources"]=["https://example.org/official"]
        with self.assertRaises(ValueError): self.gate([p])

    def test_no_candidate_or_multiple_candidates_fail(self):
        with self.assertRaises(ValueError): self.gate([])
        p=self.fixture(); other=deepcopy(p); other["id"]="TEST-ONLY-SECOND"
        with self.assertRaises(ValueError): self.gate([p,other])

    def test_expired_or_unapproved_block(self):
        p=self.fixture(); p["verified_at"]="2026-12-04"
        with self.assertRaises(ValueError): self.gate([p])
        p=self.fixture(); p["approved"]=False
        with self.assertRaises(ValueError): self.gate([p])

if __name__=="__main__":
    unittest.main(verbosity=2)
