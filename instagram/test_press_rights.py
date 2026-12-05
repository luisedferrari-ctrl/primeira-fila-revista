"""Synthetic fixtures only. No actual posting or permission claims."""
import copy, hashlib, unittest
from PIL import Image
import render_social as render
import test_image_policy as reg
import test_metricool_gate as extra
from press_rights import valid_press_basis
from metricool_gate import preflight
from editorial_option_b import draw_news_first_card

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

URL="https://example.org/press.jpg"

class PressPhotoTest(unittest.TestCase):
    def regular(self):
        p=reg.post("TEST-PRESS","2026-12-07")
        r=press("regular", URL)
        s=p["slides"][0]
        s.pop("file");s.pop("license_url")
        s.update(asset_type="press_photo",license=r["license"],image_url=URL,
                 source_page_url=r["evidence_url"],press_rights=r,
                 photographer=r["credit"],context="DIVULGACAO OFICIAL")
        p["caption"]+="\nFoto: "+r["credit"]
        return p

    def test_regular_passes_without_permission(self):
        p=self.regular()
        self.assertTrue(render.validate(p))
        self.assertNotIn("instagram_use_allowed",p["slides"][0])
        self.assertNotIn("permission_evidence_url",p["slides"][0])
        self.assertIn("sem autorização expressa",render.create_credits(p))

    def test_regular_random_public_post_rejected(self):
        p=self.regular()
        p["slides"][0]["press_rights"]["editorial_dissemination_supported"]=False
        with self.assertRaisesRegex(ValueError,"editorial basis"):
            render.validate(p)

    def test_regular_missing_credit_rejected(self):
        p=self.regular()
        p["caption"]=p["caption"].replace(p["slides"][0]["photographer"],"")
        with self.assertRaisesRegex(ValueError,"editorial basis"):
            render.validate(p)

    def test_regular_same_key_as_prior_official_photo(self):
        s=self.regular()["slides"][0]
        a=copy.deepcopy(s);a["asset_type"]="authorized_photo"
        self.assertEqual(render.image_key(s),render.image_key(a))

    def test_regular_integral_photo_pixels(self):
        p=self.regular()
        img=Image.new("RGB",(940,610),(201,60,30))
        card=render.draw_card(img,p["slides"][0],1,1,fresh=True)
        self.assertEqual(card.size,(1080,1350))
        self.assertEqual(card.crop((70,135,1010,745)).tobytes(),img.tobytes())

    def test_news_integral_photo_pixels(self):
        p=self.regular()
        s=p["slides"][0];s["service_index"]=0
        img=Image.new("RGB",(950,485),(201,60,30))
        card=draw_news_first_card(img,p,s,1,1,render.get_font)
        self.assertEqual(card.size,(1080,1350))
        self.assertEqual(card.crop((65,177,1015,662)).tobytes(),img.tobytes())

    def test_evidence_rejects_known_restriction_wrong_channel_missing_release_and_fake_permission(self):
        r=press("regular",URL)
        kwargs=dict(channel="regular",original_url=URL,sources=["https://example.org/official"],credit=r["credit"],authentic=True)
        self.assertTrue(valid_press_basis(r,**kwargs))
        for key,value in [("restriction_conflict",True),("channels",["revista"]),("evidence_url","https://example.org/other"),("express_permission",True),("photo_transform","crop"),("distribution_evidence",""),("source_image_url","https://example.org/other.jpg"),("published_on","2027-01-01"),("checked_at","2026-11-25")]:
            with self.subTest(key=key):
                x=copy.deepcopy(r);x[key]=value
                self.assertFalse(valid_press_basis(x,**kwargs))

    def extra_fixture(self):
        f=extra.GateTests("test_synthetic_baseline_approved");f.setUp();self.addCleanup(f.doCleanups)
        p=f.base;r=press("metricool_extra",URL)
        r["evidence_url"]=p["official_source"]["url"]
        p["slides"][0].update(source_image_url=URL,rights=r)
        p["caption"]+=" Foto: "+r["credit"]+" "+r["evidence_url"]
        p["editorial_review"]["reviewed_caption_sha256"]=hashlib.sha256(p["caption"].encode()).hexdigest()
        return f,p

    def test_metricool_passes_without_permission(self):
        f,p=self.extra_fixture()
        result=preflight(p,f.root,f.history,extra.NOW)
        self.assertTrue(result["publish_permitted"],result)

    def test_metricool_fake_basis_rejected(self):
        f,p=self.extra_fixture()
        p["slides"][0]["rights"]["source_is_official_press_material"]=False
        result=preflight(p,f.root,f.history,extra.NOW)
        self.assertIn("RIGHTS_MISSING",[i["code"] for i in result["issues"]])

    def test_metricool_review_hash_still_required(self):
        f,p=self.extra_fixture()
        p["caption"]+=" different"
        result=preflight(p,f.root,f.history,extra.NOW)
        self.assertIn("REVIEW_CONTENT_MISMATCH",[i["code"] for i in result["issues"]])
