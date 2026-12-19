"""Isolated visual fixture using actual previously rendered, attributed archive images.
No network, no queue changes, no assertion of new editorial approval."""
import hashlib
import html
import json
from pathlib import Path
import shutil
from PIL import Image
from playwright.sync_api import sync_playwright
ROOT=Path.cwd()
OUT=ROOT/"cor05-results"
OUT.mkdir(exist_ok=True)
IDS=["ENTRESSALA-IG-20261124-PESCADORES-DE-PEROLAS","ENTRESSALA-IG-20261125-FOLEGO","ENTRESSALA-IG-20261126-VIA-SATELITE"]
posts=json.loads((ROOT/"instagram/fila-editorial.json").read_text())["posts"]
report={"mode":"HISTORICAL_DRY_RUN_ONLY","commit":__import__("os").environ["GITHUB_SHA"],"previews":[],"checks":[]}
def ck(name,ok):
    report["checks"].append({"name":name,"ok":bool(ok)})
for i,ident in enumerate(IDS):
    p=next(x for x in posts if x["id"]==ident)
    s=p["slides"][0]
    folder=ROOT/"instagram/assets"/ident
    src=folder/"01.jpg"
    credit=(folder/"CREDITOS.md").read_text()
    ck(ident+" documented archive credit",s.get("asset_type")=="photo" and s.get("photographer") in credit and s.get("license_url") in credit and "ARQUIVO" in s.get("context",""))
    with Image.open(src) as im:
        ck(ident+" JPEG dimensions",im.format=="JPEG" and im.size==(1080,1350))
        im.verify()
    target=OUT/("preview-"+str(i+1)+".jpg")
    shutil.copyfile(src,target)
    report["previews"].append({"id":ident,"sha256":hashlib.sha256(src.read_bytes()).hexdigest(),"credit":s["photographer"],"license":s["license"],"context":s["context"],"file":target.name})
    page=OUT/("preview-"+str(i+1)+".html")
    page.write_text('<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ENTRESSALA | Teste isolado</title><style>*{box-sizing:border-box}body{margin:0;background:#f4f2ed;color:#222;font:16px system-ui,sans-serif}main{max-width:720px;margin:auto;padding:16px}img{width:100%;height:auto;display:block}p{line-height:1.45;overflow-wrap:anywhere}</style><main><p>TESTE ISOLADO — ARTE HISTÓRICA, NÃO PUBLICAR</p><img src="'+target.name+'"><p>'+html.escape(s["photographer"]+" — "+s["license"]+" — "+s["context"])+'</p></main></html>',encoding="utf-8")
with sync_playwright() as pw:
    browser=pw.chromium.launch()
    for width,height in [(390,844),(1440,900)]:
        page=browser.new_page(viewport={"width":width,"height":height})
        for i,entry in enumerate(report["previews"],1):
            page.goto((OUT/("preview-"+str(i)+".html")).as_uri(),wait_until="load")
            page.locator("img").evaluate("(i)=>i.decode()")
            ck(f"{width} {entry['id']} image loaded",page.locator("img").evaluate("(i)=>i.complete&&i.naturalWidth===1080&&i.naturalHeight===1350"))
            ck(f"{width} {entry['id']} no overflow",page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"))
            ck(f"{width} {entry['id']} credit visible",page.get_by_text(entry["credit"],exact=False).last.is_visible())
            page.screenshot(path=str(OUT/f"{width}-preview-{i}.png"),full_page=True)
        page.close()
    browser.close()
report["verdict"]="PASS" if all(c["ok"] for c in report["checks"]) else "BLOCKED"
(OUT/"preview-report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False))
print(json.dumps(report,ensure_ascii=False))
if report["verdict"]!="PASS":
    raise SystemExit(1)
