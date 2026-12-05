"""Obtain the official press photo; licensed archive only on concrete failure. No publish API."""
import base64,hashlib,io,json
from pathlib import Path
import requests
from PIL import Image,ImageOps,ImageDraw,ImageFont
ID='ENTRESSALA-EXTRA-20261204-JOTA-QUEST'
out=Path('instagram/assets')/ID; qa=Path('instagram/extra-qa')/ID
out.mkdir(parents=True,exist_ok=True);qa.mkdir(parents=True,exist_ok=True)
release='https://www.indaiatuba.sp.gov.br/comunicacao/imprensa/noticias/36321/'
official='https://www.indaiatuba.sp.gov.br/comunicacao/imprensa/noticias/mini_copia-de-stg_7844-%281%29.jpg-copia.jpeg'
archive='https://upload.wikimedia.org/wikipedia/commons/b/b8/Jota_Quest_ao_vivo_em_Angra_dos_Reis_%2814.Jan.2023%29_-_01.jpg'
headers={'User-Agent':'ENTRESSALAEditorialBot/1.0 (https://github.com/luisedferrari-ctrl/primeira-fila-revista; editorial event photo)'}
attempts=[]
def fetch(url,minimum,expected=None):
    r=requests.get(url,headers=headers,timeout=30);r.raise_for_status()
    raw=r.content
    if expected: assert hashlib.sha1(raw).hexdigest()==expected,'source checksum mismatch'
    im=Image.open(io.BytesIO(raw));im.load();assert im.format in ('JPEG','PNG') and min(im.size)>=minimum,('insufficient resolution',im.size)
    return raw,ImageOps.exif_transpose(im).convert('RGB')
try:
    raw,src=fetch(official,700)
    variant='press'; url=official; credit='DIVULGAÇÃO OFICIAL • Prefeitura de Indaiatuba • 30/11/2026'
    source_id='press:indaiatuba:release-1282:stg_7844'
    source_page=release
    attempts.append({'source':official,'result':'downloaded official release image'})
except Exception as e:
    attempts.append({'source':official,'result':str(e)})
    raw,src=fetch(archive,700,'3e85ae38edc7429e9f89efde46ef6471ff5c0494')
    variant='archive';url=archive;credit='ARQUIVO • Minerva97/Commons • CC0 • Jan/2023'
    source_id='commons:jota quest ao vivo em angra dos reis (14.jan.2023) - 01.jpg'
    source_page='https://commons.wikimedia.org/wiki/File:Jota_Quest_ao_vivo_em_Angra_dos_Reis_(14.Jan.2023)_-_01.jpg'
    attempts.append({'source':archive,'result':'downloaded and checksum verified'})
W,H=1080,1350; art=Image.new('RGB',(W,H),(15,26,25)); d=ImageDraw.Draw(art)
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'; BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def font(n,b=False):return ImageFont.truetype(BOLD if b else FONT,n)
white=(249,247,234);gold=(237,190,104);muted=(204,214,204)
def line(y,t,n=38,color=white,b=False,x=54):
    f=font(n,b);assert d.textbbox((x,y),t,font=f)[2]<=W-40,t;d.text((x,y),t,font=f,fill=color)
# Logo outside photo; official press image remains intact, scaled proportionally,
# not cropped, tinted, or overlaid. All editorial text is outside the image.
line(24,'ENTRESSALA.',36,white,True)
photo=ImageOps.contain(src,(1080,660),Image.Resampling.LANCZOS)
art.paste(photo,((W-photo.width)//2,85+(660-photo.height)//2))
d.rounded_rectangle((54,762,350,810),radius=9,fill=gold)
line(766,'SHOW GRATUITO',27,(15,26,25),True,x=70)
line(821,'JOTA QUEST',84,white,True)
line(919,'em Indaiatuba',56,white,True)
d.line((54,994,1026,994),fill=(70,92,87),width=2)
line(1010,'13 DEZ 2026  •  19H30',43,gold,True)
line(1070,'Palco em frente à Prefeitura',38,white,True)
line(1123,'Av. Eng. Fábio Roberto Barnabé, 2800',31,muted)
line(1172,'Fonte: Prefeitura de Indaiatuba',29,muted)
line(1214,'Siga @entressala_ para descobrir shows.',34,white,True)
line(1291,credit,25,muted)
final=out/'01.jpg';art.save(final,'JPEG',quality=94,optimize=True,subsampling=0)
def sha(b):return hashlib.sha256(b).hexdigest()
with Image.open(final) as im:
    im.thumbnail((390,488),Image.Resampling.LANCZOS); buf=io.BytesIO();im.save(buf,'JPEG',quality=90)
meta={'id':ID,'variant':variant,'source_url':url,'source_page':source_page,'source_image_id':source_id,'credit':credit,'source_sha1':hashlib.sha1(raw).hexdigest(),'source_sha256':sha(raw),'source_size':list(src.size),'final_sha256':sha(final.read_bytes()),'final_size':[1080,1350],'attempts':attempts,'photo_transform':'proportional resize only; no crop or overlays'}
(qa/'hashes-current.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
(qa/'QA-PREVIEW-CURRENT.json').write_text(json.dumps({**meta,'preview_jpeg_base64':base64.b64encode(buf.getvalue()).decode('ascii')},ensure_ascii=False,separators=(',',':'))+'\n')
(out/'CREDITOS.md').write_text('# Fotografia real\n'+credit+'\nFonte original: '+source_page+'\nURL: '+url+'\nFoto redimensionada proporcionalmente; texto fora da fotografia. Não é registro do show futuro em Indaiatuba.\nSHA-256 original: '+meta['source_sha256']+'\nSHA-256 final: '+meta['final_sha256']+'\n',encoding='utf-8')
print('RENDER_CURRENT_OK',json.dumps(meta,ensure_ascii=False))
