"""Offline regression tests for both channels. Synthetic fixtures never publish."""
import copy
import hashlib
import json
import pathlib
import tempfile
import unittest
from datetime import datetime
from unittest.mock import patch
from zoneinfo import ZoneInfo
from PIL import Image
import render_social as ed
import test_image_policy as reg
import test_metricool_gate as extra
from metricool_gate import preflight
from social_qa import REQUIRED_REVIEW, visual_issues, review_issues, prior_source_hash

NOW=datetime(2026,11,30,10,0,tzinfo=ZoneInfo("America/Sao_Paulo"))
class FixedDate(datetime):
    @classmethod
    def now(cls,tz=None):
        return NOW.astimezone(tz) if tz else NOW.replace(tzinfo=None)

class UnifiedSocialQA(unittest.TestCase):
    def test_cover_and_integer_threshold(self):
        self.assertEqual(visual_issues(["photo"]*4+["poster"]),[])
        self.assertIn("PHOTO_RATIO",[x[0] for x in visual_issues(["photo"]*3+["poster"])])
        self.assertIn("COVER_NOT_AUTHENTIC",[x[0] for x in visual_issues(["poster"]+["photo"]*4)])
        self.assertIn("MEDIA_INVALID",[x[0] for x in visual_issues(["photo"]*4+["synthetic"])])
        self.assertEqual(visual_issues(["artwork"]),[])
        self.assertIn("PHOTO_RATIO",[x[0] for x in visual_issues(["artwork","poster","poster","poster"])])

    def poster(self):
        s=reg.slide("Poster.jpg")
        s.pop("file")
        s.update(asset_type="official_poster",image_url="https://example.org/poster.jpg",source_page_url="https://example.org/show",permission_evidence_url="https://example.org/permission",license="PERMISSAO EDITORIAL",instagram_use_allowed=True)
        return s
    def test_regular_new_poster_cover_rejected(self):
        with self.assertRaisesRegex(ValueError,"COVER_NOT_AUTHENTIC"):
            ed.validate(reg.post("NEW","2026-11-30",[self.poster()]))
    def test_regular_ratio_rejected(self):
        with self.assertRaisesRegex(ValueError,"PHOTO_RATIO"):
            ed.validate(reg.post("NEW","2026-11-30",[reg.slide("A.jpg"),self.poster()]))
    def test_regular_complementary_poster(self):
        self.assertTrue(ed.validate(reg.post("NEW","2026-11-30",[reg.slide(str(i)+".jpg") for i in range(4)]+[self.poster()])))
    def test_grandfathered_old_poster_remains_readable(self):
        self.assertTrue(ed.validate(reg.post("OLD","2026-11-24",[self.poster()])))
    def test_extra_rejects_synthetic_even_with_valid_art_exception(self):
        x=extra.GateTests("test_synthetic_baseline_approved");x.setUp();self.addCleanup(x.doCleanups)
        p=copy.deepcopy(x.base)
        p["editorial_subject_kind"]="authentic_artwork_itself"
        p["artwork_exception_reason"]="Apenas justificativa sintetica longa para teste de obra original."
        p["slides"][0]["media_kind"]="authentic_artwork"
        other=copy.deepcopy(p["slides"][0]);other["media_kind"]="ai_generated";other["source_image_id"]="fixture:other";other["source_image_sha256"]="b"*64
        p["slides"].append(other)
        codes={i["code"] for i in preflight(p,x.root,x.history,extra.NOW)["issues"]}
        self.assertIn("MEDIA_INVALID",codes);self.assertIn("PHOTO_RATIO",codes)
    def test_extra_rejects_cross_channel_source_hash(self):
        x=extra.GateTests("test_synthetic_baseline_approved");x.setUp();self.addCleanup(x.doCleanups)
        x.history["used_sources"]["commons:another-name.jpg"]={"post_id":"REGULAR","channel":"Buffer","source_image_sha256":x.base["slides"][0]["source_image_sha256"]}
        self.assertIn("MEDIA_DUPLICATE",{i["code"] for i in preflight(x.base,x.root,x.history,extra.NOW)["issues"]})
    def test_registry_preserves_previous_hash_and_same_slot_retry(self):
        p=reg.post("NEW","2026-11-30")
        key=ed.image_key(p["slides"][0])
        h=reg.history();h["used_sources"][key]={"post_id":"NEW","source_image_sha256":"b"*64,"channel":"Buffer"}
        n=ed.check_image_uniqueness({"posts":[p]},h)
        self.assertEqual(n[key]["source_image_sha256"],"b"*64)
        self.assertIsNone(prior_source_hash(n,"b"*64,key,"NEW"))
        self.assertEqual(prior_source_hash(n,"b"*64,"another","OTHER"),key)
    def review(self,qa):
        return dict(reviewer_type="assistant",reviewer="ChatGPT fixture",decision="APPROVED",
                    checked_at=NOW.isoformat(),evidence_url="https://example.org/fixture",
                    findings={k:"Observacao sintetica de teste para "+k for k in REQUIRED_REVIEW},
                    reviewed_media_sha256=qa["media_sha256"],reviewed_caption_sha256=qa["caption_sha256"],
                    reviewed_candidate_sha256=qa["candidate_sha256"],reviewed_credits_sha256=qa["credits_sha256"],
                    **{k:True for k in REQUIRED_REVIEW})
    def test_real_render_two_passes_and_tamper(self):
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td);assets=root/"assets";assets.mkdir()
            hist=root/"image-history.json";hist.write_text(json.dumps(reg.history()))
            mf=root/"fila-editorial.json";p=reg.post("ENTRESSALA-IG-20261130-TEST","2026-11-30")
            def write():
                mf.write_text(json.dumps({"brand":"ENTRESSALA","channel":"@entressala_","posts":[p]},ensure_ascii=False))
            def item():
                return json.loads((root/"fila-publicavel.json").read_text())["posts"][0]
            def fake_photo(*args,**kwargs):
                im=Image.effect_noise((1080,1350),90).convert("RGB")
                im.info["entressala_source_sha256"]="c"*64
                return im
            write()
            with patch.object(ed,"ROOT",root),patch.object(ed,"ASSET_DIR",assets),patch.object(ed,"IMAGE_HISTORY_FILE",hist),patch.object(ed,"datetime",FixedDate),patch.object(ed,"fetch_photo",side_effect=fake_photo) as fetch:
                ed.render(mf)
                a=item();self.assertFalse(a["assetsReady"]);self.assertEqual(a["editorial_qa"]["status"],"PENDING_REVIEW")
                folder=assets/p["id"];preview=json.loads((folder/"QA-PREVIEW.json").read_text())
                self.assertEqual(preview["media"][0]["final_sha256"],hashlib.sha256((folder/"01.jpg").read_bytes()).hexdigest())
                self.assertTrue(preview["media"][0]["preview_jpeg_base64"])
                p["editorial_review"]=self.review(a["editorial_qa"]);write()
                ed.render(mf)
                b=item();self.assertTrue(b["assetsReady"],b["editorial_qa"]);self.assertEqual(b["editorial_qa"]["status"],"APPROVED");self.assertEqual(fetch.call_count,1)
                # Any edited byte invalidates the receipt even when the cache is reused.
                altered=Image.effect_noise((1080,1350),100).convert("RGB");altered.save(folder/"01.jpg","JPEG",quality=89)
                ed.render(mf);c=item();self.assertFalse(c["assetsReady"]);self.assertEqual(c["editorial_qa"]["status"],"BLOCKED_REVIEW")
                self.assertEqual(fetch.call_count,1)
    def test_review_future_or_missing_timestamp(self):
        qa={"media_sha256":["c"*64],"caption_sha256":hashlib.sha256(b"final caption").hexdigest(),"candidate_sha256":"a"*64,"credits_sha256":"b"*64}
        r=self.review(qa);self.assertEqual(review_issues(r,qa["media_sha256"],"final caption",NOW),[])
        r["checked_at"]="2026-12-01T10:00:00-03:00"
        self.assertIn("REVIEW_STALE",[x[0] for x in review_issues(r,qa["media_sha256"],"final caption",NOW)])
    def test_review_caption_changed(self):
        qa={"media_sha256":["c"*64],"caption_sha256":hashlib.sha256(b"final caption").hexdigest(),"candidate_sha256":"a"*64,"credits_sha256":"b"*64}
        r=self.review(qa);self.assertIn("REVIEW_CONTENT_MISMATCH",[x[0] for x in review_issues(r,qa["media_sha256"],"changed caption",NOW)])
if __name__=="__main__":
    unittest.main(verbosity=2)
