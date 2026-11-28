"""One-off editorial artwork. Real Commons photographs only. No publication."""
import base64,hashlib,io,json,pathlib,time
from urllib.parse import quote
import requests
from PIL import Image, ImageOps, ImageDraw, ImageFont
from datetime import datetime
from zoneinfo import ZoneInfo
root=pathlib.Path("instagram/extra-qa/ENTRESSALA-EXTRA-20261128-ED-SHEERAN")
assets=pathlib.Path("instagram/assets/ENTRESSALA-EXTRA-20261128-ED-SHEERAN")
assets.mkdir(parents=True,exist_ok=True)
choices=[
 {"file":"Ed Sheeran performing live.jpg","author":"kaddyyy","year":"2012","license":"CC BY 2.0","license_url":"https://creativecommons.org/licenses/by/2.0/","sha1":"f0fca87ef0a29aca1fa5eb027b951da6bdbed19e","path":"c/ce"},
 {"file":"Ed Sheeran at Wembley 3 (19050650853).jpg","author":"Mark Kent","year":"2015","license":"CC BY-SA 2.0","license_url":"https://creativecommons.org/licenses/by-sa/2.0/","path":"3/32"}
]
session=requests.Session()
session.headers.update({"User-Agent":"ENTRESSALA-Editorial/1.0 (https://github.com/luisedferrari-ctrl/primeira-fila-revista; editorial credited reuse)"})
attempts=[]
for spec in choices:
    name=spec["file"].replace(" ","_")
    origin="https://upload.wikimedia.org/wikipedia/commons/"+spec["path"]+"/"+quote(name)
    commons="https://commons.wikimedia.org/wiki/File:"+quote(name)
    try:
        r=session.get(origin,timeout=30)
        r.raise_for_status()
        raw=r.content
        if not r.headers.get("Content-Type","").startswith("image/") or len(raw)<18000:
            raise ValueError("not image")
        if spec.get("sha1") and hashlib.sha1(raw).hexdigest()!=spec["sha1"]:
            raise ValueError("original checksum mismatch")
        im=Image.open(io.BytesIO(raw));im.load()
        img=ImageOps.exif_transpose(im).convert("RGB")
        if min(img.size)<700: raise ValueError("insufficient resolution")
        attempts.append({"file":spec["file"],"status":"OK"})
        break
    except Exception as ex:
        attempts.append({"file":spec["file"],"status":"BLOCKED","error":str(ex)[:220]})
        print("PHOTO_ATTEMPT",attempts[-1],flush=True)
        time.sleep(3)
else:
    raise ValueError("No verified real image downloaded; no publication")
# Use actual pixels only: crop, restrained dark gradient, typesetting.
W,H=1080,1350
canvas=Image.new("RGB",(W,H),(13,22,35))
photo=ImageOps.fit(img,(W,805),Image.Resampling.LANCZOS,centering=(.5,.25))
canvas.paste(photo,(0,0))
shade=Image.new("RGBA",(W,H),(0,0,0,0));sd=ImageDraw.Draw(shade)
for y in range(0,120):
    sd.line((0,y,W,y),fill=(6,12,22,int(205*(1-y/120))))
for y in range(580,805):
    sd.line((0,y,W,y),fill=(13,22,35,int(255*(y-580)/224)))
canvas=Image.alpha_composite(canvas.convert("RGBA"),shade).convert("RGB")
d=ImageDraw.Draw(canvas)
white=(249,247,241);gold=(233,187,111);muted=(205,213,221)
bold="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
regular="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
def line(text,y,size,strong=True,color=white,max_w=960,min_size=21):
    for sz in range(size,min_size-1,-1):
        f=ImageFont.truetype(bold if strong else regular,sz)
        if d.textlength(text,font=f)<=max_w:break
    else: raise ValueError("Text will not fit: "+text)
    d.text((60,y),text,font=f,fill=color)
line("E N T R E S S A L A",36,26,True)
d.line((60,89,1020,89),fill=gold,width=3)
line("MÚSICA  /  SÃO PAULO",682,30,True,gold)
line("ED SHEERAN",749,81)
line("COM ISAAC SLADE",837,71)
line("Ex-vocalista do The Fray abre os shows.",928,33,False)
d.line((60,993,1020,993),fill=(122,137,154),width=2)
line("5 E 6 DEZ 2026  •  NUBANK PARQUE",1014,34,True,gold)
line("ISAAC SLADE 19H15  |  ED SHEERAN 20H45",1062,30)
line("5/12 ESGOTADO • 6/12: CONSULTE EVENTIM",1108,29,False)
line("eventim.com.br/campaign/edsheeran",1153,29,False,muted)
line("Siga @entressala_ para descobrir grandes shows.",1220,28,True,gold)
d.line((60,1273,1020,1273),fill=(122,137,154),width=2)
line("Foto: "+spec["author"]+" • arquivo "+spec["year"]+" • "+spec["license"],1291,23,False,muted)
final=assets/"01.jpg"
canvas.save(final,"JPEG",quality=92,optimize=True,subsampling=0)
# Full source stored with attribution as allowed by license. No synthetic content.
(assets/"source.jpg").write_bytes(raw)
final_hash=hashlib.sha256(final.read_bytes()).hexdigest()
src_hash=hashlib.sha256(raw).hexdigest()
rights=("Adaptação gráfica ENTRESSALA distribuída sob a mesma licença "+spec["license"]+"." if "SA" in spec["license"] else "Adaptação: corte, gradiente e diagramação editorial. Não implica endosso.")
credits=f"""# ENTRESSALA — Ed Sheeran / Isaac Slade — 28/11/2026
Fotografia real de arquivo: {spec['file']}; {spec['author']}, {spec['year']}.
Fonte: {commons}
Original: {origin}
Licença: {spec['license']} — {spec['license_url']}
{rights}
SHA-256 original: {src_hash}
SHA-256 final: {final_hash}
Fontes: https://www.edsheeran.com/ ; https://www.eventim.com.br/campaign/edsheeran
Horários: programação oficial; disponibilidade dinâmica de bilhetes não garantida.
"""
(assets/"CREDITOS.md").write_text(credits,encoding="utf-8")
mobile=canvas.copy();mobile.thumbnail((390,488),Image.Resampling.LANCZOS);buf=io.BytesIO();mobile.save(buf,"JPEG",quality=86,optimize=True)
report={"id":assets.name,"source_file":spec["file"],"source_url":origin,"source_page":commons,"author":spec["author"],"year":spec["year"],"license":spec["license"],"license_url":spec["license_url"],"source_sha256":src_hash,"final_sha256":final_hash,"dimensions":[W,H],"attempts":attempts,"created_at":datetime.now(ZoneInfo("America/Sao_Paulo")).isoformat()}
(root/"hashes.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
(root/"QA-PREVIEW.json").write_text(json.dumps({**report,"preview_jpeg_base64":base64.b64encode(buf.getvalue()).decode("ascii")},ensure_ascii=False)+"\n",encoding="utf-8")
print("ARTWORK_READY",json.dumps(report,ensure_ascii=False),flush=True)
