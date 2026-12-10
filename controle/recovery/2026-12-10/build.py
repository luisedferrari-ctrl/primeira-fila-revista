from pathlib import Path
import json,copy,hashlib,shutil,datetime,sys,re,io
import requests
from bs4 import BeautifulSoup
from PIL import Image
from editorial_gate import check,legacy_rights_ok
from revista_rights import valid_editorial_rights
from revista_visual import check_visual
from revista_template import render_files,check_template,VERSION
from editorial_origin import expected_pages,verified_permalinks
c=json.loads(Path("controle/recovery/2026-12-10/input.json").read_text())
day=c["day"]; ident="EC-"+day; site="https://primeira-fila-revista.pages.dev/edicoes/"+day+"/"
old=Path("edicoes/2026-12-05"); out=Path("candidate-output"); root=out/"edicoes"/day
root.mkdir(parents=True,exist_ok=True); (root/"assets").mkdir(exist_ok=True)
now=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).isoformat(timespec="seconds")
def dump(p,x):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
m0=json.loads((old/"dados/edicao-2026-12-05.json").read_text());p0=json.loads((old/"editorial_gate.json").read_text());v0=json.loads((old/"visual_gate.json").read_text())
rows={x["id"]:copy.deepcopy(x) for x in m0["features"]+m0["news"]+m0["highlights"]}
units={u["id"]:copy.deepcopy(u) for u in p0["units"]+v0["highlights"]}
for row in c["fresh"]:rows[row["id"]]=row
for k,v in c["override"].items():rows[k].update(v)
sess=requests.Session();sess.headers.update({"User-Agent":"Mozilla/5.0 (compatible; editorial-source-check/1.0)"})
for sid,f in c["photos"].items():
 r=rows[sid]; page=sess.get(f["release"],timeout=30);page.raise_for_status()
 soup=BeautifulSoup(page.text,"html.parser")
 published=f["date"]
 if not published:
  for name in ("article:published_time","og:updated_time"):
   tag=soup.find("meta",property=name)
   if tag and re.match(r"2026-12-\d\d",tag.get("content","")):
    published=tag["content"][:10];break
  if not published:
   mt=re.search(r'"datePublished"\s*:\s*"(2026-12-\d\d)',page.text)
   if mt:published=mt.group(1)
  if not published:raise ValueError("Publication date missing for "+sid)
 response=sess.get(f["url"],timeout=40);response.raise_for_status()
 with Image.open(io.BytesIO(response.content)) as im:
  ext={"JPEG":"jpg","PNG":"png","WEBP":"webp"}[im.format];im.verify()
 rel="assets/"+sid+"."+ext; (root/rel).write_bytes(response.content);h=sha(root/rel)
 rights=dict(license="OFFICIAL PRESS RELEASE",evidence_url=f["release"],source_image_url=f["url"],channels=["revista"],distributor=f["distributor"],release_id=sid+" / "+published,source_credit=f["credit"],credit=f["credit"],published_on=published,checked_at=now,distribution_evidence=f["evidence"],asset_link_evidence="Foto publicada na fonte de divulgação "+f["release"]+"; URL "+f["url"]+"; SHA-256 "+h+".",basis_note="Material de divulgação de evento para cobertura editorial, sem autorização expressa presumida. Arquivo disponibilizado pela fonte preservado sem edição; contexto e crédito mantidos.",source_is_official_press_material=True,editorial_dissemination_supported=True,express_permission=False,editorial_only=True,restriction_conflict=False,photo_transform="proportional resize only; no crop or overlays")
 units[sid]=dict(id=sid,kind="photo",subject=r["title"],subject_specific=True,depicts=f["context"],context=f["context"],source_url=f["url"],source_key=f["url"],source_file=rel,final_file=rel,source_sha256=h,final_sha256=h,sources=list(dict.fromkeys([r["source"],f["release"],f["extra"]])),checked_at=now,rights=rights,**{"class":r["class"]})
 print("PHOTO",sid,h,published,flush=True)
primary=c["primary"]+c["news"]; highlights=c["highlights"]
for sid in primary+highlights:
 u=units[sid];r=rows[sid]
 if sid not in c["photos"]:
  for k in ("source_file","final_file"):
   name=u[k];src=old/name;dst=root/name
   assert sha(src)==u["source_sha256" if k=="source_file" else "final_sha256"],sid
   shutil.copyfile(src,dst)
 r.update(editionId=ident,checkedAt=day,editorialStatus="PUBLISHED")
 u.update(subject=r["title"],service=" · ".join([r["date"],r["time"],r["venue"],r["service"]]))
 r.update(imageRights="Material de imprensa documentado — "+u["rights"]["credit"],references=u["sources"],visualNote=u["context"],image=dict(file=u["final_file"],sourceUrl=u["source_url"],sourceKey=u["source_key"],sourceSha256=u["source_sha256"],finalSha256=u["final_sha256"],credit=u["rights"]["credit"],license=u["rights"]["license"],evidenceUrl=u["rights"]["evidence_url"],archive=u.get("archive",False),caption=u["context"]))
 if sid in primary:
  r.update(relativeUrl="materias/"+sid+"/",publicUrl=site+"materias/"+sid+"/");u["page"]="materias/"+sid+"/index.html"
 else:
  r.pop("relativeUrl",None);r.pop("publicUrl",None);r.pop("body",None);u.pop("page",None)
agenda=[{k:r[k] for k in ("id","title","date","time","city","venue","service","source")} | {"id":"agenda-"+r["id"],"section":"agenda"} for r in [rows[i] for i in primary+highlights] if r["id"]!="vila-papai-noel"]
agenda+=c["agenda"]
meta=dict(brand="ENTRESSALA",id=ident,editionId=ident,date=day,title=c["title"],status="PUBLISHED",checkedAt=day,features=[rows[s] for s in c["primary"]],news=[rows[s] for s in c["news"]],highlights=[rows[s] for s in highlights],agenda=agenda,cinema=c["cinema"],movies=[],sports=c["sports"],radar=c["radar"],routes=c["routes"],qaPending=[],publicUrl=site,editorialRights="Fotografias documentadas de divulgação editorial, créditos e contexto preservados. Eventos em continuidade reaproveitam arquivos originais verificados de 05/12; novas pautas têm fotografias próprias. Candidato não publicado até aprovação e smoke público.")
packet=dict(version="entressala-cor05-v1",id=ident,channel="revista",edition_manifest="dados/edicao-"+day+".json",index="index.html",cover_id=primary[0],units=[units[s] for s in primary])
email_ids=["nando-reis","sinfonica-natal","jota-quest","vila-papai-noel"]
visual=dict(version="entressala-cor09-v2",template_version=VERSION,id=ident,highlights=[units[s] for s in highlights],email_units={sid:"Divulgação editorial da pauta desta edição, vitrine de leitura com foto integral e crédito da fonte: "+units[sid]["rights"]["distribution_evidence"] for sid in email_ids})
dump(root/packet["edition_manifest"],meta);dump(root/"editorial_gate.json",packet);dump(root/"visual_gate.json",visual)
for rel,body in render_files(meta,packet,visual).items():
 p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(body.encode("utf-8"))
pages,reg,excluded=expected_pages(root,meta,True);assert not excluded and len(reg)==len(highlights),excluded
for rel,body in pages.items():
 p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(body.encode("utf-8"))
assert not verified_permalinks(root,meta,True)[1]
a=check(packet,root,require_review=False);b=check_visual(root,meta,packet,False,valid_editorial_rights,legacy_rights_ok);d=check_template(root,meta,packet,False)
dump(out/"gates.json",{"cor05":a,"cor09":b,"cor10":d,"status":"CANDIDATE_NOT_PUBLISHED"})
print(json.dumps({"cor05":a,"cor09":b,"cor10":d},ensure_ascii=False),flush=True)
assert not a["errors"] and not b["errors"] and not d,(a,b,d)
