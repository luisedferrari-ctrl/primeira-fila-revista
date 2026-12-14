"""Isolated fixtures. No writes to any checkout or external service."""
import json
import tempfile
import unittest
from pathlib import Path
import entressala_release as rel
from entressala_site_smoke import targets_for, validate, canonical_preview


class ReleaseTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name)
        self.day = "2026-12-17"
        self.root = self.repo/"edicoes"/self.day
        self.name = "dados/edicao-" + self.day + ".json"
        self.uid = "EC-" + self.day
        self.meta = dict(brand="ENTRESSALA", id=self.uid, editionId=self.uid, date=self.day,
                         publicUrl=rel.SITE+"/edicoes/"+self.day+"/", status="PUBLISHED",
                         qaPending=[], features=[1,2,3,4], highlights=[5,6], title="QA")
        self.review = dict(decision="APPROVED", browser_commit="a"*40, browser_run_url=rel.RUN+"2")
        self.visual = dict(id=self.uid, template_version=rel.TEMPLATE, email_units=dict(a=1,b=2,c=3))
        self.packet = dict(id=self.uid, channel="revista", cover_id="a")
        self.home = self.repo/"index.html"
        self.home.write_text(f'<a href="/edicoes/{self.day}/">ENTRESSALA</a>')
        self.save(self.name, self.meta)
        self.save("email-preview.html", "preview")
        self.save("assets/x.jpg", "image")
        from entressala_site_smoke import INDEX_MARKERS, CSS_MARKERS, JS_MARKERS
        self.save("index.html","ENTRESSALA "+" ".join(INDEX_MARKERS))
        self.save("estilo.css"," ".join(CSS_MARKERS))
        self.save("agenda.js"," ".join(JS_MARKERS))
        for i in range(4):
            self.save(f"materias/m{i}/index.html", "ENTRESSALA "+INDEX_MARKERS[0])
        files={f.relative_to(self.root).as_posix():rel.sha(f.read_bytes())
               for f in self.root.rglob("*") if f.is_file()}
        rv=dict(self.review, package_sha256=rel.digest(files),
                metadata_sha256=rel.digest(dict(cor09=self.visual,cor05=self.packet)),
                email_sha256=files["email-preview.html"])
        self.visual["review"]=rv
        self.save("visual_gate.json",self.visual)
        files["visual_gate.json"]=rel.sha((self.root/"visual_gate.json").read_bytes())
        self.packet["review"]=dict(self.review, package_sha256=rel.digest(files),
                                    metadata_sha256=rel.digest(self.packet))
        self.save("editorial_gate.json", self.packet)
        self.run_data=dict(id=7, head_branch="main", event="push", status="completed",
                           conclusion="success", repository=dict(full_name=rel.REPO),
                           path=".github/workflows/entressala-site-smoke.yml",head_sha="a"*40)

    def save(self, name, value):
        p=self.root/name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(value) if isinstance(value, dict) else value)

    def check(self):
        return rel.inspect(self.repo,self.day,lambda *_: b"{}")[0]

    def receipt(self, **changes):
        day="2026-12-10"
        base={"title":"QA","qaPending":[]}
        data=dict(base, publicationEvidence=rel.RUN+"7", publicationVerification="VERIFIED_PRODUCTION_SMOKE",
                  publishedVerifiedAt="2026-12-10T21:00:00-03:00")
        data.update(changes)
        def source(repo,date,n):
            self.assertEqual((date,n),(day,"7"))
            return json.dumps(base).encode()
        return rel.approved_data(self.repo,day,data,b"",source)[1]

    def test_base(self):
        self.assertEqual(self.check(),"BASE")
        layout,targets=targets_for(self.repo,self.day)
        self.assertEqual(layout,"COR10-BASE")
        self.assertEqual(len(targets),len(list(p for p in self.root.rglob("*") if p.is_file()))+1)
        self.assertTrue(all(validate(t,200,b"stale") for t in targets))

    def test_comment_is_not_a_link(self):
        self.home.write_text(f"ENTRESSALA <!-- /edicoes/{self.day}/ -->")
        with self.assertRaisesRegex(ValueError,"HOME_LINK"): targets_for(self.repo,self.day)

    def test_old_home(self):
        self.home.write_text("ENTRESSALA /edicoes/2026-12-10/")
        with self.assertRaises(ValueError): targets_for(self.repo,self.day)

    def test_verified(self):
        self.assertEqual(self.receipt(),"VERIFIED")
        self.assertEqual(rel.verify_run(self.run_data,"7"),"a"*40)

    def test_partial(self):
        self.save(self.name,dict(self.meta,publishedVerifiedAt="today"))
        with self.assertRaisesRegex(ValueError,"PARTIAL_PROOF"): self.check()

    def test_wrong_run(self):
        for k,v in dict(status="queued", conclusion="failure",head_sha="abc",event="workflow_dispatch",
                        id=8,path="other",head_branch="qa",repository={}).items():
            with self.subTest(k=k),self.assertRaises(ValueError):
                rel.verify_run(dict(self.run_data, **{k:v}), "7")

    def test_bad_proof(self):
        for bad in [dict(publicationEvidence=rel.RUN+"7?url=evil"), dict(publicationVerification="OK"),
                    dict(publishedVerifiedAt="2099-01-01T00:00:00Z"),dict(publishedVerifiedAt="2026-12-09T22:00:00Z"),
                    dict(publishedVerifiedAt="2026-12-10"),dict(title="NEW"),dict(qaPending=["smoke"])]:
            with self.subTest(bad=bad),self.assertRaises(ValueError): self.receipt(**bad)

    def test_wrong_id(self):
        self.save(self.name,dict(self.meta,id="EC-2026-12-10"))
        with self.assertRaisesRegex(ValueError,"EDITION"): self.check()

    def test_preview_canonical(self):
        url = self.meta["publicUrl"]+"email-preview"
        self.assertTrue(canonical_preview(url+".html",url))
        for wrong in [url+"?x",url+"/",url.replace("17","10"),url.replace("https:","http:"),
                      url.replace(".dev/",".dev.invalid/"),self.meta["publicUrl"]]:
            with self.subTest(wrong=wrong):
                self.assertFalse(canonical_preview(url+".html",wrong))
        self.assertFalse(canonical_preview(rel.SITE+"/index.html",rel.SITE+"/index"))

    def test_duplicate_key(self):
        with self.assertRaises(ValueError): rel.load(b'{"id":"A","id":"B"}')

    def test_missing_image(self):
        (self.root/"assets/x.jpg").unlink()
        with self.assertRaisesRegex(ValueError,"COR05"): self.check()

    def test_replaced_image(self):
        self.save("assets/x.jpg","other")
        with self.assertRaisesRegex(ValueError,"COR05"): self.check()

    def test_replaced_email(self):
        self.save("email-preview.html","different")
        with self.assertRaisesRegex(ValueError,"EMAIL"): self.check()

    def test_cross_review(self):
        self.visual["review"]["browser_commit"]="b"*40
        self.save("visual_gate.json",self.visual)
        with self.assertRaisesRegex(ValueError,"REVIEW"): self.check()

    def test_review_metadata(self):
        self.save("editorial_gate.json",dict(self.packet,other=True))
        with self.assertRaisesRegex(ValueError,"COR05"): self.check()

    def test_symlink(self):
        (self.root/"asset").symlink_to(self.home)
        with self.assertRaisesRegex(ValueError,"SYMLINK"): self.check()

    def test_not_ready(self):
        self.save(self.name,dict(self.meta,qaPending=["A01"]))
        with self.assertRaisesRegex(ValueError,"EDITION"): self.check()

    def test_ambiguous_receipt(self):
        d=dict(publicationEvidence=rel.RUN+"7",publicationVerification="VERIFIED_PRODUCTION_SMOKE",
               publishedVerifiedAt="2026-12-10T21:00:00-03:00")
        with self.assertRaisesRegex(ValueError,"CIRCULAR_PROOF"):
            rel.approved_data(self.repo,"2026-12-10",d,b"",lambda *_:json.dumps(d).encode())
