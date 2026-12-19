"""Synthetic test fixtures only; no approval of real editorial content."""
import json
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from revista_visual import check_visual, sha, VERSION, SITE
from editorial_gate import valid_editorial_rights, legacy_rights_ok

class VisualTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.r=Path(self.tmp.name)
        self.id="EC-2026-12-10"
        self.meta={"features":[{"id":"a"}],"news":[{"id":"b"}],"highlights":[{"id":"c","source":"https://example.org/c"},{"id":"d","source":"https://example.org/d"},{"id":"e","source":"https://example.org/e"}]}
        self.units=[]
        cards=[]
        mails=[]
        for i,ident in enumerate("abcde"):
            name=ident+".jpg"
            Image.new("RGB",(120,80),(i*45,20,90)).save(self.r/name)
            h=sha(self.r/name)
            rights={"license":"CC BY 4.0","holder":"Fixture","credit":"Credito fixture "+ident,"evidence_url":"https://example.org/rights","channels":["revista"],"checked_at":"2026-12-10"}
            u={"id":ident,"kind":"photo","source_url":"https://example.org/img/"+ident,"source_key":"fixture:"+ident,"source_file":name,"final_file":name,"source_sha256":h,"final_sha256":h,"depicts":"Synthetic fixture only","subject_specific":True,"context":"Test fixture only","rights":rights,"sources":["https://example.org/"+ident],"checked_at":"2026-12-10"}
            self.units.append(u)
            image=('<img alt="Fixture photo" '+('data-entressala-cover ' if ident=="a" else '')+'src="'+name+'">Credito fixture '+ident)
            cards.append('<article data-entressala-unit="'+ident+'">'+image+'</article>')
            if ident in "abc":
                mails.append('<td data-entressala-email-unit="'+ident+'"><img alt="Fixture" src="'+SITE+'/edicoes/2026-12-10/'+name+'">Credito fixture '+ident+'</td>')
        self.packet={"id":self.id,"index":"index.html","cover_id":"a","units":self.units[:2]}
        self.v={"version":VERSION,"id":self.id,"density_target_note":"Synthetic five-item test only, not a real weekly edition or an approval.","highlights":self.units[2:],"email_units":{x:"Synthetic test-only rights basis, not an approval." for x in "abc"}}
        (self.r/"index.html").write_text("".join(cards))
        (self.r/"email-preview.html").write_text('<a href="'+SITE+'/edicoes/2026-12-10/">Read</a><table><tr>'+"".join(mails)+'</tr></table>')
    def check(self,review=False):
        (self.r/"visual_gate.json").write_text(json.dumps(self.v))
        return check_visual(self.r,self.meta,self.packet,review,valid_editorial_rights,legacy_rights_ok)
    def code(self,expected):
        self.assertIn("COR09_"+expected,[e["code"] for e in self.check()["errors"]])
    def test_positive(self):
        r=self.check()
        self.assertEqual((r["photo_count"],r["denominator"],r["minimum"]),(5,5,5))
        self.assertEqual(r["errors"],[])
        self.assertEqual((r["main_photo_count"],r["main_minimum"],r["highlight_photo_count"],r["highlight_minimum"]),(2,2,3,3))
    def test_omitted_highlight(self):
        self.v["highlights"].pop()
        self.code("DENOMINATOR")
    def test_80_percent_no_longer_sufficient(self):
        self.v["highlights"][1]={"id":"d","kind":"typography","reason":"Synthetic typography exception","attempts":["Synthetic attempt one","Synthetic attempt two"]}
        self.code("PHOTO_RATIO")
        self.code("HIGHLIGHT_PHOTO_RATIO")
    def test_missing_main(self):
        self.packet["units"][1]={"id":"b","kind":"typography","reason":"Synthetic typography exception","attempts":["Synthetic attempt one","Synthetic attempt two"]}
        self.code("MAIN_PHOTO_RATIO")
    def test_small_edition_needs_specific_explanation(self):
        self.v.pop("density_target_note")
        self.code("DENSITY_TARGET_NOTE")
    def test_email_minimum(self):
        self.v["email_units"].pop("c")
        p=self.r/"email-preview.html"
        import re
        p.write_text(re.sub(r'<td data-entressala-email-unit="c">.*?</td>',"",p.read_text()))
        self.code("EMAIL_STRUCTURE")
    def test_hidden_image(self):
        p=self.r/"index.html"
        p.write_text(p.read_text().replace('src="c.jpg"','hidden src="c.jpg"'))
        self.code("CARD_IMAGE")
    def test_changed_bytes(self):
        (self.r/"c.jpg").write_bytes(b"corrupt")
        self.code("HASH")
    def test_archive_without_reason(self):
        self.v["highlights"][0].update(archive=True,context="Arquivo synthetic fixture")
        self.code("ARCHIVE_JUSTIFICATION")
    def test_missing_review(self):
        self.assertIn("COR09_AESTHETIC_REVIEW",[e["code"] for e in self.check(True)["errors"]])
    def test_email_mismatch(self):
        p=self.r/"email-preview.html"
        p.write_text(p.read_text().replace("/c.jpg","/d.jpg"))
        self.code("EMAIL_IMAGE_OR_CREDIT")

    def test_nine_highlights_rounds_to_nine(self):
        self.extend_highlights(9)
        r=self.check()
        self.assertEqual((r["highlight_minimum"],r["minimum"]),(9,11))
        self.assertEqual(r["errors"],[])
        self.mark_last_text()
        self.code("HIGHLIGHT_PHOTO_RATIO")

    def test_ten_highlights_one_documented_exception(self):
        self.extend_highlights(10)
        self.mark_last_text()
        r=self.check()
        self.assertEqual((r["highlight_photo_count"],r["highlight_minimum"]),(9,9))
        self.assertEqual(r["errors"],[])
        self.v["highlights"][-2]={"id":self.v["highlights"][-2]["id"],"kind":"typography","reason":"Synthetic typography exception","attempts":["Synthetic attempt one","Synthetic attempt two"]}
        self.code("HIGHLIGHT_PHOTO_RATIO")

    def extend_highlights(self,total):
        import copy
        p=self.r/"index.html"
        for i in range(3,total):
            ident="extra"+str(i)
            name=ident+".jpg"
            Image.new("RGB",(120,80),(10,20*i,120)).save(self.r/name)
            h=sha(self.r/name)
            u=copy.deepcopy(self.units[2])
            source="https://example.org/"+ident
            u.update(id=ident,source_url=source,source_key="fixture:"+ident,source_file=name,final_file=name,source_sha256=h,final_sha256=h,sources=[source])
            u["rights"]["credit"]="Credito fixture "+ident
            self.meta["highlights"].append({"id":ident,"source":source})
            self.v["highlights"].append(u)
            p.write_text(p.read_text()+'<article data-entressala-unit="'+ident+'"><img alt="Fixture photo" src="'+name+'">Credito fixture '+ident+'</article>')

    def mark_last_text(self):
        ident=self.v["highlights"][-1]["id"]
        self.v["highlights"][-1]={"id":ident,"kind":"typography","reason":"Synthetic typography exception","attempts":["Synthetic attempt one","Synthetic attempt two"]}
