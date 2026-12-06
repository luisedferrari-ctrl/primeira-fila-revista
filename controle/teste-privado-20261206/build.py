"""Private new issue: no public deployment, no distribution-list dispatch."""
import copy,json,hashlib,os,shutil,datetime,re,base64,mimetypes
from pathlib import Path
from urllib.parse import urlsplit
from bs4 import BeautifulSoup
from PIL import Image
import requests
from revista_template import render_files,check_template,VERSION
from editorial_gate import check,legacy_rights_ok
from revista_rights import valid_editorial_rights
from revista_visual import check_visual
from editorial_origin import expected_pages,verified_permalinks
old=Path(os.environ["SAMPLE_ROOT"])
root=Path(os.environ["ISSUE_ROOT"]); root.mkdir(parents=True); (root/"assets").mkdir();(root/"dados").mkdir()
out=Path(os.environ["OUTPUT_ROOT"]);out.mkdir(parents=True,exist_ok=True)
day="2026-12-06"; ident="EC-"+day
site="https://primeira-fila-revista.pages.dev/edicoes/"+day+"/"
now=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).isoformat(timespec="seconds")
def dump(p,o):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(o,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
p0=json.loads((old/"editorial_gate.json").read_text());v0=json.loads((old/"visual_gate.json").read_text());m0=json.loads((old/p0["edition_manifest"]).read_text())
oldrows={r["id"]:r for r in m0["features"]+m0["news"]+m0["highlights"]}
units={u["id"]:copy.deepcopy(u) for u in p0["units"]+v0["highlights"]}
rows={}
primary=["coral-janelas","orquestra-jundiai","danca","poema"]
highlight=["bibi","tarsila","jota-quest","trilhos","bondosas","sousas","corpo-sonoro","presepios","natal-jundiai","encantos","vinhedo"]
assert len(set(primary+highlight))==15
# Fresh editorial focus and copy; retain verified upcoming service and exact unchanged original photographs
# where a subject remains relevant to the same week; no claim that these photographs are newly captured.
def mk(sid,title,headline,cat,deck,date,time,city,venue,service,source,body):
    return dict(id=sid,title=title,headline=headline,category=cat,deck=deck,date=date,time=time,city=city,venue=venue,service=service,source=source,body=body,type="evento",**{"class":"event"})
coral_source="https://cultura.jundiai.sp.gov.br/agenda-cultural/coral-nas-janelas-do-museu-2026-smcult/"
coral_release="https://jundiai.sp.gov.br/noticias/2026/11/17/inscricoes-abertas-para-o-coral-nas-janelas-tradicao-que-celebra-o-natal-no-centro-de-jundiai/"
poema_release="https://prefeitura.sp.gov.br/web/cultura/w/amizade-poesia-e-voos-confira-seis-pe%C3%A7as-infantis-gratuitas-nos-teatros-municipais-de-sp-para-levar-crian%C3%A7as-em-dezembro"
rows["coral-janelas"]=mk("coral-janelas","Coral nas Janelas do Museu","Quando a cidade vira partitura","CAPA · MÚSICA E PATRIMÔNIO","No Solar do Barão, vozes de diferentes cidades transformam a fachada histórica em palco. Quatro noites gratuitas convidam a ouvir o centro de Jundiaí de outro modo.","08 a 11/12/2026","18h: primeiras apresentações; confira horários de cada grupo","Jundiaí","Solar do Barão, Rua Barão de Jundiaí, 762","Gratuito. Ao ar livre; confirme eventuais ajustes da programação na fonte.",coral_source,[
"Há concertos em que a arquitetura participa da música. Em Jundiaí, as janelas do Solar do Barão voltam a servir de cenário para conjuntos vocais. Em vez de uma plateia voltada para um palco convencional, a rua torna-se o lugar de escuta: as vozes chegam de uma construção que também guarda parte da história da cidade.",
"A programação começa em 8 de dezembro. Na terça, o Coral Infantojuvenil Municipal de Jundiaí canta às 19h, seguido pelo Coral Cristo Salva Itupeva às 20h. Na quarta, quatro grupos se apresentam entre 18h e 20h. Na quinta, às 18h, está previsto o Projeto Canarinhos da Terra; às 19h, o Coral Casa de Deus. Na sexta, Canto da Terra & Vozes Afro, de Salto, está anunciado para 19h.",
"Vale chegar cedo para caminhar pelo centro e conhecer as exposições natalinas. A programação é gratuita, mas o calendário informa que os horários podem sofrer ajustes. A fotografia de divulgação remete a uma edição anterior do Coral nas Janelas, não às apresentações de 2026."])
rows["poema"]=mk("poema","Poema — Cia. Mevitevendo","O palco onde os sonhos ganham corpo","TEATRO · INFÂNCIAS","Bonecos, máscaras e figuras imaginárias dão forma a um espetáculo visual do festival municipal de teatro, com sessão gratuita neste domingo.","06/12/2026","16h","São Paulo","Teatro Alfredo Mesquita, Santana","Gratuito; retirada pelo Sympla, sujeita à disponibilidade. Duração: 50 min.",poema_release,[
"Um teatro que parece ter saído de uma floresta: é a imagem que orienta Poema, da Cia. Mevitevendo. O espetáculo explora a potência da máscara e da figura animada. A proposta é que a imaginação tenha tempo de trabalhar, em vez de depender de uma explicação a cada instante.",
"Com direção de Cleber Laguna e Marcia Fernandes, a peça integra o Festival 2026 Em Cena, que reúne teatro, dança e circo em equipamentos municipais paulistanos. A sessão deste domingo ocorre às 16h, no Teatro Alfredo Mesquita, em Santana.",
"Quem pretende aproveitar o festival em família encontra ainda opções em outros teatros. A entrada é gratuita, com retirada semanal de ingressos pela plataforma anunciada. Confirme a disponibilidade antes de sair e escolha uma sessão compatível com o deslocamento."])
rows["orquestra-jundiai"]=copy.deepcopy(oldrows["orquestra-jundiai"]);rows["orquestra-jundiai"].update(headline="De Saint-Saëns aos Beatles: um Natal em dois movimentos",category="MÚSICA · CONCERTO",deck="Orquestra e Coral Municipal de Jundiaí unem música de concerto e canções populares em duas apresentações gratuitas.",body=[
"O repertório anunciado para o encerramento da temporada da Orquestra Municipal de Jundiaí combina duas tradições que raramente dividem o mesmo programa. Na primeira parte, trechos do Oratório de Natal de Camille Saint-Saëns dialogam com a Pavana de Gabriel Fauré e a Fantasia sobre Greensleeves de Ralph Vaughan Williams.",
"Claudia Feres rege a orquestra; Vasti Atique conduz o coral participante. Depois do intervalo musical entre os universos erudito e popular, o programa segue com canções dos Beatles e de seus integrantes em carreira solo, incluindo temas associados ao Natal e à paz. É uma boa ocasião para levar ao concerto alguém que ainda não tem o hábito de ouvir uma orquestra ao vivo.",
"Há duas oportunidades: sábado, dia 12, no Polytheama, e domingo, dia 13, na Paróquia Nossa Senhora da Conceição, ambas às 20h. Para o teatro, a retirada gratuita está anunciada a partir da véspera. A imagem de divulgação é da mesma orquestra em outro concerto desta temporada."])
rows["danca"]=copy.deepcopy(oldrows["danca"]);rows["danca"].update(headline="Nove países, um palco em movimento",category="DANÇA · AMÉRICA LATINA",date="06 a 12/12/2026 (programação restante)",time="Horários por atividade",service="Ingressos anunciados: R$ 20 inteira e R$ 10 meia; Sympla. Consulte disponibilidade e condições por atividade.",deck="A reta final de Dança à Deriva conecta coreografia, performance e pesquisa artística com obras de diferentes países latino-americanos.",body=[
"A dança contemporânea não precisa partir de uma história narrada. Pode nascer de uma pergunta sobre memória, espaço ou identidade e construir uma resposta por meio do gesto. Dança à Deriva reúne artistas de nove países, com abordagens que transitam entre dança, performance e teatralidade.",
"Na programação restante, o dia 6 inclui apresentações do México, Brasil e Venezuela. Em 7 de dezembro, o Centro Cultural Nave Coletiva recebe um fórum de artistas e gestores, além de uma obra colombiana. A partir de terça, a Funarte volta a reunir sessões noturnas, com artistas brasileiros e latino-americanos.",
"Para conhecer o encontro, vale escolher uma noite com mais de uma obra anunciada, respeitando os horários e regras de acesso. A programação encerra no sábado, 12. O comunicado da Funarte informa valores de R$ 20 e R$ 10 para os ingressos; a plataforma indica as condições de cada sessão."])
updates={
"bibi":("A memória de Bibi em cena","O musical brasileiro ganha uma homenagem no SESI Campinas, acompanhada de uma conversa sobre sua história."),
"tarsila":("A cor do modernismo chega à ribalta","No Municipal, a trajetória de Tarsila do Amaral encontra a linguagem do musical."),
"jota-quest":("O domingo do pop-rock","O show gratuito da banda encerra as celebrações de aniversário de Indaiatuba; reserve tempo para chegar ao palco externo."),
"trilhos":("Uma cidade lembrada pelo corpo","A Cia. Jovem de Dança revisita a memória ferroviária de Jundiaí numa estreia de 55 minutos."),
"bondosas":("Quando o riso desconcerta","Uma sátira no Teatro de Arena coloca três carpideiras diante dos segredos de um velório."),
"sousas":("Três dias à margem do Atibaia","A Vila Natalina reúne música, feira e programação familiar na Praça Beira-Rio."),
"corpo-sonoro":("O som como matéria de invenção","A Orquestra Experimental de Repertório apresenta programa que inclui uma homenagem a Naná Vasconcelos."),
"presepios":("O Natal em miniatura","Peças feitas por moradores dão à tradição artesanal um espaço de encontro no centro histórico."),
"natal-jundiai":("A praça como sala de estar","Luzes, carrossel e roda-gigante convidam a redescobrir o centro de Jundiaí depois do anoitecer."),
"encantos":("A cultura ocupa o Parque Ecológico","O calendário municipal reúne atividades gratuitas; consulte as datas ainda previstas."),
"vinhedo":("Tributo aos Beatles na praça","Beatles 4Ever integra a programação natalina gratuita de Vinhedo na quinta-feira.")
}
for sid in highlight:
    rows[sid]=copy.deepcopy(oldrows[sid])
    rows[sid]["headline"],rows[sid]["deck"]=updates[sid]
    rows[sid].pop("body",None)
    for k in ("relativeUrl","publicUrl"):rows[sid].pop(k,None)
# New exact press photographs, not generated. Source image bytes preserved.
def acquire_new(sid,url,release,credit,date,context,description,distributor,evidence,archive_reason=None,expected=None):
    headers={"User-Agent":"Mozilla/5.0","Referer":release}
    response=requests.get(url,headers=headers,timeout=35); response.raise_for_status()
    from io import BytesIO
    with Image.open(BytesIO(response.content)) as im:
        ext={"JPEG":"jpg","PNG":"png","WEBP":"webp"}[im.format]; im.verify()
    rel="assets/"+sid+"."+ext; (root/rel).write_bytes(response.content);h=sha(root/rel)
    if expected:assert h==expected,(sid,h)
    rights=dict(license="OFFICIAL PRESS RELEASE",evidence_url=release,source_image_url=url,channels=["revista"],distributor=distributor,release_id=sid+" / "+date,source_credit=credit,credit=credit,published_on=date,checked_at=now,distribution_evidence=evidence,asset_link_evidence="Imagem exata "+url+" vinculada ao comunicado "+release+"; arquivo íntegro SHA-256 "+h+".",basis_note="Material de imprensa para cobertura editorial, sem autorização expressa presumida. Sem recorte, sobreposição ou modificação. Crédito e contexto mantidos.",source_is_official_press_material=True,editorial_dissemination_supported=True,express_permission=False,editorial_only=True,restriction_conflict=False,photo_transform="proportional resize only; no crop or overlays")
    r=rows[sid]
    u=dict(id=sid,kind="photo",subject=r["title"],subject_specific=True,depicts=description,context=context,source_url=url,source_key=url,source_file=rel,final_file=rel,source_sha256=h,final_sha256=h,sources=list(dict.fromkeys([r["source"],release])),checked_at=now,rights=rights,service=r["date"]+" · "+r["time"]+" · "+r["venue"]+" · "+r["service"],**{"class":"event"})
    if archive_reason:u.update(archive=True,archive_reason=archive_reason)
    units[sid]=u
    (out/("source-"+sid+".json")).write_text(json.dumps({"url":url,"source":release,"sha256":h,"bytes":len(response.content)},indent=2))
    (out/("source-"+sid+"."+ext)).write_bytes(response.content)
acquire_new("coral-janelas","https://jundiai.sp.gov.br/noticias/wp-content/uploads/sites/32/2026/11/natal_luz_2025-323-1280x853.jpg",coral_release,"Fotógrafos PMJ","2026-11-17","Arquivo de 2025: cantores nas janelas do Solar do Barão, divulgado pela Prefeitura em 17/11/2026; não é registro das sessões futuras.","Coral e público diante da fachada iluminada do Solar do Barão","Assessoria de Imprensa da Prefeitura de Jundiaí","Comunicado assinado pela Assessoria de Imprensa, crédito Fotógrafos PMJ e galeria com opção explícita de baixar a fotografia em resolução original. Foto exata embutida no corpo do release.",archive_reason="Evento de 2026 ainda não ocorreu; o release de 17/11 distribui foto identificada de 2025 para divulgar a edição atual.",expected="5af76cbe5eb371cf5a40659e0251eaa6bfce85146fd4a29b671f8703ee37fa7c")
acquire_new("poema","https://prefeitura.sp.gov.br/documents/11419056/0/mn%2B%C3%A7.png/a1acf14a-d253-d528-dc45-6e36c70d76f5?t=1796234431221",poema_release,"Divulgação / Secretaria Municipal de Cultura e Economia Criativa de São Paulo","2026-12-02","Fotografia promocional de Poema, Cia. Mevitevendo, publicada em comunicado de 02/12; não é registro da sessão futura.","Figura cênica com máscara e mãos gigantes, em cena de Poema","Assessoria de imprensa da Secretaria Municipal de Cultura e Economia Criativa de São Paulo","Comunicado institucional de 02/12 com seção Informações à imprensa e contato de assessoria. Figura exata legendada Peça de teatro Poemas, Foto: divulgação, no comunicado; fotografia de cena da montagem.")
# Verify copied originals against recorded hashes and keep rights evidence, do not pretend they were acquired anew.
for sid in primary+highlight:
    u=units[sid];r=rows[sid]
    if sid not in ("coral-janelas","poema") and u.get("final_file"):
        for k in ("source_file","final_file"):
            name=u[k];src=old/name;dst=root/name
            assert sha(src)==u["source_sha256" if k=="source_file" else "final_sha256"]
            dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
    r.update(editionId=ident,checkedAt=day,editorialStatus="PUBLISHED")
    if u.get("kind")!="typography":
        u.update(subject=r["title"],service=r["date"]+" · "+r["time"]+" · "+r["venue"]+" · "+r["service"])
        r.update(imageRights="Material de imprensa documentado — "+u["rights"]["credit"],references=u["sources"],visualNote=u["context"],image=dict(file=u["final_file"],sourceUrl=u["source_url"],sourceKey=u["source_key"],sourceSha256=u["source_sha256"],finalSha256=u["final_sha256"],credit=u["rights"]["credit"],license=u["rights"]["license"],evidenceUrl=u["rights"]["evidence_url"],archive=u.get("archive",False),caption=u["context"]))
    if sid in primary:
        r.update(relativeUrl="materias/"+sid+"/",publicUrl=site+"materias/"+sid+"/")
        u["page"]="materias/"+sid+"/index.html"
    else:u.pop("page",None)
def service_row(id,title,date,time,city,venue,service,source,section="agenda"):
    return dict(id=id,title=title,date=date,time=time,city=city,venue=venue,service=service,source=source,section=section)
new=[
service_row("coral-8","Coral nas Janelas — terça","08/12","18h, 19h, 20h","Jundiaí","Solar do Barão","Coral de Cajamar, Coral Infantojuvenil Municipal e Coral Cristo Salva Itupeva; gratuito.",coral_source),
service_row("coral-9","Coral nas Janelas — quarta","09/12","18h, 18h30, 19h, 20h","Jundiaí","Solar do Barão","Quatro grupos vocais; gratuito.",coral_source),
service_row("coral-10","Coral nas Janelas — quinta","10/12","18h e 19h","Jundiaí","Solar do Barão","Canarinhos da Terra e Coral Casa de Deus; gratuito.",coral_source),
service_row("coral-11","Coral nas Janelas — sexta","11/12","18h, 19h, 20h","Jundiaí","Solar do Barão","O Grupão Especial, Canto da Terra & Vozes Afro e coral da Igreja de Jesus Cristo dos Santos dos Últimos Dias; gratuito.",coral_source),
service_row("viola","Audição de Viola Caipira","06/12","17h","Indaiatuba","Centro Cultural Hermenegildo Pinto (Piano), Av. Eng. Fábio Roberto Barnabé, 5924","Gratuito; retirada de ingressos 1h antes no local.","https://indaiatuba.sp.gov.br/comunicacao/imprensa/noticias/36334/"),
service_row("rua","Rua","06/12","12h","São Paulo","Teatro Alfredo Mesquita","Gratuito; Sympla, sujeito à disponibilidade; 60 min.",poema_release),
service_row("poema-dom","Poema","06/12","16h","São Paulo","Teatro Alfredo Mesquita","Gratuito; Sympla, sujeito à disponibilidade; 50 min.",poema_release),
service_row("pelucia","Planeta Pelúcia","06/12","12h","São Paulo","Teatro João Caetano","Gratuito; Sympla, sujeito à disponibilidade; 60 min.",poema_release),
service_row("diferentao","Diferentão — O passarinho que não sabia cantar","06/12","16h","São Paulo","Teatro João Caetano","Gratuito; Sympla, sujeito à disponibilidade; 60 min.",poema_release),
service_row("danca-dom","Dança à Deriva — domingo","06/12","18h, 19h e 20h","São Paulo","Complexo Cultural Funarte SP","Obras do México, Brasil e Venezuela; confira ingressos por atividade.",rows["danca"]["source"]),
service_row("danca-seg","Dança à Deriva — fórum e apresentação","07/12","10h–19h; apresentação às 20h","São Paulo","Centro Cultural Nave Coletiva","Fórum ENTRAMADAS e Obra Mala; consulte regras da programação.",rows["danca"]["source"]),
service_row("sp-iluminado","Natal Iluminado — pista de patinação","Até 06/01/2027","11h–20h","São Paulo","Largo do Patriarca","Gratuito; cadastro local; recomendação acima de seis anos, menores acompanhados.","https://prefeitura.sp.gov.br/web/turismo/w/natal-iluminado-no-centro-hist%C3%B3rico-ter%C3%A1-pista-de-patina%C3%A7%C3%A3o-e-ruas-iluminadas"),
service_row("corrida-boa","Corrida Boa de Natal","12/12","20h","Jundiaí","Solar do Barão; concentração na Rua Naim Miguel","6 km; lote solidário sujeito a vagas, com doação de 1 brinquedo novo ou 5 kg de alimentos. Inscrição Sympla; lote geral Ticket Sports.","https://jundiai.sp.gov.br/noticias/2026/12/05/corrida-boa-de-natal-une-esporte-solidariedade-e-clima-natalino-no-centro-de-jundiai/","sports"),
service_row("corrida-eva","Corrida Jundiaí 370 anos — Leva Eu","13/12","7h","Jundiaí","Espaço Expressa","7 km corrida, 3 km caminhada. Show Banda Eva após a prova exclusivo a inscritos identificados; consulte valores e vagas.","https://www.ticketsports.com.br/Evento/89017/Cadastro","sports"),
service_row("bicicleta","A bicicleta que tinha bigodes","19 e 20/12","12h","São Paulo","Teatro Cacilda Becker","Gratuito; retirada via Sympla, sujeita à disponibilidade.",poema_release,"radar"),
service_row("voos","E se fosse uma bomba?","19 e 20/12","16h","São Paulo","Teatro Alfredo Mesquita","Gratuito; retirada via Sympla, sujeita à disponibilidade.",poema_release,"radar")
]
# Keep continuing programs from yesterday's verified calendar, not expired entries.
agenda=[r for r in m0["agenda"] if not str(r.get("date","")).startswith("Notícia")]
# exclude overlapping coral/dance/poema summary to avoid duplication in agenda
agenda=[r for r in agenda if r.get("id") not in ("service-danca",)]
agenda=new[:12]+agenda
meta=dict(brand="ENTRESSALA",id=ident,editionId=ident,date=day,title="Vozes que iluminam dezembro",status="PUBLISHED",checkedAt=day,features=[rows[s] for s in primary],news=[],highlights=[rows[s] for s in highlight],agenda=agenda,cinema=m0["cinema"],movies=m0["movies"],sports=[r for r in new if r["section"]=="sports"]+m0["sports"],radar=[r for r in new if r["section"]=="radar"]+m0["radar"],routes=[
dict(title="Terça: música nas ruas ou no palco",body="Dia 8, escolha entre a programação do Coral nas Janelas, em Jundiaí, ou os Tambores do Sol Nascente às 20h, em Indaiatuba. Ambas as atividades são gratuitas. Não conte com chegar a tempo das duas apresentações."),
dict(title="Sábado: concerto ou corrida",body="Em 12/12, a Orquestra Municipal se apresenta às 20h no Polytheama, no mesmo horário da Corrida Boa de Natal. Faça uma escolha; reserve os ingressos ou a inscrição com antecedência."),
dict(title="Domingo em família",body="Em 6/12, o festival paulistano oferece teatro infantil em Santana e Vila Clementino. Se preferir ficar em Indaiatuba, a audição de viola às 17h é uma alternativa gratuita. Confira retirada e lotação.")
],qaPending=[],publicUrl=site,editorialRights="Edição privada experimental, não publicada. Recuradoria com fotografias reais documentadas; mantém material de imprensa pertinente a eventos futuros da mesma semana.")
packet=dict(version="entressala-cor05-v1",id=ident,channel="revista",edition_manifest="dados/edicao-"+day+".json",index="index.html",cover_id=primary[0],units=[units[s] for s in primary])
email_ids=primary
visual=dict(version="entressala-cor09-v2",template_version=VERSION,id=ident,highlights=[units[s] for s in highlight],email_units={sid:"Material de imprensa para cobertura editorial em revista e vitrine editorial individual, arquivo integral creditado; "+units[sid]["rights"]["distribution_evidence"] for sid in email_ids})
dump(root/packet["edition_manifest"],meta);dump(root/"editorial_gate.json",packet);dump(root/"visual_gate.json",visual)
for rel,body in render_files(meta,packet,visual).items():
    path=root/rel;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(body.encode("utf-8"))
pages,reg,excluded=expected_pages(root,meta,True)
assert not excluded and len(reg)==11,excluded
for rel,body in pages.items():
    path=root/rel;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(body.encode("utf-8"))
assert not verified_permalinks(root,meta,True)[1]
a=check(packet,root,require_review=False);b=check_visual(root,meta,packet,False,valid_editorial_rights,legacy_rights_ok);c=check_template(root,meta,packet,False)
dump(out/"gates.json",{"cor05":a,"cor09":b,"cor10":c,"publication":"NONE_PRIVATE_CANDIDATE"})
assert not a["errors"] and not b["errors"] and not c,(a,b,c)
# Standalone delivery wrapper: canonical issue rendered without manual design overrides.
# Preserve photographs unchanged; the HTML contains all full primary articles and all COR07 notes.
soup=BeautifulSoup((root/"index.html").read_text(encoding="utf-8"),"html.parser")
soup.find("link",rel="stylesheet").replace_with(soup.new_tag("style"))
soup.style.string=(root/"estilo.css").read_text(encoding="utf-8")
soup.find("script",src="agenda.js").decompose()
soup.select_one(".edition").append(BeautifulSoup("<br>PRÉVIA PRIVADA","html.parser"))
main=soup.find("main"); sec=soup.new_tag("section",id="leitura-integral");sec["class"]="edition-body";sec.append(BeautifulSoup('<header class="sectionhead"><h2>Leitura integral</h2><span class="section-label">MATÉRIAS E DESTAQUES</span></header>',"html.parser"))
anchors={}
for r in meta["features"]+meta["highlights"]:
    sid=r["id"]; rel=("materias/"+sid+"/" if sid in primary else "materias/destaque-"+sid+"/")
    anchors[rel]="leitura-"+sid
    doc=BeautifulSoup((root/rel/"index.html").read_text(encoding="utf-8"),"html.parser")
    content=doc.find("main")
    content.name="div";content["id"]="leitura-"+sid
    # prevent nesting main and wrap; keep all canonical article text and service
    content["class"]=["edition-body"]
    for a in content.find_all("a",href=True):
        href=a["href"]
        if href in ("../../","../../#destaques"):a["href"]="#destaques" if "#destaques" in href else "#principal"
        elif href.startswith("../../materias/"):a["href"]=href[6:]
    for img in content.find_all("img",src=True):
        img["src"]=img["src"].removeprefix("../../")
    sec.append(content)
main.append(sec)
for tag in soup.find_all("a",href=True):
    href=tag["href"].removeprefix("./")
    if href in anchors:tag["href"]="#"+anchors[href]
    elif href=="":tag["href"]="#principal"
for tag in soup.find_all("img",src=True):
    rel=tag["src"];asset=root/rel
    if not asset.is_file():raise ValueError("offline image missing "+rel)
    tag["src"]="data:"+mimetypes.guess_type(str(asset))[0]+";base64,"+base64.b64encode(asset.read_bytes()).decode()
# Keep full photo credit and bytes; document title/notice marks it as private, not a live edition.
js=soup.new_tag("script");js.string=(root/"agenda.js").read_text(encoding="utf-8");soup.body.append(js)
target=out/"ENTRESSALA-Vozes-que-iluminam-dezembro.html";target.write_text(str(soup),encoding="utf-8")
dump(out/"delivery.json",{"edition":ident,"title":meta["title"],"private_only":True,"canonical_template":VERSION,"standalone_sha256":sha(target),"photo_count":b["photo_count"],"editorial_items":b["denominator"],"agenda_rows":len(meta["agenda"]),"cinema":len(meta["cinema"]),"sports":len(meta["sports"]),"radar":len(meta["radar"]),"fresh_reports":4,"new_photo_subjects":["coral-janelas","poema"],"carryover":"Other current upcoming events and their documented photos carry forward from the preceding day's edition, with new editorial focus."})
