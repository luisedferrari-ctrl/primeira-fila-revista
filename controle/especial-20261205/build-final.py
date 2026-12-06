import json, hashlib, shutil, sys, os, datetime, html
from pathlib import Path
from urllib.parse import urlsplit
from PIL import Image
sys.path.insert(0,"/tmp/entressala-gate")
from editorial_gate import check, legacy_rights_ok
from revista_rights import valid_editorial_rights
from revista_visual import check_visual
from editorial_origin import expected_pages, verified_permalinks
p=Path("controle/especial-20261205"); data=json.loads((p/"final-data.json").read_text()); selected=json.loads((p/"selection.json").read_text())
root=Path("edicoes/2026-12-05");root.mkdir(parents=True,exist_ok=False);(root/"assets").mkdir();(root/"dados").mkdir()
day="2026-12-05"; ident="EC-"+day; site="https://primeira-fila-revista.pages.dev/edicoes/"+day+"/"
now=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).isoformat(timespec="seconds")
def dump(path,x):path.write_text(json.dumps(x,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
def e(v):return html.escape(str(v),quote=True)
def h(path):return hashlib.sha256(path.read_bytes()).hexdigest()
reports={}
for group in ("first","alt","final"):
  a=Path("/tmp/photos")/group
  for row in json.loads((a/"report.json").read_text()):
    for c in row["candidates"]:reports[(group,c["file"])]=(a,row,c)
rows={x["id"]:x for x in data["items"]}; units={}
for sid,group,asset,expected,credit,evidence,context,*archive in selected:
  a,r,c=reports[(group,asset)]; src=a/asset
  assert h(src)==expected==c["sha256"],sid
  rel="assets/"+sid+src.suffix; shutil.copyfile(src,root/rel)
  with Image.open(root/rel) as im:im.verify()
  rr=rows[sid]; isnews=sid in ("polytheama","gloria-rocha")
  sources=list(dict.fromkeys([rr["source"],r["page"]]))
  rights=dict(license="OFFICIAL PRESS RELEASE",evidence_url=r["page"],source_image_url=c["url"],channels=["revista"],distributor=r["distributor"],release_id=r["id"]+" / "+r["date"],source_credit=credit,credit=credit,published_on=r["date"],checked_at=now,distribution_evidence=evidence,asset_link_evidence="Arquivo exato "+c["url"]+" recuperado de "+r["page"]+"; SHA-256 "+expected+"; inspeção visual da fotografia correspondente.",basis_note="Base de distribuição editorial de imprensa documentada, não licença geral ou autorização expressa. Uso editorial contextualizado e arquivo integral, sem recorte, sobreposição ou alteração; crédito preservado. Nenhuma restrição específica contraditória identificada na evidência examinada.",source_is_official_press_material=True,editorial_dissemination_supported=True,express_permission=False,editorial_only=True,restriction_conflict=False,photo_transform="proportional resize only; no crop or overlays")
  u=dict(id=sid,kind="photo",subject=rr["event"],subject_specific=True,depicts=context,context=context,source_url=c["url"],source_key=c["url"],source_file=rel,final_file=rel,source_sha256=expected,final_sha256=expected,sources=sources,checked_at=now,rights=rights,service=rr["date"]+" · "+rr["time"]+" · "+rr["venue"]+" · "+rr["service"],**{"class":"news" if isnews else "event"})
  if archive:u.update(archive=True,archive_reason=archive[0])
  if sid=="polytheama":u.update(venue_photo=True,venue_is_subject=True)
  if rr.get("main"):u["page"]="materias/"+sid+"/index.html"
  units[sid]=u
units["vinhedo"]={"id":"vinhedo","kind":"typography","reason":"Fotografia municipal publicada sem vínculo suficiente de distribuição à imprensa para este arquivo; veículo alternativo usa outro fotógrafo. Mantida pauta com tipografia, sem apropriação de imagem.","attempts":[rows["vinhedo"]["source"],"https://vinhedo.ig.com.br/2026-11-30/vinhedo-divulga-programacao-do-natal-fantastico-2026.html"]}
assert len(units)==15
features=[];news=[];highlights=[]
for x in data["items"]:
  sid=x["id"];u=units[sid]; isnews=sid in ("polytheama","gloria-rocha")
  a=dict(id=sid,type="noticia" if isnews else "evento",title=x["event"],headline=x["title"],category=x["tag"],deck=x["deck"],date=x["date"],time=x["time"],city=x["city"],venue=x["venue"],service=x["service"],source=x["source"],editionId=ident,checkedAt=day,editorialStatus="PUBLISHED",**{"class":"news" if isnews else "event"})
  if u["kind"]=="photo":
    r=u["rights"];a.update(imageRights="Material de imprensa documentado — "+r["credit"],references=u["sources"],image=dict(file=u["final_file"],sourceUrl=u["source_url"],sourceKey=u["source_key"],sourceSha256=u["source_sha256"],finalSha256=u["final_sha256"],credit=r["credit"],license=r["license"],evidenceUrl=r["evidence_url"],archive=u.get("archive",False),caption=u["context"]),visualNote=u["context"])
  else:a.update(imageRights="Sem imagem — exceção tipográfica documentada.")
  if x.get("main"):
    a.update(body=x.get("body",[]),relativeUrl="materias/"+sid+"/",publicUrl=site+"materias/"+sid+"/")
    (news if isnews else features).append(a)
  else:highlights.append(a)
meta=dict(brand="ENTRESSALA",editionId=ident,id=ident,date=day,title="Dezembro em cena",status="PUBLISHED",checkedAt=day,features=features,news=news,highlights=highlights,agenda=[x for x in data["compact"] if x["section"]=="agenda"],cinema=[x for x in data["compact"] if x["section"]=="cinema"],movies=[],sports=[x for x in data["compact"] if x["section"]=="sports"],radar=[x for x in data["compact"] if x["section"]=="radar"],routes=data["routes"],qaPending=[],publicUrl=site,editorialRights="COR08: 14 fotografias autênticas com base de distribuição editorial documentada; uma exceção tipográfica. Sem licença geral presumida. Edição especial, distribuição sujeita a aprovação e smoke.")
dump(root/"dados"/("edicao-"+day+".json"),meta)
shutil.copyfile(p/"revista-final.css",root/"estilo.css")
def doc(title,body,up=""):
  return '<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+e(title)+' | ENTRESSALA</title><link rel="stylesheet" href="'+up+'estilo.css"></head><body>'+body+'</body></html>\n'
def head(up=""):
  return '<header class="mast"><div class="wrap"><div><a class="logo" href="'+(up or "./")+'">ENTRESSALA<em>.</em></a><div class="sub">Cultura, experiências e agenda regional</div></div><div class="issue">EDIÇÃO ESPECIAL<br>05 DEZ 2026</div></div></header>'
foot='<footer class="foot"><div class="wrap"><strong>ENTRESSALA.</strong><span>Informações verificadas em 05/12. Confirme alterações e disponibilidade nas fontes.</span><a href="https://www.instagram.com/entressala_/">@entressala_</a></div></footer>'
def fig(x,up="",cover=False):
  u=units[x["id"]]
  if u["kind"]=="typography":return '<div class="typecard"><span class="kicker">VINHEDO · MÚSICA &amp; NATAL</span><strong>10 DEZ<br>Beatles 4Ever</strong><small>19h30 · Praça Sant’Ana · Gratuito</small></div>'
  return '<figure><img '+('data-entressala-cover ' if cover else '')+'src="'+up+u["final_file"]+'" alt="'+e(u["depicts"])+'"><figcaption>'+e(u["rights"]["credit"])+' · '+e(u["context"])+' <a href="'+e(u["rights"]["evidence_url"])+'">Fonte da foto</a></figcaption></figure>'
def service(x):return '<div class="service"><strong>'+e(x["date"])+' · '+e(x["time"])+'</strong><br>'+e(x["venue"])+' · '+e(x["city"])+'<br>'+e(x["service"])+'<br><a href="'+e(x["source"])+'">Fonte oficial / ingressos ↗</a></div>'
def card(x,kind,cover=False):
  sid=x["id"];hl=kind=="highlight";link="materias/"+("destaque-" if hl else "")+sid+"/"
  title=e(x["event"] if hl else x["title"]);tag="h3" if hl else "h1" if cover else "h2"
  return '<article class="'+kind+'" '+('id="destaque-'+sid+'" ' if hl else '')+'data-entressala-unit="'+sid+'">'+fig(x,cover=cover)+'<div class="copy"><span class="tag">'+e(x["tag"])+'</span><'+tag+'>'+title+'</'+tag+'><p class="deck">'+e(x["deck"])+'</p>'+service(x)+'<a class="read" href="'+link+'">Ler '+("destaque" if hl else "matéria")+' ↗</a></div></article>'
def section(title,id,body,kicker=""):
  return '<section id="'+id+'"><div class="sectionhead"><h2>'+e(title)+'</h2><span>'+e(kicker)+'</span></div>'+body+'</section>'
def agenda_cards(xs):
  return '<div class="agenda-list">'+"".join('<article class="agenda-item" data-search="'+e(" ".join(str(x.get(k,"")) for k in ("title","city","date","venue","service")).lower())+'"><div class="tag">'+e(x["city"])+'</div><h3>'+e(x["title"])+'</h3><p><b>'+e(x["date"])+' · '+e(x["time"])+'</b><br>'+e(x["venue"])+'<br>'+e(x["service"])+'</p><a class="read" href="'+e(x["source"])+'">Fonte ↗</a></article>' for x in xs)+'</div>'
htmlbody=head()+'<nav><div class="wrap"><a href="#materias">Matérias</a><a href="#destaques">Destaques</a><a href="#agenda">Agenda</a><a href="#cinema">Cinema</a><a href="#esporte">Esporte</a><a href="#roteiros">Roteiros</a></div></nav><main class="wrap">'+card(data["items"][0],"hero",True)+'<div class="eyebrow"><b>DEZEMBRO EM CENA</b> &nbsp; | &nbsp; Uma edição especial para planejar os próximos dias: shows, teatro, concertos, arte e encontros gratuitos.</div>'+section("Em primeiro plano","materias",'<div class="grid">'+"".join(card(x,"story") for x in data["items"][1:4])+'</div>',"3 REPORTAGENS") +section("O que merece sua atenção","destaques",'<div class="grid">'+"".join(card(x,"highlight") for x in data["items"][4:])+'</div>',"11 DESTAQUES · MÚSICA, CENA E CIDADE")+section("Agenda para os próximos dias","agenda",'<div class="filter"><input id="buscar" aria-label="Buscar na agenda" placeholder="Buscar cidade, evento ou data..."></div>'+agenda_cards(meta["agenda"]),"SERVIÇO E LINKS OFICIAIS")+section("Cinema e audiovisual","cinema",agenda_cards(meta["cinema"]),"FILMES E SESSÕES")+section("Esporte e movimento","esporte",agenda_cards(meta["sports"]),"ATIVIDADES E PERCURSOS")+section("Radar","radar",agenda_cards(meta["radar"]),"MAIS ADIANTE")+section("Três roteiros para aproveitar","roteiros",'<div class="grid">'+"".join('<article class="route"><h3>'+e(x["title"])+'</h3><p>'+e(x["body"])+'</p></article>' for x in meta["routes"])+'</div>')+'</main>'+foot+'<script src="agenda.js"></script>'
(root/"index.html").write_text(doc("Dezembro em cena",htmlbody),encoding="utf-8")
(root/"agenda.js").write_text("const q=document.getElementById('buscar');q?.addEventListener('input',()=>document.querySelectorAll('#agenda .agenda-item').forEach(el=>{el.hidden=!el.dataset.search.includes(q.value.toLowerCase().trim())}));\n")
for x in data["items"][:4]:
  dest=root/"materias"/x["id"];dest.mkdir(parents=True)
  article='<main class="wrap"><article class="article"><a class="back" href="../../">← VOLTAR À EDIÇÃO</a><p class="tag">'+e(x["tag"])+'</p><h1>'+e(x["title"])+'</h1><p class="deck">'+e(x["deck"])+'</p>'+fig(x,"../../") + "".join("<p>"+e(v)+"</p>" for v in x["body"])+service(x)+'</article></main>'
  (dest/"index.html").write_text(doc(x["title"],head("../../")+article+foot,"../../"),encoding="utf-8")
pages,reg,excluded=expected_pages(root,meta,True)
assert not excluded and len(pages)==11,excluded
for rel,content in pages.items():
  target=root/rel;target.parent.mkdir(parents=True,exist_ok=True);target.write_text(content,encoding="utf-8")
assert not verified_permalinks(root,meta,True)[1]
emailids=["jota-quest","tarsila","polytheama","natal-jundiai"]
mail='<html lang="pt-BR"><body style="margin:0;background:#f4ead5;color:#143e33;font-family:Georgia,serif"><table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:#f4ead5"><tr><td align="center"><table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:640px;background:#fff9ea"><tr><td style="background:#07382b;color:#fff6dc;padding:24px 18px;border-bottom:6px solid #e9b643"><div style="font-size:42px;font-weight:bold;letter-spacing:-2px">ENTRESSALA.</div><div style="font:12px Arial">EDIÇÃO ESPECIAL · 05 DEZ 2026</div></td></tr><tr><td style="padding:20px 18px"><h1 style="font-size:34px;margin:0 0 12px">Dezembro em cena</h1><p style="font-size:17px;line-height:1.5">Quatro reportagens, onze destaques e uma agenda regional para planejar o fim do ano.</p><a href="'+site+'" style="display:inline-block;background:#a9202b;color:white;padding:12px 20px;text-decoration:none;font:bold 15px Arial">ABRIR A REVISTA COMPLETA</a></td></tr>'
for sid in emailids:
  x=rows[sid];u=units[sid];link=site+("materias/"+sid+"/" if x.get("main") else "materias/destaque-"+sid+"/")
  mail+='<tr><td data-entressala-email-unit="'+sid+'" style="padding:0 18px 22px"><a href="'+link+'"><img src="'+site+u["final_file"]+'" alt="'+e(u["depicts"])+'" width="604" style="display:block;width:100%;height:auto;border:0"></a><p style="font:11px/1.4 Arial;color:#526458;margin:6px 0">'+e(u["rights"]["credit"])+' · '+e(u["context"])+'</p><h2 style="font-size:24px;line-height:1.1;margin:10px 0">'+e(x["title"])+'</h2><p style="font-size:16px;line-height:1.45">'+e(x["deck"])+'</p><a href="'+link+'" style="font:bold 13px Arial;color:#a9202b">LER NA REVISTA ↗</a></td></tr>'
mail+='<tr><td style="padding:18px;background:#07382b;color:#fff6dc"><a href="'+site+'" style="color:#ffe18c">Ler toda a edição</a><p style="font:12px Arial">ENTRESSALA · Cultura e experiências na região</p></td></tr></table></td></tr></table></body></html>\n'
(root/"email-preview.html").write_text(mail,encoding="utf-8")
packet=dict(version="entressala-cor05-v1",id=ident,channel="revista",edition_manifest="dados/edicao-"+day+".json",index="index.html",cover_id="jota-quest",units=[units[x["id"]] for x in data["items"][:4]])
visual=dict(version="entressala-cor09-v2",id=ident,highlights=[units[x["id"]] for x in data["items"][4:]],email_units={sid:"Mesma fotografia integral e creditada da edição, em boletim editorial não comercial de apresentação da pauta; "+units[sid]["rights"]["distribution_evidence"] for sid in emailids})
dump(root/"editorial_gate.json",packet);dump(root/"visual_gate.json",visual)
a=check(packet,root,require_review=False);b=check_visual(root,meta,packet,False,valid_editorial_rights,legacy_rights_ok)
print(json.dumps({"cor05":a,"cor09":b},ensure_ascii=False,indent=2));assert not a["errors"] and not b["errors"]
Path("/tmp/qa").mkdir(exist_ok=True);dump(Path("/tmp/qa/gates-preview.json"),{"cor05":a,"cor09":b})
