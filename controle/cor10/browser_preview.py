"""Read-only demonstration on a COPY of historical approved data.
No publication, no QA receipt, no distribution. Real photos from the pinned issue.
"""
import json, os, subprocess, tempfile, threading
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
from revista_template import render_files,check_template,VERSION
from editorial_gate import check,legacy_rights_ok
from revista_rights import valid_editorial_rights
from revista_visual import check_visual
from editorial_origin import verified_permalinks
root=Path(os.environ["COR10_SAMPLE_ROOT"]).resolve()
out=Path(os.environ["COR10_ARTIFACT_DIR"]).resolve()
out.mkdir(parents=True,exist_ok=True)
packet=json.loads((root/"editorial_gate.json").read_text())
meta=json.loads((root/packet["edition_manifest"]).read_text())
visual=json.loads((root/"visual_gate.json").read_text())
packet.pop("review",None);visual.pop("review",None)
visual["template_version"]=VERSION
(root/"editorial_gate.json").write_text(json.dumps(packet,ensure_ascii=False,indent=2))
(root/"visual_gate.json").write_text(json.dumps(visual,ensure_ascii=False,indent=2))
for rel,body in render_files(meta,packet,visual).items():
    (root/rel).parent.mkdir(parents=True,exist_ok=True)
    (root/rel).write_bytes(body.encode("utf-8"))
assert not check_template(root,meta,packet,False)
a=check(packet,root,require_review=False)
b=check_visual(root,meta,packet,False,valid_editorial_rights,legacy_rights_ok)
registry,excluded=verified_permalinks(root,meta,True)
assert not a["errors"] and not b["errors"] and not excluded and len(registry)==len(meta["highlights"]),(a,b,excluded)
srv=ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=str(root)))
threading.Thread(target=srv.serve_forever,daemon=True).start()
url="http://127.0.0.1:"+str(srv.server_port)+"/"
report={"status":"DEMONSTRATION_NOT_PUBLICATION_APPROVAL","template":VERSION,"commit":os.environ.get("GITHUB_SHA"),"photo_count":b["photo_count"],"denominator":b["denominator"],"checks":[]}
try:
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        for w,h in [(390,844),(1440,900)]:
            page=browser.new_page(viewport={"width":w,"height":h})
            errors=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.goto(url)
            page.evaluate("Promise.allSettled([...document.images].map(i=>i.decode()))")
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
            assert page.evaluate("[...document.images].every(i=>i.complete&&i.naturalWidth>0&&i.getBoundingClientRect().width>0)")
            assert page.locator("[data-entressala-unit]").count()==b["denominator"]
            assert page.locator("[data-entressala-cover]").count()==1
            assert page.locator(".hero-calls a").count()==2
            assert page.locator(".feature-spotlight").count()==1
            assert page.locator(".feature-split").count()==1
            assert page.locator(".feature-banner").count()==1
            if w==1440:
                sizes=page.locator(".highlight").evaluate_all("(es)=>es.map(e=>Math.round(e.getBoundingClientRect().width))")
                assert len(set(sizes))>=3,sizes
            page.screenshot(path=str(out/f"capa-{w}.png"))
            page.locator("#materias").screenshot(path=str(out/f"materias-{w}.png"))
            page.locator("#destaques").screenshot(path=str(out/f"destaques-{w}.png"))
            page.locator("#agenda").screenshot(path=str(out/f"agenda-{w}.png"))
            total=page.locator(".agenda-row").count()
            page.locator("#agenda-search").fill("zzzz-absent")
            assert page.locator(".agenda-row:visible").count()==0
            page.locator("#agenda-search").fill("")
            assert page.locator(".agenda-row:visible").count()==total
            for selector,attr in [("#agenda-city","data-city"),("#agenda-period","data-period")]:
                value=page.locator(".agenda-row").first.get_attribute(attr)
                if value:
                    page.locator(selector).select_option(value)
                    assert page.locator(".agenda-row:visible").count()>0
                    assert all(r.get_attribute(attr)==value for r in page.locator(".agenda-row:visible").all())
                    page.locator(selector).select_option("")
            local=page.locator("a[href]").evaluate_all("(es)=>es.map(e=>e.href).filter(h=>h.startsWith(location.origin+'/'))")
            for link in set(local):assert page.request.get(link.split("#")[0]).ok,link
            for i,rel in enumerate(sorted(root.glob("materias/*/index.html"))):
                page.goto(url+rel.relative_to(root).as_posix())
                page.evaluate("Promise.allSettled([...document.images].map(i=>i.decode()))")
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
                assert page.evaluate("[...document.images].every(i=>i.naturalWidth>0)")
                if "destaque-" not in str(rel):page.screenshot(path=str(out/f"{rel.parent.name}-{w}.png"),full_page=True)
            public="https://primeira-fila-revista.pages.dev/edicoes/"+meta["date"]+"/"
            page.route(public+"assets/**",lambda r:r.fulfill(path=str(root/"assets"/r.request.url.rsplit("/",1)[-1])))
            page.goto(url+"email-preview.html")
            page.evaluate("Promise.allSettled([...document.images].map(i=>i.decode()))")
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
            assert page.evaluate("[...document.images].every(i=>i.naturalWidth>0)")
            assert not errors,errors
            page.screenshot(path=str(out/f"email-{w}.png"),full_page=True)
            report["checks"].append({"viewport":w,"browser":"PASS","agenda_rows":total,"article_links":"PASS"})
            page.close()
        browser.close()
finally:
    srv.shutdown()
    (out/"report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False))
