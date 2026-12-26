"""Synthetic data only; the browser preview checks historical, not newly approved, arts."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from editorial_gate import VERSION, REVIEW_KEYS, check, sha

class GateTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.units=[]
        self.items=[]
        for i in range(5):
            ident="a"+str(i)
            photo=i<4
            folder=self.root/"materias"/ident
            folder.mkdir(parents=True)
            self.items.append({"id":ident,"relativeUrl":"materias/"+ident+"/"})
            u={"id":ident,"page":"materias/"+ident+"/index.html","class":"event","service":"Data, local e ingresso de teste","subject":"Fixture "+ident,"sources":["https://example.org/source"],"checked_at":"2026-11-28","kind":"photo" if photo else "typography"}
            if photo:
                for name in ["source.jpg","final.jpg"]:
                    Image.new("RGB",(1080,1350),(40*i+10,20,50)).save(folder/name)
                u.update(source_file="materias/"+ident+"/source.jpg",final_file="materias/"+ident+"/final.jpg",source_sha256=sha(folder/"source.jpg"),final_sha256=sha(folder/"final.jpg"),source_url="https://example.org/"+ident,source_key="fixture:"+ident,depicts="Imagem sintetica de teste, nunca publicar",subject_specific=True,context="Fixture de controle",rights={"license":"CC BY 4.0","holder":"Fixture","credit":"Credito fixture "+ident,"evidence_url":"https://example.org/license","channels":["revista"],"checked_at":"2026-11-28"})
                (folder/"index.html").write_text('<img src="final.jpg">Credito fixture '+ident)
            else:
                u.update(reason="Excecao tipografica sintetica de teste",attempts=["Primeira tentativa documentada","Segunda tentativa documentada"])
                (folder/"index.html").write_text("Fixture tipografica")
            self.units.append(u)
        (self.root/"index.html").write_text('<img data-entressala-cover src="materias/a0/final.jpg">Credito fixture a0')
        (self.root/"edition.json").write_text(json.dumps({"id":"EC-FIXTURE","features":self.items[:3],"news":self.items[3:]}))
        self.packet={"version":VERSION,"id":"EC-FIXTURE","channel":"revista","edition_manifest":"edition.json","index":"index.html","cover_id":"a0","units":self.units}

    def code(self,p,expected,**kw):
        r=check(p,self.root,require_review=False,**kw)
        self.assertEqual(r["verdict"],"BLOCKED")
        self.assertIn(expected,[x["code"] for x in r["errors"]])

    def test_80_percent_and_cover(self):
        r=check(self.packet,self.root,require_review=False)
        self.assertEqual(r["verdict"],"PASS_PREVIEW_STRUCTURE",r)
        self.assertEqual((r["photo_count"],r["minimum"],r["denominator"]),(4,4,5))
    def test_prospective_cor09_cannot_be_skipped(self):
        self.packet["id"]="EC-2026-12-10"
        p=self.root/"edition.json"
        data=json.loads(p.read_text()); data["id"]=self.packet["id"]; p.write_text(json.dumps(data))
        result=check(self.packet,self.root,require_review=False)
        self.assertEqual(result["verdict"],"BLOCKED")
        self.assertIn("COR09_INPUT_INVALID",[x["code"] for x in result["errors"]])
    def test_omitted_unit(self):
        self.packet["units"].pop()
        self.code(self.packet,"DENOMINATOR_MISMATCH")
    def test_60_percent(self):
        self.units[3].update(kind="typography",reason="Justificativa de teste suficiente",attempts=["Tentativa um", "Tentativa dois"])
        self.code(self.packet,"PHOTO_RATIO")
    def test_typographic_cover(self):
        self.units[0].update(kind="typography")
        self.code(self.packet,"COVER_OR_REGULAR_TYPOGRAPHY")
    def test_poster_cover(self):
        self.units[0]["kind"]="official_poster"
        self.code(self.packet,"COVER_NOT_PHOTO")
    def test_artwork_requires_reason(self):
        self.units[0]["kind"]="authentic_artwork"
        self.code(self.packet,"ARTWORK_EXCEPTION")
    def test_generic_venue(self):
        self.units[0]["venue_photo"]=True
        self.code(self.packet,"GENERIC_VENUE")
    def test_rights_missing(self):
        self.units[0]["rights"].pop("evidence_url")
        self.code(self.packet,"RIGHTS_MISSING")
    def test_wrong_channel(self):
        self.units[0]["rights"]["channels"]=["regular"]
        self.code(self.packet,"RIGHTS_MISSING")
    def test_modified_file(self):
        (self.root/self.units[0]["final_file"]).write_bytes(b"corrupt")
        self.code(self.packet,"HASH_MISMATCH")
    def test_duplicate_source(self):
        self.units[1].update(source_file=self.units[0]["source_file"],source_sha256=self.units[0]["source_sha256"])
        self.code(self.packet,"DUPLICATE_IMAGE")
    def test_hotlink(self):
        (self.root/"materias/a0/index.html").write_text('<img src="https://example.org/image.jpg">')
        self.code(self.packet,"EDITION_INPUT_INVALID")
    def test_photo_not_displayed(self):
        (self.root/"materias/a1/index.html").write_text("Credito fixture a1")
        self.code(self.packet,"PHOTO_NOT_IN_ARTICLE")
    def test_cover_not_marked(self):
        (self.root/"index.html").write_text('<img src="materias/a0/final.jpg">')
        self.code(self.packet,"COVER_NOT_IN_HTML")
    def test_no_attempts(self):
        self.units[4].pop("attempts")
        self.code(self.packet,"SUBSTITUTION_NOT_DOCUMENTED")
    def test_missing_source(self):
        self.units[0]["sources"]=[]
        self.code(self.packet,"SOURCE_EVIDENCE")
    def test_archive_unlabeled(self):
        self.units[0]["archive"]=True
        self.code(self.packet,"ARCHIVE_NOT_LABELED")
    def test_review_hash_and_mutation(self):
        r=check(self.packet,self.root,require_review=False)
        self.packet["review"]={"decision":"APPROVED","reviewer_type":"assistant","reviewer":"ChatGPT TEST FIXTURE","evidence_url":"https://example.org/fixture","checked_at":"2026-11-28","findings":{k:"Synthetic test only; no approval." for k in REVIEW_KEYS},"package_sha256":r["package_sha256"],"metadata_sha256":r["metadata_sha256"],"browser_run_url":"https://example.org/mock","browser_commit":"a"*40}
        r=check(self.packet,self.root)
        self.assertEqual(r["verdict"],"PASS_EVIDENCE_STRUCTURE",r)
        (self.root/"index.html").write_text((self.root/"index.html").read_text()+"changed")
        r=check(self.packet,self.root)
        self.assertIn("REVIEW_HASH_MISMATCH",[x["code"] for x in r["errors"]])
    def test_review_missing(self):
        r=check(self.packet,self.root)
        self.assertIn("REVIEW_MISSING",[x["code"] for x in r["errors"]])
    def regular(self):
        u=copy.deepcopy(self.units[0]);u["id"]="1";u["rights"]["channels"]=["regular"]
        (self.root/"post.json").write_text(json.dumps({"id":"TEST-REGULAR","caption":"Synthetic fixture","source_article_url":"https://example.org/article","slides":[{}]}))
        return {"version":VERSION,"id":"TEST-REGULAR","channel":"regular","post_manifest":"post.json","cover_id":"1","units":[u]}
    def test_regular_one_photo(self):
        r=check(self.regular(),self.root,{"used_sources":{}},False)
        self.assertEqual(r["verdict"],"PASS_PREVIEW_STRUCTURE",r)
    def test_regular_historical_reuse(self):
        p=self.regular()
        self.code(p,"HISTORICAL_SOURCE_REUSE",history={"used_sources":{p["units"][0]["source_key"]:{"post_id":"HISTORY"}}})
    def test_regular_history_missing(self):
        self.code(self.regular(),"HISTORY_MISSING")
    def test_regular_poster(self):
        p=self.regular();p["units"][0]["kind"]="official_poster"
        self.code(p,"COVER_NOT_PHOTO",history={"used_sources":{}})
    def test_no_path_escape(self):
        self.units[0]["source_file"]="../outside.jpg"
        self.code(self.packet,"LOCAL_MEDIA_INVALID")

if __name__=="__main__":
    unittest.main(verbosity=2)
