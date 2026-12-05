"""Prototype preview only. Never publish, create approval receipts or send email."""
import hashlib, html, io, json, os, shutil, threading
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.request import Request,urlopen
from PIL import Image
from playwright.sync_api import sync_playwright
base=Path("edicoes/2026-12-03")
out=Path("cor09-preview")
out.mkdir(exist_ok=True)
root=out/"site"
# Keep the complete edition + referenced pages for local review, not a deployment.
shutil.copytree(base,root)
report={"commit":os.environ.get("GITHUB_SHA"),"status":"PROTOTYPE_NOT_APPROVED","candidates":[],"checks":[]}
p=root/"index.html"
content=p.read_text(encoding="utf-8")
for c in json.loads(Path("controle/cor09-prototipo/candidatas.json").read_text()):
    entry={"id":c["id"],"status":"PENDING_REVIEW","source":c["url"],"release":c["release"]}
    try:
        with urlopen(Request(c["url"],headers={"User-Agent":"Mozilla/5.0 ENTRESSALA editorial preview"}),timeout=20) as res: data=res.read(12_000_001)
        if len(data)>12_000_000: raise ValueError("file too large")
        sha=hashlib.sha256(data).hexdigest()
        if c.get("sha256") and sha!=c["sha256"]: raise ValueError("source SHA-256 changed")
        with Image.open(io.BytesIO(data)) as im:
            fmt=im.format
            im.verify()
        ext={"JPEG":"jpg","PNG":"png","WEBP":"webp"}.get(fmt)
        if not ext: raise ValueError("unexpected media format")
        name="cor09-candidate-"+c["id"]+"."+ext
        (root/"assets"/name).write_bytes(data)
        entry.update(sha256=sha,bytes=len(data),local_file="assets/"+name)
        # Only display the Jota Quest photo already visually inspected; other candidates remain for separate review.
        if c["id"]=="jota-quest":
            anchor='<article class="highlight" id="destaque-jota-quest" data-entressala-unit="jota-quest">'
            if anchor not in content: raise ValueError("missing card")
            figure='<figure class="photo"><img src="assets/'+name+'" alt="'+html.escape(c["alt"],quote=True)+'"><figcaption>'+html.escape(c["credit"])+' · <a href="'+html.escape(c["release"],quote=True)+'">Release oficial</a> · candidata para QA, não publicada.</figcaption></figure>'
            content=content.replace(anchor,anchor.replace('class="highlight"','class="highlight candidate-photo"')+figure,1)
            entry["status"]="DISPLAYED_IN_PROTOTYPE_NOT_APPROVED"
    except Exception as exc: entry.update(status="ACQUISITION_BLOCKED",error=str(exc))
    report["candidates"].append(entry)
p.write_text(content,encoding="utf-8")
# Serve repository root; preview paths remain isolated. Render public image URLs in email against local candidate bytes.
srv=ThreadingHTTPServer(("127.0.0.1",0),SimpleHTTPRequestHandler)
threading.Thread(target=srv.serve_forever,daemon=True).start()
url="http://127.0.0.1:"+str(srv.server_port)+"/cor09-preview/site/"
def add(label,ok,detail=None):
    report["checks"].append({"check":label,"ok":bool(ok),"detail":detail})
try:
    with sync_playwright() as pw:
        b=pw.chromium.launch()
        for w,h in [(390,844),(1440,900)]:
            page=b.new_page(viewport={"width":w,"height":h})
            page.goto(url,wait_until="domcontentloaded")
            page.evaluate("async()=>{for(const i of document.images)i.loading='eager';await Promise.allSettled([...document.images].map(i=>i.decode()));}")
            stats=page.evaluate("()=>({overflow:document.documentElement.scrollWidth>innerWidth+1,images:[...document.images].map(i=>({src:i.getAttribute('src'),ok:i.complete&&i.naturalWidth>0&&i.getBoundingClientRect().width>0})),cards:[...document.querySelectorAll('[data-entressala-unit]')].map(c=>({id:c.dataset.entressalaUnit,photos:[...c.querySelectorAll('img')].filter(i=>i.naturalWidth>0&&i.getBoundingClientRect().width>0).length}))})")
            add(str(w)+" no overflow",not stats["overflow"])
            add(str(w)+" images loaded",all(x["ok"] for x in stats["images"]),stats["images"])
            add(str(w)+" complete denominator",len(stats["cards"])==13,stats["cards"])
            report["displayed_photographic_cards"]=sum(x["photos"]>0 for x in stats["cards"])
            page.screenshot(path=str(out/("revista-"+str(w)+"-dobra.png")))
            page.screenshot(path=str(out/("revista-"+str(w)+"-completa.png")),full_page=True)
            page.locator("#destaques").screenshot(path=str(out/("destaques-"+str(w)+".png")))
            page.locator("#agenda-search").fill("zzzz-cor09-test")
            add(str(w)+" agenda search",page.locator(".agenda-row:visible").count()==0)
            page.locator("#agenda-search").fill("")
            add(str(w)+" agenda reset",page.locator(".agenda-row:visible").count()==35)
            page.route("https://primeira-fila-revista.pages.dev/edicoes/2026-12-03/assets/**",lambda route: route.fulfill(path=str(root/"assets"/route.request.url.rsplit("/",1)[-1])))
            page.goto(url+"email-preview.html",wait_until="domcontentloaded")
            page.evaluate("async()=>{await Promise.allSettled([...document.images].map(i=>i.decode()));}")
            add(str(w)+" email no overflow",page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"))
            add(str(w)+" email images",page.evaluate("[...document.images].every(i=>i.naturalWidth>0)"))
            page.screenshot(path=str(out/("email-"+str(w)+".png")),full_page=True)
            page.close()
        b.close()
finally:
    srv.shutdown()
    report["minimum_photographic_cards"]=11
    report["photo_gate_satisfied"]=False
    report["aesthetic_review"]="NOT_PERFORMED; screenshots require real editorial review"
    (out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False))
raise SystemExit(1 if any(not c["ok"] for c in report["checks"]) else 0)
