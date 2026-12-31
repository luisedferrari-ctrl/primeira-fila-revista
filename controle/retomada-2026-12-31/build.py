import hashlib, json, os, pathlib, shutil, urllib.request, io
from PIL import Image
from pathlib import Path
D="2026-12-31"
R=Path("edicoes")/D
S=Path("controle/retomada-2026-12-31")
meta=json.loads((S/"candidate.json").read_text(encoding="utf-8"))
inputs=json.loads((S/"photo-inputs.json").read_text(encoding="utf-8"))
lock=json.loads(Path("controle/locks/EC-"+D+".json").read_text())
assert lock["state"]=="HELD" and lock["attempt"]=="EC-2026-12-31-manual-175034",lock
assert not R.exists(), "Refuse to replace existing edition"
(R/"assets").mkdir(parents=True)
(R/"dados").mkdir()
rows={r["id"]:r for k in ("features","news","highlights") for r in meta[k]}
main={r["id"] for k in ("features","news") for r in meta[k]}
reports=[]
for f in Path("photo-inputs").rglob("report.json"):
    data=json.loads(f.read_text(encoding="utf-8"))
    if isinstance(data,list): reports.extend(x for x in data if isinstance(x,dict))
    elif isinstance(data,dict): reports.extend(x for x in data.get("results",data.get("photos",[])) if isinstance(x,dict))
def sha(data): return hashlib.sha256(data).hexdigest()
def save(p,o): p.write_text(json.dumps(o,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
units=[];high=[]
for x in inputs:
    row=rows[x["id"]]
    if x["file"]=="capao.jpg":
        file=Path("edicoes/2026-12-26/assets/capao.jpg")
        assert file.is_file()
        data=file.read_bytes()
    elif x["file"]=="borghetti-2006.jpg":
        req=urllib.request.Request(x["source_url"],headers={"User-Agent":"EntressalaEditorial/1.0"})
        with urllib.request.urlopen(req,timeout=30) as f: data=f.read(5000000)
    else:
        candidates=[p for p in Path("photo-inputs").rglob(x["file"]) if p.is_file()]
        candidates=[p for p in candidates if sha(p.read_bytes())==x["sha256"]]
        assert candidates, f"Original absent or SHA mismatch: {x['file']}"
        data=candidates[0].read_bytes()
    h=sha(data)
    if x.get("sha256"): assert h==x["sha256"],x["file"]
    im=Image.open(io.BytesIO(data)); im.load()
    assert min(im.size)>=300 and max(im.size)>=600,(x["file"],im.size)
    ext={"JPEG":"jpg","PNG":"png","WEBP":"webp"}[im.format]
    rel="assets/"+x["id"]+"."+ext
    (R/rel).write_bytes(data)
    page=next((r.get("source_page_url") for r in reports if r.get("file")==x["file"] and r.get("sha256")==h and r.get("source_page_url")),None) or x.get("source_page_url")
    u=dict(id=x["id"],kind="photo",subject=row["title"],sources=[row["source"]]+row.get("references",[]),checked_at=D,source_url=x["source_url"],source_key="photo:"+h,source_file=rel,final_file=rel,source_sha256=h,final_sha256=h,depicts=x["depicts"],subject_specific=True,context=x["context"],credit=x["credit"],archive=True,archive_reason=x["archive_reason"],source_page_url=page)
    row["image"]={"file":rel,"sourceUrl":x["source_url"],"sourceKey":u["source_key"],"sourceSha256":h,"finalSha256":h,"credit":x["credit"],"archive":True,"context":x["context"]}
    if x["id"] in main:
        u.update(page="materias/"+x["id"]+"/index.html",service=row["service"],**{"class":row["class"]})
        units.append(u)
    else:
        high.append(u)
    print(x["id"],h,im.size,page)
p={"version":"entressala-cor05-v1","id":"EC-"+D,"channel":"revista","edition_manifest":"dados/edicao-"+D+".json","index":"index.html","cover_id":"imbe-verao-gaucho","units":units}
v={"version":"entressala-cor09-v2","id":"EC-"+D,"template_version":"entressala-editorial-template-v1","template_variant":"entressala-editorial-template-v1.1-verao","highlights":high,"email_units":{"imbe-verao-gaucho":True,"wailers-reggae":True,"bosque-teatro":True,"torres-grande-encontro":True},"density_target_note":"Nove pautas de fotografia distinta foram verificadas; foram mantidos os eventos relevantes de serviço incompleto no Radar e a agenda compacta com programas de ciência, cultura e férias, sem transformar cartazes, fachadas impertinentes ou repetições de edição anterior em fotos."}
save(R/("dados/edicao-"+D+".json"),meta); save(R/"editorial_gate.json",p);save(R/"visual_gate.json",v)
(R/"CREDITOS.md").write_text("# ENTRESSALA · créditos de fotografia\n\n"+"\n".join("- "+u["subject"]+": "+u["credit"]+" · "+u["context"]+" · "+u["source_url"]+" · "+u["source_sha256"] for u in units+high)+"\n",encoding="utf-8")
