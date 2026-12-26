"""Baixa do Wikimedia Commons somente os arquivos listados em pedido.json, com autor e licenca."""
import hashlib, html, io, json, re, time, pathlib, requests
from PIL import Image, ImageOps
R = pathlib.Path(__file__).parent
S = requests.Session()
S.headers["User-Agent"] = "ENTRESSALACulturalEditorialBot/0.2 (https://github.com/luisedferrari-ctrl/primeira-fila-revista)"
limpo = lambda s: re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", " ", s or ""))).strip()
meta = json.loads((R/"meta.json").read_text()) if (R/"meta.json").exists() else {}
(R/"img").mkdir(exist_ok=True)
for k, nome in json.loads((R/"pedido.json").read_text(encoding="utf-8")).items():
    if meta.get(k, {}).get("arquivo") == nome and (R/"img"/(k+".jpg")).exists(): continue
    try:
        r = S.get("https://commons.wikimedia.org/w/api.php", timeout=40, params=dict(action="query", format="json", titles="File:"+nome,
            prop="imageinfo", iiprop="url|size|extmetadata", iiurlwidth=1920)).json()
        i = next(iter(r["query"]["pages"].values()))["imageinfo"][0]; e = i["extmetadata"]; g = lambda c: limpo(e.get(c, {}).get("value"))
        time.sleep(3)
        q = S.get(i.get("thumburl") or i["url"], timeout=90); q.raise_for_status()
        im = ImageOps.exif_transpose(Image.open(io.BytesIO(q.content))).convert("RGB"); im.thumbnail((1920, 1920))
        im.save(R/"img"/(k+".jpg"), "JPEG", quality=88, optimize=True, progressive=True)
        meta[k] = dict(arquivo=nome, pagina=i["descriptionurl"], original=i["url"], largura=i["width"], altura=i["height"], autor=g("Artist"),
            licenca=g("LicenseShortName"), licenca_url=g("LicenseUrl"), data=g("DateTimeOriginal"), descricao=g("ImageDescription")[:300], restricoes=g("Restrictions"),
            sha256=hashlib.sha256((R/"img"/(k+".jpg")).read_bytes()).hexdigest())
        print("OK", k, im.size, meta[k]["licenca"], meta[k]["autor"])
    except Exception as x:
        meta[k] = dict(arquivo=nome, erro=type(x).__name__+" "+str(x)[:160]); print("ERRO", k, meta[k]["erro"])
    time.sleep(3)
for k, d in (json.loads((R/"divulgacao.json").read_text(encoding="utf-8")) if (R/"divulgacao.json").exists() else {}).items():
    if (R/"img"/(k+".jpg")).exists(): continue
    try:
        q = S.get(d["url"], timeout=60); q.raise_for_status()
        im = ImageOps.exif_transpose(Image.open(io.BytesIO(q.content))).convert("RGB"); tam = im.size; im.thumbnail((1920, 1920))
        im.save(R/"img"/(k+".jpg"), "JPEG", quality=90, progressive=True)
        meta[k] = dict(divulgacao=True, original=d["url"], pagina=d["pagina"], autor=d["credito"], licenca="divulgacao", largura=tam[0], altura=tam[1], sha256=hashlib.sha256((R/"img"/(k+".jpg")).read_bytes()).hexdigest())
        print("OK", k, tam)
    except Exception as x:
        meta[k] = dict(divulgacao=True, original=d["url"], erro=type(x).__name__+" "+str(x)[:160]); print("ERRO", k, meta[k]["erro"])
(R/"meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
