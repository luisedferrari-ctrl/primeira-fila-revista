"""Synthetic seasonal issue, never approved or distributed."""
import json, os, unittest
from pathlib import Path
import revista_template as tpl
import test_public_photos as photos
import editorial_gate as gate
import editorial_origin as origin

class Summer(unittest.TestCase):
    def setUp(self):
        x=photos.PublicPhotoTests("test_real_template_preview_and_final_structure_without_rights")
        x.setUp()
        self.addCleanup(x.doCleanups)
        self.f=x.f
        self.m=x.f.meta
        self.m["features"][0].update(verao=True,city="Capão da Canoa")
        self.m["highlights"][1].update(verao=True,city="Xangri-lá")
        self.m["agenda"][0].update(verao=True,city="Xangri-lá")
        self.m["routes"]=[dict(verao=True,tipo=k,city="Capão da Canoa",title="Teste & <texto>",body="Amostra de controle",source="https://example.org/"+k) for k in ("roteiro","gastronomia")]
        self.m["routes"].append(dict(title="Interior de SP",body="Percurso paulista"))
        self.day("2026-12-24")
    def day(self,date):
        ident="EC-"+date
        self.m.update(date=date,id=ident)
        for r in self.m["highlights"]:r.update(editionId=ident)
        self.f.visual.update(id=ident,template_version=tpl.VERSION)
        if tpl.summer(self.m):self.f.visual["template_variant"]=tpl.SUMMER_VERSION
        else:self.f.visual.pop("template_variant",None)
        self.f.packet.update(id=ident)
    def render(self):
        return tpl.render_files(self.m,self.f.packet,self.f.visual)
    def test_dates(self):
        for day,expected in (("2026-12-17",False),("2026-12-19",True),("2026-12-24",True),("2027-01-07",True),("2027-03-18",True),("2027-03-20",True),("2027-03-21",False),("2027-03-25",False)):
            self.day(day)
            out=self.render()
            self.assertEqual('id="verao"' in out["index.html"],expected)
            self.assertEqual('#verao' in out["email-preview.html"],expected)
            self.assertEqual(out["estilo.css"]==tpl.STYLE,not expected)
    def test_no_unverified_section(self):
        for rows in ("features","highlights","agenda","routes"):
            for r in self.m[rows]:r.pop("verao",None)
        self.assertEqual(tpl.version_for(self.m),tpl.VERSION)
        self.assertNotIn('#verao',self.render()["index.html"])
    def test_gate_and_links(self):
        root=self.f.root
        (root/"edition.json").write_text(json.dumps(self.m))
        self.f.write()
        pages,_,rejections=origin.expected_pages(root,self.m,True)
        self.assertFalse(rejections)
        for rel,body in pages.items():(root/rel).write_text(body)
        self.assertEqual(self.f.check(),[])
        self.assertEqual(gate.check(self.f.packet,root,require_review=False)["errors"],[])
        out=self.render()
        h=out["index.html"]
        self.assertIn('href="materias/destaque-f/"',h.split('id="verao"')[1].split('</section>')[0])
        self.assertEqual(h.count("Amostra de controle"),2)
        self.assertIn("Percurso paulista",h)
        self.assertNotIn("<texto>",h)
        self.assertEqual(h.count('data-entressala-unit='),10)
        self.assertIn('/edicoes/2026-12-24/#verao',out["email-preview.html"])
        self.assertEqual(out["email-preview.html"].count('data-entressala-email-unit='),4)
        (root/"estilo.css").write_text(tpl.STYLE)
        self.assertIn("COR10_TEMPLATE_BYTES",self.f.check())
    def test_distribution_contract(self):
        self.day("2026-12-19")
        self.f.write()
        self.assertEqual(self.f.visual["template_version"],"entressala-editorial-template-v1")
        self.assertEqual(self.f.visual["template_variant"],tpl.SUMMER_VERSION)
        self.assertEqual(self.f.check(),[])
        self.f.visual.pop("template_variant")
        self.f.write()
        self.assertIn("COR10_VARIANT",self.f.check())
    def test_reject_bad_routes(self):
        for key,value in (("source","javascript:bad"),("city",""),("tipo","unknown")):
            row=self.m["routes"][0]
            old=row[key];row[key]=value
            with self.assertRaises(ValueError):self.render()
            row[key]=old
    def check_browser(self):
        from playwright.sync_api import sync_playwright
        self.f.write()
        with sync_playwright() as p:
            browser=p.chromium.launch()
            for w,h in ((390,844),(1440,900)):
                page=browser.new_page(viewport=dict(width=w,height=h),reduced_motion="reduce")
                page.on("pageerror",lambda exc: self.fail(str(exc)))
                page.goto((self.f.root/"index.html").as_uri())
                page.add_style_tag(content="html{scroll-behavior:auto!important}")
                page.locator("nav .verao-link").click()
                assert page.url.endswith("#verao")
                assert page.locator("#verao h3").count()==4
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.locator("#agenda-search").fill("hidden999")
                assert not page.locator("#verao-agenda-0").is_visible()
                page.locator('#verao a[href="#verao-agenda-0"]').click()
                page.locator("#verao-agenda-0").wait_for(state="visible",timeout=3000)
                page.route("https://**/*",lambda route:route.abort())
                page.goto((self.f.root/"email-preview.html").as_uri(),wait_until="domcontentloaded")
                assert page.locator('a[href$="#verao"]').count()==1
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                print("Summer navigation, filter recovery and email OK",w,h)
                page.close()
            browser.close()
if __name__=="__main__":
    case=Summer("test_gate_and_links")
    case.setUp()
    try:case.check_browser()
    finally:case.doCleanups()
