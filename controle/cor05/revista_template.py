"""ENTRESSALA COR10 · modelo deterministico da revista, direcao de arte de verao (2026/27).
Entram somente dados editoriais verificados. Nao busca, nao publica, nao envia, nao aprova.
Uso em copia de trabalho: python revista_template.py --root edicoes/D --render
Folha de estilo, script e fontes (licenca SIL OFL 1.1) ficam em arte/.
"""
import argparse
import html
import json
import re
from pathlib import Path
from revista_rights import attribution
from urllib.parse import urlsplit

VERSION="entressala-editorial-template-v1"
SUMMER_VERSION="entressala-editorial-template-v1.1-verao"
DESIGN="claude-macia-1"
ARTE=Path(__file__).resolve().parent/"arte"
FONTES=("macia.woff2","macia-italico.woff2","redonda.woff2","LICENCA-fraunces.txt","LICENCA-nunito.txt")
MESES=("","jan","fev","mar","abr","mai","jun","jul","ago","set","out","nov","dez")
PHOTOS=("photo","authorized_photo","authentic_artwork")

def esc(s):
    return html.escape(str(s if s is not None else ""),quote=True)

def need(s,label):
    if not isinstance(s,str) or not s.strip(): raise ValueError("missing "+label)
    return s

def https(s):
    s=need(s,"source link")
    p=urlsplit(s)
    if p.scheme!="https" or not p.hostname or p.username or p.password or re.search(r"\s",s): raise ValueError("invalid HTTPS source")
    return s

def local_asset(s):
    if not isinstance(s,str) or not re.fullmatch(r"assets/[A-Za-z0-9_.-]+\.(?:jpg|jpeg|png|webp)",s,re.I) or ".." in s: raise ValueError("invalid local asset")
    return s

def idof(row):
    s=row.get("id")
    if not isinstance(s,str) or not re.fullmatch(r"[A-Za-z0-9_-]+",s):raise ValueError("invalid unit id")
    return s

def article_path(row,highlight=False):
    if highlight:return "materias/destaque-"+idof(row)+"/"
    s=row.get("relativeUrl","").removeprefix("./").removesuffix("index.html")
    if not re.fullmatch(r"materias/[A-Za-z0-9_-]+/",s):raise ValueError("missing or invalid primary permalink")
    return s

def title(row):
    return need(row.get("headline") or row.get("title"),"headline")

def summer(meta):
    return ("2026-12-19" <= meta.get("date","") <= "2027-03-20" and
            any(r.get("verao") is True for k in ("features","news","highlights","agenda","routes","sports","cinema","radar") for r in meta.get(k,[])))

def version_for(meta):
    return SUMMER_VERSION if summer(meta) else VERSION

def dia(iso):
    """2027-01-16 vira 16/1. Texto livre passa como veio."""
    m=re.fullmatch(r"20\d{2}-(\d{2})-(\d{2})",iso or "")
    return str(int(m[2]))+"/"+str(int(m[1])) if m else (iso or "")

def fonte(row,rotulo="Serviço e fonte"):
    return '<a class="fonte" href="'+esc(https(row.get("source")))+'">'+esc(row.get("sourceLabel") or rotulo)+' ↗</a>'

def filhos(row):
    return '<br><span class="filhos">Bom com filhos</span>' if row.get("familia") is True else ''

def mast(meta,up=""):
    day=need(meta.get("date"),"edition date")
    if not re.fullmatch(r"20\d{2}-\d{2}-\d{2}",day):raise ValueError("invalid edition date")
    data=str(int(day[8:]))+" de "+("janeiro","fevereiro","março","abril","maio","junho","julho","agosto","setembro","outubro","novembro","dezembro")[int(day[5:7])-1]+" de "+day[:4]
    return '<header class="mast"><div class="wrap"><a class="logo" href="'+(up or "./")+'">Entressala<em>.</em></a><div class="edition"><b>'+data+'</b> · '+esc(meta.get("praca") or "São Paulo, Campinas e Indaiatuba")+'</div></div></header>'

def footer():
    return '<footer class="foot"><div class="wrap"><strong>Entressala.</strong><span>Curadoria independente. Horários, preços e lotação mudam. Confirme na fonte antes de sair.</span><a href="https://www.instagram.com/entressala_/">Siga @entressala_</a><small>Fotos de divulgação dos eventos e de arquivo do Wikimedia Commons, recortadas para a página, com crédito e licença em cada legenda. Os cartazes foram desenhados para esta revista e não são material oficial dos artistas.</small></div></footer>'

def document(meta,caption,body,up=""):
    robo='' if meta.get("status")=="PUBLISHED" else '<meta name="robots" content="noindex">'
    return '<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="entressala-template" content="'+version_for(meta)+'"><meta name="entressala-arte" content="'+DESIGN+'">'+robo+'<meta name="theme-color" content="#5a2540"><title>'+esc(caption)+' | ENTRESSALA</title><link rel="stylesheet" href="'+up+'estilo.css"></head><body><a class="skip" href="#principal">Ir ao conteúdo</a>'+mast(meta,up)+body+footer()+'</body></html>\n'

def photo(row,u,up="",cover=False,lazy=True):
    if u.get("kind") not in PHOTOS:
        if cover:raise ValueError("cover photo required")
        return '<div class="typecard" aria-hidden="true">'+esc(title(row))+'</div>'
    credit,origin=attribution(u)
    context=need(u.get("context"),"photo context")
    return '<figure><img '+('data-entressala-cover ' if cover else 'loading="lazy" ' if lazy else '')+'src="'+up+esc(local_asset(u["final_file"]))+'" alt="'+esc(need(u.get("depicts"),"photo alt"))+'"><figcaption>'+esc(context)+' Foto <a href="'+esc(https(origin))+'">'+esc(need(credit,"credit"))+'</a></figcaption></figure>'

def service(row):
    quando=" · ".join(esc(row.get(k)) for k in ("date","time") if row.get(k))
    onde=" · ".join(esc(row.get(k)) for k in ("venue","city") if row.get(k))
    return '<div class="service"><strong>'+quando+'</strong><br>'+onde+'<br>'+esc(need(row.get("service"),"service"))+'<br><a href="'+esc(https(row["source"]))+'">'+esc(row.get("sourceLabel") or "Fonte")+' ↗</a>'+(' &nbsp; <a href="'+esc(https(row["ticketUrl"]))+'">Ingressos ↗</a>' if row.get("ticketUrl") else '')+'</div>'

def card(row,u,layout,extra=""):
    ident=idof(row);link=esc(article_path(row))
    return '<article class="story '+layout+' '+extra+'" data-entressala-unit="'+ident+'" data-layout="'+layout+'">'+photo(row,u)+'<div class="copy"><span class="kicker">'+esc(row.get("category") or row.get("city"))+'</span><h2><a href="'+link+'">'+esc(title(row))+'</a></h2><p class="deck">'+esc(need(row.get("deck"),"deck"))+'</p>'+service(row)+'<a class="read" href="'+link+'">Ler a matéria ↗</a></div></article>'

def destaque(row,u):
    ident=idof(row)
    return '<article class="highlight" data-entressala-unit="'+ident+'" id="destaque-'+ident+'">'+photo(row,u)+'<div class="copy"><span class="kicker">'+esc(row.get("category") or row.get("city"))+'</span><h3>'+esc(need(row.get("title"),"highlight title"))+'</h3><p class="deck">'+esc(need(row.get("deck"),"deck"))+'</p>'+service(row)+'<a class="read" href="'+esc(article_path(row,True))+'">Abrir ficha ↗</a></div></article>'

def head(name,intro=""):
    return '<header class="sectionhead"><h2>'+esc(name)+'</h2>'+('<p>'+esc(intro)+'</p>' if intro else '')+'</header>'

def section(ident,name,intro,content,solto=""):
    """solto fica fora da coluna, para trilhos que deslizam de ponta a ponta."""
    return '<section id="'+ident+'"><div class="wrap">'+head(name,intro)+content+'</div>'+solto+'</section>'

def foto_extra(row,classe=""):
    """Foto de apoio fora do inventario principal. Exige arquivo local, texto alternativo, credito e origem."""
    f=row.get("foto")
    if not f:return '',''
    img='<img loading="lazy"'+(' class="'+classe+'"' if classe else '')+' src="'+esc(local_asset(f["file"]))+'" alt="'+esc(need(f.get("alt"),"photo alt"))+'">'
    return img,esc(need(f.get("legenda"),"photo context"))+' Foto <a href="'+esc(https(f["pagina"]))+'">'+esc(need(f.get("credito"),"photo credit"))+'</a>'

def bloco(meta,key):
    b=meta.get(key) or {}
    return b if isinstance(b,dict) else {"itens":b}

def hero(row,u):
    return '<article class="hero" data-entressala-unit="'+idof(row)+'" data-layout="hero">'+photo(row,u,cover=True)+'<div class="copy"><h1>'+esc(title(row))+'</h1><p class="deck">'+esc(need(row.get("deck"),"deck"))+'</p><a class="botao" href="'+esc(article_path(row))+'">Ler a matéria de capa</a></div></article>'

def linha(meta):
    b=bloco(meta,"linha")
    if not b.get("itens"):return ''
    return '<section class="linha" id="hora-a-hora"><div class="wrap"><h2>'+esc(b["titulo"])+'</h2></div><ol class="trilho" tabindex="0">'+''.join('<li'+(' class="forte"' if i.get("forte") else '')+'><time>'+esc(i["hora"])+'</time><strong>'+esc(i["nome"])+'</strong><span>'+esc(i.get("nota"))+'</span></li>' for i in b["itens"])+'</ol></section>'

def semana(meta):
    b=bloco(meta,"semana")
    if not b.get("dias"):return ''
    out=[]
    for d in b["dias"]:
        out.append('<article class="dia'+(' festa' if d.get("festa") else '')+'"><h3><b>'+esc(d["dia"])+'</b>'+esc(d["nome"])+'</h3><ul>'+''.join('<li><b>'+esc(i["nome"])+'</b>'+esc(i["nota"])+(' <a href="'+esc(https(i["source"]))+'">Fonte ↗</a>' if i.get("source") else '')+'</li>' for i in d["itens"])+'</ul></article>')
    return '<section id="semana"><div class="wrap">'+head("Sua semana",b.get("intro"))+'</div><div class="dias" tabindex="0">'+''.join(out)+'</div></section>'

def disputa(meta):
    b=bloco(meta,"disputa")
    if not b.get("itens"):return ''
    return '<section class="disputa" id="disputa"><div class="wrap"><span class="num" aria-hidden="true">'+esc(b["numero"])+'</span><div class="copyd"><h2>'+esc(b["titulo"])+'</h2><p class="deck">'+esc(b["texto"])+'</p></div><ol>'+''.join('<li><time>'+esc(i["hora"])+'</time><div><b>'+esc(i["nome"])+'</b><span>'+esc(i["nota"])+'</span></div></li>' for i in b["itens"])+'</ol></div></section>'

def regiao(meta):
    b=bloco(meta,"regiao")
    if not b.get("itens"):return ''
    out=[]
    for r in b.get("itens",[]):
        out.append('<article class="canhoto"><div class="data"><b>'+esc(r["selo"])+'</b>'+esc(r["mes"])+'</div><div class="corpo"><span class="cidade">'+esc(r["city"])+'</span><h3>'+esc(r["title"])+'</h3><p class="service">'+esc(r["service"])+'<br>'+fonte(r)+filhos(r)+'</p></div></article>')
    return section("regiao",b.get("titulo","Campinas, Indaiatuba e região"),b.get("intro"),'<div class="canhotos">'+''.join(out)+'</div>')

def palco(meta):
    b=bloco(meta,"palco")
    if not b.get("itens"):return ''
    out=''.join('<article class="peca"><h3>'+esc(r["title"])+'</h3>'+('<p class="elenco">'+esc(r["elenco"])+'</p>' if r.get("elenco") else '')+'<p class="service"><strong>'+esc(r["date"])+'</strong> · '+esc(r["venue"])+'<br>'+esc(r["service"])+' '+fonte(r,"Fonte")+filhos(r)+'</p></article>' for r in b.get("itens",[]))
    return section("palco",b.get("titulo","Palco"),b.get("intro"),'','<div class="arcos" tabindex="0">'+out+'</div>'+('<div class="wrap"><p class="nota">'+esc(b["nota"])+'</p></div>' if b.get("nota") else ''))

def cartaz(r,i):
    """Cartaz desenhado para esta revista, so com letra, cor e forma. Foto apenas quando ja existe no acervo."""
    arte=r.get("arte") or 1+i%8
    if arte not in range(1,9):raise ValueError("invalid poster art")
    nome=need(r.get("title"),"poster title")
    linhas=r.get("linhas") or nome.split()
    tam=min(84/(max(len(x) for x in linhas)*.56),33)
    img,cred=foto_extra(r)
    return '<a class="cartaz '+('com-foto' if img else 'c'+str(arte))+'" aria-label="'+esc(nome+", "+r["quando"]+", "+r["venue"]+". "+r["service"])+'" href="'+esc(https(r.get("source")))+'">'+img+'<span class="nome" style="font-size:'+format(tam,".1f")+'cqw">'+'<br>'.join(esc(x) for x in linhas)+'</span><span class="pe"><b>'+esc(r["quando"])+'</b>'+esc(r["venue"])+'<br>'+esc(r["service"])+('<br><small>Foto '+esc(r["foto"]["credito"])+'</small>' if img else '')+'</span></a>'

def musica(meta):
    b=bloco(meta,"musica")
    rows=[r for r in meta.get("radar",[]) if r.get("cartaz") is True]
    j=b.get("jazz") or {}
    if not rows and not j.get("itens"):return ''
    jazz='<div class="jazz"><h3>'+esc(j["titulo"])+'</h3><p>'+esc(j["texto"])+'</p><ul>'+''.join('<li><b>'+esc(i["dia"])+'</b><div>'+esc(i["nome"])+'<span>'+esc(i["nota"])+'</span></div></li>' for i in j["itens"])+'</ul><p>'+fonte(j)+'</p></div>' if j.get("itens") else ''
    return section("musica",b.get("titulo","Compre antes que acabe"),b.get("intro"),'','<div class="cartazes" data-component="radar" tabindex="0">'+''.join(cartaz(r,i) for i,r in enumerate(rows))+'</div><div class="wrap">'+jazz+'</div>')

def museus(meta):
    b=bloco(meta,"museus")
    if not b.get("itens"):return ''
    out=''.join('<article class="legenda"><h3>'+esc(r["title"])+'</h3><p class="prazo">'+esc(r["prazo"])+'</p><p>'+esc(r["texto"])+'</p><p class="service">'+esc(r["service"])+'<br>'+fonte(r)+filhos(r)+'</p></article>' for r in b.get("itens",[]))
    return section("museus",b.get("titulo","Na parede"),b.get("intro"),'<div class="parede">'+out+'</div>')

def esporte(meta):
    b=bloco(meta,"esporte")
    rows=[r for r in meta.get("sports",[]) if r.get("verao") is not True]
    if not rows:return ''
    return section("esporte",b.get("titulo","Arquibancada"),b.get("intro"),'<ol class="placar">'+''.join('<li><time>'+esc(dia(r.get("iso")) or r["date"])+'</time><div><b>'+esc(r["title"])+'</b><span>'+esc(" · ".join(x for x in (r.get("time"),r.get("venue"),r.get("city")) if x))+'</span><span>'+esc(r["service"])+' '+fonte(r,"Fonte")+'</span></div></li>' for r in rows)+'</ol>')

def cinema(meta):
    b=bloco(meta,"cinemaBloco")
    rows=[r for r in meta.get("cinema",[]) if r.get("verao") is not True]
    if not rows:return ''
    return section("cinema",b.get("titulo","Sala escura"),b.get("intro"),'<div class="sessoes">'+''.join('<article class="filme"><h3>'+esc(r["title"])+'</h3><p class="quando">'+esc(r["date"])+' · '+esc(r["venue"])+'</p><p>'+esc(r["service"])+' '+fonte(r,"Fonte")+filhos(r)+'</p></article>' for r in rows)+'</div>')

def verao(meta,rows,by):
    b=bloco(meta,"veraoBloco")
    fotos=''.join(card(r,by[r["id"]],"verao","") for i,r in enumerate(rows))
    lv=[]
    for i,r in enumerate(b.get("viradas",[])):
        img,cred=foto_extra(r,"bolha")
        lv.append('<li>'+(img or '<span class="bolha'+(' mar' if i%2 else '')+'" aria-hidden="true"></span>')+'<div><h3>'+esc(r["title"])+'</h3><p class="palco">'+esc(r["palco"])+'</p><p>'+esc(r["service"])+' '+fonte(r,"Fonte")+'</p>'+('<figcaption style="padding:4px 0 0">'+cred+'</figcaption>' if cred else '')+'</div></li>')
    viradas=''.join(lv)
    cal=[]
    for k in ("agenda","cinema","sports","radar"):
        cal+=[r for r in meta.get(k,[]) if r.get("verao") is True and r.get("calendario") is True]
    cal=sorted((completa(r) for r in cal),key=lambda r:(r["iso"],r["title"]))
    lm=[]
    for r in cal:
        img,cred=foto_extra(r)
        texto='<b>'+esc(r["title"])+'</b><span>'+esc(" · ".join(x for x in (r.get("time"),r.get("venue"),r.get("city")) if x))+'</span><span>'+esc(r["service"])+' '+fonte(r,"Fonte")+'</span>'
        quando=esc(r.get("selo") or dia(r["iso"]))
        lm.append('<li class="com-foto"><figure>'+img+'<figcaption>'+cred+'</figcaption></figure><div><span class="dataTexto">'+quando+'</span>'+texto+'</div></li>' if img else '<li><time class="quando">'+quando+'</time><div>'+texto+'</div></li>')
    mare=''.join(lm)
    cr=b.get("corridas") or {}
    corridas='<div class="corridas" id="corridas"><h2>'+esc(cr["titulo"])+'</h2><p>'+esc(cr["intro"])+'</p><ol>'+''.join('<li><time>'+esc(i["dia"])+'</time><div><b>'+esc(i["nome"])+'</b><span>'+esc(i["nota"])+' '+fonte(i,"Fonte")+'</span></div></li>' for i in cr["itens"])+'</ol></div>' if cr.get("itens") else ''
    mesas=[]
    for r in meta.get("routes",[]):
        if r.get("verao") is not True:continue
        if r.get("tipo") not in ("gastronomia","roteiro"):raise ValueError("invalid summer route")
        img,cred=foto_extra(r)
        mesas.append('<article class="mesa">'+('<figure>'+img+'<figcaption>'+cred+'</figcaption></figure>' if img else '')+'<h3>'+esc(need(r.get("title"),"route title"))+'</h3><span class="cidade">'+esc(need(r.get("city"),"route city"))+'</span><p>'+esc(need(r.get("body"),"route body"))+'</p>'+fonte(r)+'</article>')
    out='<section id="verao"><div class="abertura"><div class="wrap"><span class="marca">ENTRESSALA. Verão</span><h2>'+esc(b.get("titulo") or "Verão")+'</h2><p>'+esc(b.get("intro"))+'</p></div></div><div class="wrap"><div class="feature-mosaic">'+fotos+'</div>'
    if viradas:out+=head(b.get("tituloViradas","A virada na areia"),b.get("introViradas"))+'<ul class="viradas">'+viradas+'</ul>'
    out+=corridas+'</div>'
    if mare:out+='<div class="calendario"><div class="wrap">'+head(b.get("tituloCalendario","De janeiro a abril"),b.get("introCalendario"))+'<ol class="mare">'+mare+'</ol></div></div>'
    if mesas:out+='<div class="wrap">'+head(b.get("tituloMesas","Depois da praia, a mesa"),b.get("introMesas"))+'<div class="mesas">'+''.join(mesas)+'</div></div>'
    return out+'</section>'

def select(ident,label,values):
    vistos=list(dict.fromkeys(x for x in values if x))
    return '<label>'+label+'<select id="'+ident+'"><option value="">Tudo</option>'+''.join('<option>'+esc(x)+'</option>' for x in vistos)+'</select></label>'

def completa(r):
    """Pautas antigas nao trazem iso, onde e period. Deriva o minimo sem inventar data."""
    m=re.search(r"(\d{2})/(\d{2})/(20\d{2})",str(r.get("date") or ""))
    iso=r.get("iso") or (m[3]+"-"+m[2]+"-"+m[1] if m else "")
    return {**r,"iso":iso,"selo":r.get("selo") or (dia(iso) if iso else str(r.get("date") or "")),"onde":r.get("onde") or r.get("city") or "","period":r.get("period") or r.get("date") or "Consultar fonte"}

def agenda(meta):
    rows=sorted((completa(r) for r in meta.get("agenda",[])),key=lambda r:(r.get("fim") is True,r["iso"],r["title"]))
    if not rows:raise ValueError("agenda cannot be empty")
    ordem=meta.get("lugares") or sorted({r["onde"] for r in rows})
    filt='<div class="filter"><label>O que você procura<input id="agenda-search" type="search" placeholder="Rock, teatro, Campinas, grátis"></label>'+select("agenda-city","Onde",[x for x in ordem if any(r["onde"]==x for r in rows)])+select("agenda-period","Quando",[r["period"] for r in rows])+'</div><p class="contagem" aria-live="polite"><span id="agenda-total">'+str(len(rows))+' programas</span><button type="button" id="agenda-limpar">Limpar filtros</button></p>'
    out=[]
    for r in rows:
        busca=" ".join(str(r.get(k) or "") for k in ("title","tema","city","onde","venue","service","date"))
        out.append('<article class="agenda-row'+(' praia' if r.get("verao") else '')+'" data-city="'+esc(r["onde"])+'" data-period="'+esc(r["period"])+'" data-search="'+esc(busca)+'"><time>'+esc(r.get("selo") or dia(r["iso"]))+'</time><div><h3><a href="'+esc(https(r["source"]))+'">'+esc(need(r.get("title"),"agenda title"))+'</a></h3><p>'+esc(" · ".join(x for x in (r.get("time"),r.get("venue"),r.get("city")) if x))+'</p></div></article>')
    return section("agenda","Tudo em uma lista","Do primeiro ao último programa desta edição, em ordem de data. Toque no nome para abrir a fonte.",filt+'<div class="agenda-grade">'+''.join(out)+'</div><button type="button" class="mais" id="agenda-mais" hidden>Mostrar tudo</button>')

def inventory(meta,packet,visual):
    main=meta.get("features",[])+meta.get("news",[])
    highlights=meta.get("highlights",[])
    if len(main)<4:raise ValueError("at least four primary stories including cover")
    if len(highlights)<2:raise ValueError("at least two distinct highlights for the editorial mosaic")
    allrows=main+highlights
    ids=[idof(r) for r in allrows]
    units=packet["units"]+visual["highlights"]
    by={u["id"]:u for u in units}
    if len(ids)!=len(set(ids)) or len(by)!=len(units) or set(by)!=set(ids):raise ValueError("template inventory mismatch")
    cover=next((r for r in main if r["id"]==packet["cover_id"]),None)
    if cover is None:raise ValueError("cover missing")
    main=[cover]+[r for r in main if r["id"]!=cover["id"]]
    return main,highlights,by

def index_html(meta,packet,visual):
    main,highlights,by=inventory(meta,packet,visual)
    cover=main[0];ativo=summer(meta)
    cidade=[r for r in main[1:] if not(ativo and r.get("verao") is True)]
    praia=[r for r in main[1:] if ativo and r.get("verao") is True]
    tons=("","cor","","cor vinho")
    b=bloco(meta,"materiasBloco");d=bloco(meta,"destaquesBloco")
    partes=[("hora-a-hora","",linha(meta)),("semana","Semana",semana(meta)),
     ("materias","Matérias",section("materias",b.get("titulo","Em primeiro plano"),b.get("intro"),'<div class="feature-mosaic" data-component="primary-mosaic">'+''.join(card(r,by[r["id"]],"feature",tons[i%4]) for i,r in enumerate(cidade))+'</div>')),
     ("disputa","",disputa(meta)),("regiao","Campinas e Indaiatuba",regiao(meta)),("palco","Palco",palco(meta)),("musica","Shows",musica(meta)),("museus","Museus",museus(meta)),
     ("destaques","De graça",section("destaques",d.get("titulo","Vale a saída"),d.get("intro"),'<div class="highlight-mosaic" data-component="highlight-mosaic">'+''.join(destaque(r,by[r["id"]]) for r in highlights)+'</div>')),
     ("esporte","Esporte",esporte(meta)),("cinema","Cinema",cinema(meta)),("verao","",verao(meta,praia,by) if ativo else ''),("agenda","Lista completa",agenda(meta))]
    nav='<nav class="nav" aria-label="Seções"><div class="wrap">'+('<a class="verao-link" href="#verao">Verão</a>' if ativo else '')+''.join('<a href="#'+i+'">'+n+'</a>' for i,n,c in partes if n and c)+'</div></nav>'
    body=nav+'<main id="principal">'+hero(cover,by[cover["id"]])+''.join(c for _,_,c in partes)+'</main><script src="agenda.js"></script>'
    return document(meta,meta["title"],body)

def article_html(meta,row,main,by,index):
    ident=idof(row);u=by[ident];up="../../"
    praia=summer(meta) and row.get("verao") is True
    paragraphs=row.get("body")
    if not isinstance(paragraphs,list) or not paragraphs or any(not isinstance(x,str) or not x.strip() for x in paragraphs):raise ValueError("primary article body required "+ident)
    body='<main id="principal" class="wrap"><a class="article-back" href="../../">← Voltar à revista</a><header class="article-head'+(' verao' if praia else '')+'"><span class="kicker">'+esc(row.get("category") or row.get("city"))+'</span><h1>'+esc(title(row))+'</h1><p class="deck">'+esc(row["deck"])+'</p></header><div class="article-foto">'+photo(row,u,up,lazy=False)+'</div>'
    body+='<div class="article-feature"><div class="article-text">'+''.join('<p>'+esc(x)+'</p>' for x in paragraphs)+'</div><aside class="article-side">'+service(row).replace('<div class="service">','<div class="service"><b>Para ir</b>',1)
    pos=next(i for i,r in enumerate(main) if r["id"]==ident)
    related=[r for r in main[pos+1:]+main[:pos] if (r.get("verao") is True)==(row.get("verao") is True)][:2] or [r for r in main if r["id"]!=ident][:2]
    body+='<h2>Leia também</h2><div class="related-mosaic">'+''.join('<article class="related-card">'+photo(r,by[r["id"]],up)+'<a class="t" href="'+up+esc(article_path(r))+'">'+esc(title(r))+'</a></article>' for r in related)+'</div></aside></div>'
    refs=list(dict.fromkeys([row["source"]]+list(row.get("references",[]))))
    body+='<div class="sources"><b>Fontes consultadas</b>'+''.join('<a href="'+esc(https(x))+'">'+esc(x)+'</a>' for x in refs)+'</div></main>'
    return document(meta,title(row),body,up)

def email_html(meta,packet,visual):
    main,highlights,by=inventory(meta,packet,visual)
    ids=visual["email_units"]
    if not isinstance(ids,dict) or packet["cover_id"] not in ids or len(ids)<3:raise ValueError("email cover plus two distinct photos")
    rows=[r for r in main+highlights if r["id"] in ids]
    if len(rows)!=len(ids):raise ValueError("email inventory")
    site="https://primeira-fila-revista.pages.dev/edicoes/"+meta["date"]+"/"
    main_ids={r["id"] for r in main}
    S="Georgia,'Times New Roman',serif";A="'Trebuchet MS',Verdana,Arial,sans-serif"
    m=bloco(meta,"email")
    def link(r):return site+article_path(r,r["id"] not in main_ids)
    def foto(r,raio,cor="#7b5a62"):
        u=by[r["id"]]
        if u.get("kind") not in PHOTOS:raise ValueError("email image missing")
        return '<a href="'+esc(link(r))+'"><img src="'+site+esc(local_asset(u["final_file"]))+'" alt="'+esc(u["depicts"])+'" width="560" style="display:block;width:100%;height:auto;border:0;border-radius:'+raio+'"></a><p style="font:12px/1.5 '+A+';color:'+cor+';margin:0;padding:9px 10px 0">'+esc(u["context"])+' Foto '+esc(attribution(u)[0])+'</p>'
    def botao(url,texto,fundo,tinta):return '<a href="'+esc(url)+'" style="display:inline-block;background:'+fundo+';color:'+tinta+';font:bold 17px/1.1 '+A+';padding:17px 28px;text-decoration:none;border-radius:40px">'+esc(texto)+'</a>'
    def lista(items,cor,fundo):
        return ''.join('<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin:0 0 10px;background:'+fundo+';border-radius:28px"><tr><td width="84" align="center" valign="top" style="padding:15px 0 15px 12px;font:20px/1.25 '+S+';color:'+cor+'">'+esc(i["quando"])+'</td><td valign="top" style="padding:14px 20px 15px 12px;font:16px/1.45 '+A+'"><b>'+esc(i["nome"])+'</b><br>'+esc(i["nota"])+'</td></tr></table>' for i in items)
    def titulo(texto,cor,tam=38):return '<h2 style="font:normal '+str(tam)+'px/1.04 '+S+';letter-spacing:-1px;color:'+cor+';margin:0 0 14px">'+esc(texto)+'</h2>'
    def bloco_tr(conteudo,fundo,melt,unidade=""):
        return '<tr><td'+(' data-entressala-email-unit="'+unidade+'"' if unidade else '')+' style="background:'+fundo+';background:linear-gradient(180deg,'+melt+');padding:34px 24px">'+conteudo+'</td></tr>'
    def materia(r,raio,cor,fundo,melt):
        return bloco_tr(foto(r,raio)+'<div style="padding:16px 6px 0"><h2 style="font:normal 36px/1.05 '+S+';letter-spacing:-1px;margin:0 0 10px"><a href="'+esc(link(r))+'" style="color:'+cor+';text-decoration:none">'+esc(title(r))+'</a></h2><p style="font:18px/1.55 '+A+';margin:0 0 10px">'+esc(r["deck"])+'</p><p style="font:15px/1.5 '+A+';margin:0 0 12px"><b>'+esc(" · ".join(x for x in (r.get("date"),r.get("time")) if x))+'</b><br>'+esc(" · ".join(x for x in (r.get("venue"),r.get("city")) if x))+'</p><a href="'+esc(link(r))+'" style="font:bold 16px '+A+';color:'+cor+'">Ler a matéria</a></div>',fundo,melt,idof(r))
    out='<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light"><title>ENTRESSALA | '+esc(meta["title"])+'</title></head><body style="margin:0;background:#ffeed6;color:#4a2b35;font-family:'+A+'"><div style="display:none;max-height:0;overflow:hidden">'+esc(m.get("previa"))+'</div><table role="presentation" width="100%" cellspacing="0" cellpadding="0"><tr><td align="center"><table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:640px;background:#ffeed6">'
    capa=rows[0]
    out+='<tr><td data-entressala-email-unit="'+idof(capa)+'" style="background:#7a2f4a;background:linear-gradient(180deg,#5a2540 0,#7a2f4a 18%,#a63f57 52%,#e27d6b 80%,#ffb98f 94%,#ffeed6 100%);color:#fff6ea;padding:26px 24px 54px"><a href="'+site+'" style="font:52px/1 '+S+';letter-spacing:-3px;color:#fff3e4;text-decoration:none">Entressala<span style="color:#ffc79b">.</span></a><div style="font:15px/1.4 '+A+';margin:8px 0 22px">'+esc(m.get("data"))+'</div>'+foto(capa,"160px 160px 34px 34px","#ffe9d8")+'<h1 style="font:normal 50px/1 '+S+';letter-spacing:-2px;color:#fff6ea;margin:20px 0 14px">'+esc(title(capa))+'</h1><p style="font:19px/1.5 '+A+';margin:0 0 22px">'+esc(capa["deck"])+'</p>'+botao(site,"Abrir a revista","#fff6ea","#b43d56")+'</td></tr>'
    if m.get("semana"):out+=bloco_tr(titulo("Sua semana","#4a2b35")+lista(m["semana"],"#c4566d","#fffaf0"),"#ffeebf","#ffeed6 0,#ffeebf 22%,#ffeebf 78%,#ffeed6 100%")
    cidade=[r for r in rows[1:] if r.get("verao") is not True];praia=[r for r in rows[1:] if r.get("verao") is True]
    formas=("40px 110px 40px 110px","150px 40px 40px 40px","40px 40px 150px 40px")
    for i,r in enumerate(cidade):out+=materia(r,formas[i%3],"#a93450","#fff7ec","#ffeed6 0,#fff7ec 25%,#fff7ec 75%,#ffeed6 100%")
    if m.get("ingressos"):out+=bloco_tr(titulo("Compre antes que acabe","#5a2a63")+lista(m["ingressos"],"#8a4a86","#fbf5ff"),"#e9dcf2","#ffeed6 0,#e9dcf2 22%,#e9dcf2 78%,#ffeed6 100%")
    if summer(meta):
        out+=bloco_tr('<a href="'+site+'#verao" style="font:62px/.95 '+S+';letter-spacing:-3px;color:#ef7b58;text-decoration:none">Caderno Verão</a><p style="font:18px/1.55 '+A+';color:#17424c;margin:14px 0 0">'+esc(bloco(meta,"veraoBloco").get("intro"))+'</p>',"#cdeaf0","#ffeed6 0,#cdeaf0 40%,#cdeaf0 100%")
        for i,r in enumerate(praia):out+=materia(r,formas[(i+1)%3],"#127483","#cdeaf0" if i==0 else "#fff3dc","#cdeaf0 0,#fff3dc 100%" if i==0 else "#fff3dc 0,#fff3dc 100%")
        if m.get("praia"):out+=bloco_tr(lista(m["praia"],"#17606f","#eef9f8")+'<p style="margin:18px 0 0;text-align:center">'+botao(site+"#verao","Abrir o caderno Verão","#17606f","#fff6ea")+'</p>',"#a9dcdf","#fff3dc 0,#a9dcdf 24%,#a9dcdf 76%,#ffeed6 100%")
    out+='<tr><td style="background:#7a2f4a;background:linear-gradient(180deg,#ffeed6 0,#f3a083 14%,#a63f57 42%,#5a2540 100%);color:#fff3e4;padding:86px 28px 34px;font:15px/1.6 '+A+'"><a href="'+site+'#agenda" style="color:#ffd9ac;font-weight:bold">Ver a lista completa da edição</a><br>Horários, preços e lotação mudam. Confirme na fonte antes de sair.<br>Fotos de divulgação dos eventos e de arquivo do Wikimedia Commons, com crédito nas legendas.<br><a href="https://www.instagram.com/entressala_/" style="color:#fff3e4">Siga @entressala_</a></td></tr></table></td></tr></table></body></html>\n'
    return out

def render_files(meta,packet,visual):
    main,highlights,by=inventory(meta,packet,visual)
    if packet.get("index")!="index.html" or meta.get("id",meta.get("editionId"))!=packet.get("id") or "EC-"+meta.get("date","")!=packet.get("id"):raise ValueError("edition identity")
    out={"index.html":index_html(meta,packet,visual),"estilo.css":(ARTE/"estilo.css").read_text(encoding="utf-8"),"agenda.js":(ARTE/"agenda.js").read_text(encoding="utf-8"),"email-preview.html":email_html(meta,packet,visual)}
    for f in FONTES:out["fontes/"+f]=(ARTE/"fontes"/f).read_bytes()
    for i,r in enumerate(main):
        out[article_path(r)+"index.html"]=article_html(meta,r,main,by,i)
    return out

def em_bytes(conteudo):
    return conteudo if isinstance(conteudo,bytes) else conteudo.encode("utf-8")

def safe_path(root,rel):
    p=root/rel
    if not p.resolve().is_relative_to(root.resolve()) or p.is_symlink():raise ValueError("unsafe template path "+rel)
    return p

def check_template(root,meta,packet,require_review):
    root=Path(root).resolve()
    errors=[]
    def bad(code,field):errors.append({"code":"COR10_"+code,"field":str(field)})
    try:
        visual=json.loads(safe_path(root,"visual_gate.json").read_text(encoding="utf-8"))
        if visual.get("template_version")!=VERSION:bad("VERSION","visual_gate.template_version")
        if visual.get("template_variant")!=(SUMMER_VERSION if summer(meta) else None):bad("VARIANT","visual_gate.template_variant")
        expected=render_files(meta,packet,visual)
        for rel,content in expected.items():
            p=safe_path(root,rel)
            if not p.is_file() or p.read_bytes()!=em_bytes(content):bad("TEMPLATE_BYTES",rel)
        if require_review:
            finding=visual.get("review",{}).get("findings",{}).get("template_fidelity")
            if not isinstance(finding,str) or len(finding.strip())<80:bad("FIDELITY_REVIEW","specific reference comparison required")
    except Exception as ex:bad("INPUT_INVALID",str(ex)[:200])
    return errors

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--root",required=True,type=Path)
    ap.add_argument("--render",action="store_true")
    a=ap.parse_args()
    root=a.root.resolve()
    p=json.loads((root/"editorial_gate.json").read_text(encoding="utf-8"))
    m=json.loads(safe_path(root,p["edition_manifest"]).read_text(encoding="utf-8"))
    v=json.loads((root/"visual_gate.json").read_text(encoding="utf-8"))
    if a.render:
        if p.get("review") or v.get("review"):raise SystemExit("Refuse to modify a reviewed package. Use an isolated unreviewed staging candidate.")
        files=render_files(m,p,v)
        for rel,body in files.items():
            path=safe_path(root,rel);path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(em_bytes(body))
        v["template_version"]=VERSION
        if summer(m):v["template_variant"]=SUMMER_VERSION
        else:v.pop("template_variant",None)
        (root/"visual_gate.json").write_text(json.dumps(v,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    errors=check_template(root,m,p,False)
    print(json.dumps({"template":version_for(m),"errors":errors,"verdict":"BLOCKED" if errors else "PASS_STRUCTURE_ONLY"},ensure_ascii=False,indent=2))
    return bool(errors)

if __name__=="__main__":raise SystemExit(main())
