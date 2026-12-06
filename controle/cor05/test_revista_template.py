"""Fixtures are structural tests only, not editorial approvals."""
import json,tempfile,unittest
from pathlib import Path
from revista_template import render_files,check_template,VERSION

class TemplateTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        def row(i,primary=True):
            r=dict(id=i,title="Evento "+i,headline="Manchete "+i,category="Cultura",deck="Resumo factual de "+i,date="12/12",time="19h",city="Campinas",venue="Teatro",service="Gratuito",source="https://example.org/"+i)
            if primary:r.update(relativeUrl="materias/"+i+"/",body=["Texto da matéria "+i])
            return r
        def unit(i):
            return dict(id=i,kind="photo",final_file="assets/"+i+".jpg",depicts="Fotografia de "+i,context="Contexto de teste "+i,rights=dict(credit="Crédito "+i,evidence_url="https://example.org/press/"+i))
        self.meta=dict(id="EC-2026-12-10",date="2026-12-10",title="Edição de teste",features=[row(i) for i in "abcd"],news=[],highlights=[row(i,False) for i in "efghij"],agenda=[row("k",False)],cinema=[],movies=[],sports=[],radar=[],routes=[])
        self.packet=dict(id=self.meta["id"],cover_id="a",index="index.html",units=[unit(i) for i in "abcd"])
        self.visual=dict(template_version=VERSION,highlights=[unit(i) for i in "efghij"],email_units={i:"Base de teste, nao constitui autorizacao" for i in "abcd"})
    def write(self):
        for rel,body in render_files(self.meta,self.packet,self.visual).items():
            path=self.root/rel;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(body.encode())
        (self.root/"visual_gate.json").write_text(json.dumps(self.visual))
    def check(self,review=False):
        return [e["code"] for e in check_template(self.root,self.meta,self.packet,review)]
    def test_exact_positive(self):
        self.write()
        self.assertEqual(self.check(),[])
        self.assertEqual(render_files(self.meta,self.packet,self.visual),render_files(self.meta,self.packet,self.visual))
    def test_uniform_grid_override_rejected(self):
        self.write();p=self.root/"estilo.css"
        p.write_text(p.read_text()+".highlight{grid-column:span 4!important}")
        self.assertIn("COR10_TEMPLATE_BYTES",self.check())
    def test_markup_removal_rejected(self):
        self.write();p=self.root/"index.html"
        p.write_text(p.read_text().replace("feature-spotlight","story"))
        self.assertIn("COR10_TEMPLATE_BYTES",self.check())
    def test_email_modification_rejected(self):
        self.write();p=self.root/"email-preview.html"
        p.write_text(p.read_text().replace("ABRIR A REVISTA COMPLETA","Outro texto"))
        self.assertIn("COR10_TEMPLATE_BYTES",self.check())
    def test_article_modification_rejected(self):
        self.write();p=self.root/"materias/a/index.html"
        p.write_text(p.read_text().replace("Texto da matéria a","Outro texto"))
        self.assertIn("COR10_TEMPLATE_BYTES",self.check())
    def test_missing_fidelity_review(self):
        self.write();self.assertIn("COR10_FIDELITY_REVIEW",self.check(True))
    def test_wrong_version(self):
        self.visual["template_version"]="anything"
        self.write();self.assertIn("COR10_VERSION",self.check())
    def test_missing_primary_rejected(self):
        self.meta["features"].pop();self.packet["units"].pop()
        with self.assertRaises(ValueError):render_files(self.meta,self.packet,self.visual)
    def test_missing_inventory_rejected(self):
        self.visual["highlights"].pop()
        with self.assertRaises(ValueError):render_files(self.meta,self.packet,self.visual)
    def test_distinct_variants_and_all_units(self):
        h=render_files(self.meta,self.packet,self.visual)["index.html"]
        for v in ("hero","feature-spotlight","feature-split","feature-banner","wide","side","thumbnail","medium"):
            self.assertIn('data-layout="'+v+'"',h)
        for r in self.meta["features"]+self.meta["highlights"]:
            self.assertEqual(h.count('data-entressala-unit="'+r["id"]+'"'),1)
        self.assertIn('data-component="secondary-calls"',h)
        self.assertIn('data-component="highlight-mosaic"',h)
        self.assertIn('data-component="editorial-ribbon"',h)
    def test_escaping(self):
        self.meta["features"][0]["headline"]='<script>alert(1)</script>'
        h=render_files(self.meta,self.packet,self.visual)["index.html"]
        self.assertNotIn('<script>alert(1)</script>',h)
        self.assertIn('&lt;script&gt;',h)

    def test_related_photo_credit_link_not_nested_in_article_link(self):
        from html.parser import HTMLParser
        class Links(HTMLParser):
            def __init__(self):super().__init__();self.open=0;self.nested=False
            def handle_starttag(self,tag,attrs):
                if tag=="a":
                    if self.open:self.nested=True
                    self.open+=1
            def handle_endtag(self,tag):
                if tag=="a":self.open-=1
        p=Links();p.feed(render_files(self.meta,self.packet,self.visual)["materias/a/index.html"])
        self.assertFalse(p.nested)
        self.assertEqual(p.open,0)

    def test_cor07_title_matches_published_record_not_editorial_headline(self):
        from editorial_origin import highlight_registry
        h=render_files(self.meta,self.packet,self.visual)["index.html"]
        rows=self.meta["highlights"]
        for row in rows: row.update(editorialStatus="PUBLISHED",editionId=self.meta["id"])
        found,excluded=highlight_registry(self.meta,h,["a","b","c","d"],"https://example.org/edicoes/2026-12-10/")
        self.assertEqual(excluded,{})
        self.assertEqual(set(found),{r["id"] for r in rows})
