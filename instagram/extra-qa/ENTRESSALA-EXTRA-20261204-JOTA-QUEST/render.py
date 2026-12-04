"""Create one actual photographic Instagram card; no publication API."""
import base64,hashlib,io,json
from pathlib import Path
import requests
from PIL import Image,ImageOps,ImageDraw,ImageFont
ID='ENTRESSALA-EXTRA-20261204-JOTA-QUEST'
out=Path('instagram/assets')/ID
qa=Path('instagram/extra-qa')/ID
out.mkdir(parents=True,exist_ok=True);qa.mkdir(parents=True,exist_ok=True)
url='https://upload.wikimedia.org/wikipedia/commons/5/50/Rogerio_flausino.jpeg'
sha1='6eeac9737d8588af4d8802d454c18991c30d1d1b'
r=requests.get(url,headers={'User-Agent':'ENTRESSALAEditorialBot/1.0 (https://github.com/luisedferrari-ctrl/primeira-fila-revista; licensed archival photograph)'},timeout=45)
r.raise_for_status()
raw=r.content
assert hashlib.sha1(raw).hexdigest()==sha1,'Source SHA-1 differs from verified Commons record'
src=Image.open(io.BytesIO(raw));src.load();assert src.format=='JPEG' and src.size==(1999,1311)
src=ImageOps.exif_transpose(src).convert('RGB')
# Preserve landscape photo composition; no synthetic substitution or content editing.
W,H=1080,1350
art=Image.new('RGB',(W,H),(15,26,25))
photo=ImageOps.fit(src,(W,735),Image.Resampling.LANCZOS,centering=(.5,.5))
art.paste(photo,(0,0))
# Subtle bottom photographic gradient. Large high-contrast editorial text below photo.
overlay=Image.new('RGBA',(W,735),(0,0,0,0));od=ImageDraw.Draw(overlay)
for y in range(590,735):
    od.line((0,y,W,y),fill=(15,26,25,int((y-590)/145*225)))
art.paste(overlay,(0,0),overlay)
d=ImageDraw.Draw(art)
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def font(n,b=False): return ImageFont.truetype(BOLD if b else FONT,n)
white=(249,247,234); gold=(237,190,104); muted=(204,214,204)
def line(y,t,n=38,color=white,b=False,x=54):
    f=font(n,b)
    assert d.textbbox((x,y),t,font=f)[2]<=W-40,t
    d.text((x,y),t,font=f,fill=color)
d.rounded_rectangle((38,37,418,108),radius=14,fill=(15,26,25))
line(48,'ENTRESSALA.',39,white,True,x=55)
d.rounded_rectangle((54,680,313,732),radius=9,fill=gold)
line(685,'SHOW GRATUITO',26,(15,26,25),True,x=69)
line(758,'JOTA QUEST',92,white,True)
line(865,'em Indaiatuba',62,white,True)
d.line((54,963,1026,963),fill=(70,92,87),width=2)
line(987,'13 DEZ 2026  •  19H30',46,gold,True)
line(1051,'Palco em frente à Prefeitura',41,white,True)
line(1106,'Av. Eng. Fábio Roberto Barnabé, 2800',32,muted)
line(1160,'Fonte: Prefeitura de Indaiatuba',29,muted)
line(1212,'Siga @entressala_ para descobrir shows.',34,white,True)
line(1281,'ARQUIVO 2003 • Marcello Casal Jr./ABr • CC BY 3.0 BR',24,muted)
final=out/'01.jpg';art.save(final,'JPEG',quality=94,optimize=True,subsampling=0)
def sha(b):return hashlib.sha256(b).hexdigest()
small=art.copy()
# Preview from exact JPEG bytes, not the canvas.
with Image.open(final) as im:
    im.thumbnail((390,488),Image.Resampling.LANCZOS);buf=io.BytesIO();im.save(buf,'JPEG',quality=90)
preview={'id':ID,'source_url':url,'source_sha1':sha1,'source_sha256':sha(raw),'source_size':[1999,1311],'final_sha256':sha(final.read_bytes()),'final_size':[1080,1350],'preview_jpeg_base64':base64.b64encode(buf.getvalue()).decode('ascii')}
(qa/'QA-PREVIEW.json').write_text(json.dumps(preview,ensure_ascii=False,separators=(',',':'))+'\n')
(qa/'hashes.json').write_text(json.dumps({k:v for k,v in preview.items() if k!='preview_jpeg_base64'},indent=2)+'\n')
(out/'CREDITOS.md').write_text('# Fotografia real de arquivo — Jota Quest\nRogério Flausino no Brasília Music Festival, 26/09/2003. Marcello Casal Jr./Agência Brasil. CC BY 3.0 Brasil. Fotografia de arquivo, não é registro do show de dezembro de 2026. Corte, gradiente e diagramação ENTRESSALA.\nFonte: https://commons.wikimedia.org/wiki/File:Rogerio_flausino.jpeg\nLicença: https://creativecommons.org/licenses/by/3.0/br/\nSHA-1 original: '+sha1+'\nSHA-256 original: '+preview['source_sha256']+'\nSHA-256 final: '+preview['final_sha256']+'\n',encoding='utf-8')
print('RENDER_OK',json.dumps({k:v for k,v in preview.items() if k!='preview_jpeg_base64'}))
