"""Read-only acquisition for the isolated issue; no approvals or publishing.
All candidates are unreviewed. Preserve original image bytes and the precise source link."""
import concurrent.futures, hashlib, html, io, json, os, re, traceback
from pathlib import Path
from urllib.parse import urljoin,urlsplit
import requests
from bs4 import BeautifulSoup
from PIL import Image, ImageDraw, ImageOps
from playwright.sync_api import sync_playwright
items=json.loads(Path("controle/especial-20261205/fontes.json").read_text())
out=Path("acquisition"); out.mkdir(exist_ok=True)
HEAD={"User-Agent":"Mozilla/5.0 (compatible; ENTRESSALA editorial verification/1.0)"}
def image_candidates(raw,url):
    soup=BeautifulSoup(raw,"html.parser")
    candidates=[]
    def add(u,context,method):
        if not u or u.startswith(("data:","blob:")): return
        u=urljoin(url,html.unescape(u))
        if urlsplit(u).scheme!="https" or any(x["url"]==u for x in candidates):return
        if re.search(r"logo|favicon|icone|icon-|avatar|sprite|banner-cookie|facebook|twitter|instagram|whatsapp|acessibilidade|brand",u,re.I):return
        candidates.append({"url":u,"context":" ".join(context.split())[:500],"method":method})
    for e in soup.select('meta[property="og:image"],meta[name="twitter:image"],meta[property="og:image:secure_url"]'):
        add(e.get("content"),e.get("property","meta"),"metadata")
    for e in soup.select("main img, article img, #content img, .noticia img, .news img, figure img, img"):
        ctx=" ".join([e.get("alt",""),e.get("title",""),e.parent.get_text(" ",strip=True)[:400]])
        for k in ["data-src","data-lazy-src","src"]:
            add(e.get(k),ctx,"article DOM "+k)
        if e.get("srcset"):
            add(e["srcset"].split(",")[-1].strip().split(" ")[0],ctx,"article DOM srcset")
    for e in soup.select("a[href]"):
        u=e["href"]
        if re.search(r"\.(?:jpeg|jpg|png|webp)(?:\?|$)|@@images|%40%40images",u,re.I):
            add(u,e.get_text(" ",strip=True),"article link")
    return candidates
def acquire(row):
    ident=row["id"]; p=out/ident;p.mkdir()
    attempts=[]; candidates=[]; captures=[]
    if row["direct"]: candidates.append({"url":row["direct"],"context":row["description"],"method":"exact linked image from factual source"})
    try:
        r=requests.get(row["page"],headers=HEAD,timeout=18); r.raise_for_status()
        (p/"source.html").write_bytes(r.content)
        attempts.append({"source":row["page"],"method":"HTTP release HTML","http":r.status_code,"url":r.url})
        candidates+=image_candidates(r.text,r.url)
    except Exception as e: attempts.append({"source":row["page"],"method":"HTTP release HTML","error":str(e)})
    # For dynamic pages collect rendered article DOM, not arbitrary search-result images.
    if "campinas.sp.gov.br" in row["page"] or len(candidates)<3:
        try:
            with sync_playwright() as pw:
                b=pw.chromium.launch(args=["--no-sandbox"])
                page=b.new_page(viewport={"width":1280,"height":900},user_agent=HEAD["User-Agent"])
                page.goto(row["page"],wait_until="domcontentloaded",timeout=25000)
                try:page.wait_for_timeout(1500); page.locator("body").wait_for(timeout=5000)
                except:pass
                raw=page.content()
                (p/"rendered.html").write_text(raw,encoding="utf-8")
                candidates+=image_candidates(raw,page.url)
                attempts.append({"source":row["page"],"method":"rendered release browser DOM","url":page.url,"title":page.title()})
                b.close()
        except Exception as e: attempts.append({"source":row["page"],"method":"rendered release browser DOM","error":str(e)})
    seen=set()
    for c in candidates:
        u=c["url"]
        if u in seen:continue
        seen.add(u)
        if len(captures)>=5 or len(seen)>32:break
        try:
            r=requests.get(u,headers={**HEAD,"Referer":row["page"]},timeout=12,stream=True); r.raise_for_status()
            data=bytearray()
            for chunk in r.iter_content(65536):
                data.extend(chunk)
                if len(data)>10_000_000:raise ValueError("too large")
            data=bytes(data)
            with Image.open(io.BytesIO(data)) as im:
                w,h=im.size; fmt=im.format; im.verify()
            if min(w,h)<230 or w*h<120000 or fmt not in ("JPEG","PNG","WEBP"):continue
            ext={"JPEG":"jpg","PNG":"png","WEBP":"webp"}[fmt]
            name=f"{len(captures)+1:02d}.{ext}"
            (p/name).write_bytes(data)
            captures.append({**c,"file":f"{ident}/{name}","sha256":hashlib.sha256(data).hexdigest(),"size":[w,h],"bytes":len(data),"final_url":r.url})
        except Exception as e: attempts.append({"source":u,"error":str(e)[:250]})
    return {**row,"attempts":attempts,"candidates":captures}
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
    rows=list(ex.map(acquire,items))
(out/"report.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding="utf-8")
# Contact sheets are previews only; originals remain untouched.
from PIL import ImageFont
try: font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",15)
except: font=ImageFont.load_default()
for k in range(0,len(rows),5):
    group=rows[k:k+5]; sheet=Image.new("RGB",(1200,len(group)*200),"#ffffff"); draw=ImageDraw.Draw(sheet)
    for i,row in enumerate(group):
        draw.text((8,i*200+4),row["id"]+" | "+str(len(row["candidates"]))+" candidates",fill="#172d28",font=font)
        for j,c in enumerate(row["candidates"][:5]):
            im=Image.open(out/c["file"]).convert("RGB"); im.thumbnail((224,154)); x=j*240+7;y=i*200+26
            sheet.paste(im,(x,y));draw.text((x,i*200+182),str(j+1)+" "+str(c["size"]),fill="#172d28",font=font)
    sheet.save(out/f"contact-{k//5+1}.jpg",quality=90)
for row in rows:
    print("ACQUISITION",row["id"],len(row["candidates"]),[(c["file"],c["sha256"],c["size"]) for c in row["candidates"]])
