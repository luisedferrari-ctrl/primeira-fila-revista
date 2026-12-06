import os,json,threading,subprocess
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
root=Path(os.environ["ISSUE_ROOT"]).resolve()
out=Path(os.environ["OUTPUT_ROOT"]).resolve()
srv=ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=str(root)))
threading.Thread(target=srv.serve_forever,daemon=True).start()
base=f"http://127.0.0.1:{srv.server_port}/"
report={"commit":os.environ["GITHUB_SHA"],"checks":[],"status":"PRIVATE_PREVIEW_ONLY"}
with sync_playwright() as pw:
    b=pw.chromium.launch()
    for w,h in ((390,844),(1440,900)):
        page=b.new_page(viewport={"width":w,"height":h})
        errs=[];page.on("pageerror",lambda x:errs.append(str(x)))
        page.goto(base,wait_until="load")
        page.evaluate("Promise.allSettled([...document.images].map(i=>i.decode()))")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        assert page.evaluate("[...document.images].every(i=>i.complete&&i.naturalWidth>0&&i.getBoundingClientRect().width>0)")
        assert page.locator("[data-entressala-unit]").count()==15
        assert page.locator("[data-entressala-cover]").count()==1
        assert page.locator(".hero-calls a").count()==2
        if w==1440:
            assert len(set(page.locator(".highlight").evaluate_all("(es)=>es.map(e=>Math.round(e.getBoundingClientRect().width))")))>=3
        page.screenshot(path=str(out/f"capa-{w}.png"))
        for sel in ("materias","destaques","agenda"):
            page.locator("#"+sel).screenshot(path=str(out/f"{sel}-{w}.png"))
        count=page.locator(".agenda-row").count()
        page.locator("#agenda-search").fill("zzzz-none")
        assert page.locator(".agenda-row:visible").count()==0
        page.locator("#agenda-search").fill("")
        assert page.locator(".agenda-row:visible").count()==count
        for selector,attr in (("#agenda-city","data-city"),("#agenda-period","data-period")):
            v=page.locator(".agenda-row").first.get_attribute(attr)
            if v:
                page.locator(selector).select_option(v)
                assert all(x.get_attribute(attr)==v for x in page.locator(".agenda-row:visible").all()) and page.locator(".agenda-row:visible").count()>0
                page.locator(selector).select_option("")
        for rel in sorted(root.glob("materias/*/index.html")):
            page.goto(base+rel.relative_to(root).as_posix())
            page.evaluate("Promise.allSettled([...document.images].map(i=>i.decode()))")
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"),(rel,w)
            assert page.evaluate("[...document.images].every(i=>i.complete&&i.naturalWidth>0)"),(rel,w)
            if not rel.parent.name.startswith("destaque-"):page.screenshot(path=str(out/f"{rel.parent.name}-{w}.png"),full_page=True)
        page.route("https://primeira-fila-revista.pages.dev/edicoes/2026-12-06/assets/**",lambda r:r.fulfill(path=str(root/"assets"/r.request.url.rsplit("/",1)[-1])))
        page.goto(base+"email-preview.html")
        page.evaluate("Promise.allSettled([...document.images].map(i=>i.decode()))")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        assert page.locator("img").count()==4 and page.evaluate("[...document.images].every(i=>i.complete&&i.naturalWidth>0)")
        page.screenshot(path=str(out/f"email-{w}.png"),full_page=True)
        # Check the actual private file, not merely the canonical site.
        page.goto((out/"ENTRESSALA-Vozes-que-iluminam-dezembro.html").as_uri(),wait_until="load")
        page.evaluate("Promise.allSettled([...document.images].map(i=>i.decode()))")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        assert page.evaluate("[...document.images].every(i=>i.complete&&i.naturalWidth>0)")
        assert page.locator("#leitura-integral > div").count()==15
        for a in page.locator("a[href^='#']").all():
            href=a.get_attribute("href")
            if href and len(href)>1:assert page.locator("[id="+json.dumps(href[1:])+"]").count()==1,href
        assert not errs,errs
        page.screenshot(path=str(out/f"privada-{w}.png"))
        report["checks"].append({"viewport":w,"canonical":"PASS","private_file":"PASS","all_15_articles":"PASS","filters":"PASS","image_loading":"PASS","email_preview":"PASS"})
        page.close()
    b.close()
srv.shutdown()
(out/"browser.json").write_text(json.dumps(report,indent=2))
