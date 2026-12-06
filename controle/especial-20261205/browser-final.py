import json, pathlib, sys, os, subprocess
from playwright.sync_api import sync_playwright
root=pathlib.Path("edicoes/2026-12-05").resolve(); out=pathlib.Path("/tmp/qa"); out.mkdir(exist_ok=True)
base="http://127.0.0.1:8123/"; prod="https://primeira-fila-revista.pages.dev/edicoes/2026-12-05/"
report={"browser_commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),"pages":[]}
with sync_playwright() as p:
 b=p.chromium.launch()
 for w in (390,1440):
  ctx=b.new_context(viewport={"width":w,"height":844 if w==390 else 900},device_scale_factor=1)
  ctx.route(prod+"**",lambda r:r.fulfill(path=str(root/r.request.url[len(prod):])) if (root/r.request.url[len(prod):]).is_file() else r.abort())
  page=ctx.new_page()
  for rel in ["index.html","email-preview.html"]+["materias/"+x.name+"/index.html" for x in sorted((root/"materias").iterdir())]:
   page.goto(base+rel,wait_until="networkidle")
   page.evaluate("Promise.all(Array.from(document.images, i => i.decode().catch(()=>{})))")
   result=page.evaluate("({width:innerWidth,scroll:document.documentElement.scrollWidth,images:Array.from(document.images).map(i=>({src:i.getAttribute('src'),ok:i.complete&&i.naturalWidth>0&&i.getBoundingClientRect().width>0})),title:document.title})")
   assert result["scroll"]<=w+1 and all(i["ok"] for i in result["images"]), (rel,w,result)
   if rel=="index.html":
    assert len(result["images"])==14
    page.screenshot(path=str(out/f"revista-{w}.png"))
    for n in ("materias","destaques","agenda","cinema","esporte","roteiros"):
     page.locator("#"+n).screenshot(path=str(out/f"{n}-{w}.png"))
    page.locator("#agenda-search").fill("Indaiatuba")
    assert page.locator("#agenda .agenda-item:visible").count()>0
    assert page.locator("#agenda .agenda-item[hidden]").count()>0
    page.locator("#agenda-search").fill("")
    links=page.locator("a[href]").evaluate_all("(xs)=>xs.map(x=>x.getAttribute('href'))")
    for l in links:
     if l.startswith("materias/"):assert (root/l/"index.html").is_file(),l
   elif rel=="email-preview.html":
    assert len(result["images"])==4
    page.screenshot(path=str(out/f"email-{w}.png"),full_page=True)
   else:
    page.screenshot(path=str(out/f"{rel.split('/')[1]}-{w}.png"))
   report["pages"].append({"path":rel,"viewport":w,"result":result})
  ctx.close()
 b.close()
(out/"browser.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
