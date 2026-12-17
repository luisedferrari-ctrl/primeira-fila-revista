"""Offline regression tests. Synthetic photos and receipts never leave a temp folder."""
import copy
import hashlib
import io
import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo
from PIL import Image
import render_social as render
import test_image_policy as fixtures
import test_bridge_contract as bridge
import test_social_qa as social
import photo_check

DAY = "2026-12-17"
NOW = datetime(2026,12,17,14,0,tzinfo=ZoneInfo("America/Sao_Paulo"))


class Clock(datetime):
    @classmethod
    def now(cls, tz=None):
        return NOW.astimezone(tz) if tz else NOW.replace(tzinfo=None)


class PhotoTests(unittest.TestCase):
    def setUp(self):
        self.post = fixtures.post("ENTRESSALA-IG-20261217-FIXTURE", DAY)
        self.post.update(valid_through_local_date=DAY, verified_at=DAY)
        self.slide = self.post["slides"][0]
        for k in ("photographer","rights_checked_at","license","license_url","file"):
            del self.slide[k]
        self.slide.update(asset_type="web_photo",image_url="https://example.org/photo.jpg",
                          photo_check=dict(run_id="123456",width=960,height=980,bytes=32000,sha256="a"*64))

    def test_photo_with_no_license_byline_or_press_package(self):
        for kind in ("web_photo","photo","authorized_photo","press_photo"):
            with self.subTest(kind=kind):
                self.slide["asset_type"]=kind
                self.assertTrue(render.validate(self.post))
                credit=render.create_credits(self.post)
                self.assertIn(self.slide["image_url"],credit)
                self.assertNotIn("Fotografia autorizada",credit)
                self.assertIn("autoria não informada",credit)
        self.slide.update(file="Original.jpg",asset_type="photo")
        self.slide.pop("image_url")
        self.assertTrue(render.validate(self.post))
        self.assertIn("commons.wikimedia.org",render.create_credits(self.post))

    def test_missing_source_subject_or_quality_and_duplicate(self):
        for field,value in (("image_url",""),("image_url","http://example.org/b.jpg"),
                            ("image_url","https://localhost/b.jpg"),("specific_to_subject",False),("photo_check",None)):
            with self.subTest(field=field,value=value),self.assertRaises(ValueError):
                p=copy.deepcopy(self.post)
                p["slides"][0][field]=value
                render.validate(p)
        old=dict(self.slide,asset_type="press_photo")
        self.assertEqual(render.image_key(old),render.image_key(self.slide))
        h=fixtures.history()
        h["used_sources"][render.image_key(old)]={"post_id":"OTHER"}
        with self.assertRaises(ValueError):
            render.check_image_uniqueness({"posts":[self.post]},h)

    def test_two_pass_render_credits_and_tamper(self):
        buf=io.BytesIO()
        Image.effect_noise((1000,1100),85).convert("RGB").save(buf,"JPEG",quality=90)
        pic,info=photo_check.measure(buf.getvalue(),"test")
        self.slide.update(photographer="Foto de teste",photo_check=dict(info,run_id="123456"))
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            mf=root/"fila-editorial.json"
            assets=root/"assets"
            history=root/"image-history.json"
            history.write_text(json.dumps(fixtures.history()))
            def run():
                mf.write_text(json.dumps(dict(brand="ENTRESSALA",channel="@entressala_",posts=[self.post])))
                render.render(mf)
                return json.loads((root/"fila-publicavel.json").read_text())["posts"][0]
            with patch.object(render,"ROOT",root),patch.object(render,"ASSET_DIR",assets),patch.object(render,"IMAGE_HISTORY_FILE",history),patch.object(render,"datetime",Clock),patch.object(render,"fetch_photo",return_value=pic):
                a=run()
                self.assertFalse(a["assetsReady"])
                q=a["editorial_qa"]
                self.assertEqual(q["photo_source_policy"],"public")
                self.assertEqual(q["status"],"PENDING_REVIEW")
                md=assets/self.post["id"]/"CREDITOS.md"
                self.assertIn("Foto de teste",md.read_text())
                review=social.UnifiedSocialQA().review(q)
                review["checked_at"]=NOW.isoformat()
                del review["rights_evidence_checked"],review["findings"]["rights_evidence_checked"]
                self.post["editorial_review"]=review
                b=run()
                self.assertTrue(b["assetsReady"],b["editorial_qa"])
                expected=self.post["caption"]+"\n\nCréditos: "+b["credits_document"]
                self.assertEqual(b["editorial_qa"]["caption_sha256"],hashlib.sha256(expected.encode()).hexdigest())
                del review["visual_mobile_checked"]
                self.assertFalse(run()["assetsReady"])

    def test_approved_legacy_caption_and_credit_bytes_stay_stable(self):
        post=fixtures.post("FIXTURE",DAY)
        post["editorial_review"]={"decision":"APPROVED","checked_at":DAY+"T09:58:57-03:00"}
        self.assertEqual(render.create_credits(post),render.create_credits(dict(post,publish_local_date="2026-12-16")))
        self.assertEqual(render.final_caption(post,"https://example.org/credits"),post["caption"]+"\n\nCréditos e licença: https://example.org/credits")

    def test_cannot_reject_all_items_for_photo_rights(self):
        b=bridge.BridgeTests()
        b.setUp()
        self.addCleanup(b.doCleanups)
        start=dict(b.start, date=DAY,at=DAY+"T09:00:00-03:00")
        stop=dict(start,status="BLOCKED_ACCESS",stage="RIGHTS",reason="No permission record for this photograph.",evaluations=[])
        with self.assertRaisesRegex(ValueError,"not an access blocker"):
            bridge.validate_final(stop,start,DAY,"09",b.ed,b.items)
