"""ENTRESSALA COR10 — immutable, deterministic edition art direction.
Only verified editorial inputs; no acquisition, publication, dispatch or approval.
Run from a staging copy: python revista_template.py --root edicoes/D --render
"""
import argparse
import html
import json
import re
from pathlib import Path
from revista_rights import attribution
from urllib.parse import urlsplit

VERSION="entressala-editorial-template-v1"
STYLE="""/* ENTRESSALA COR10 — canonical magazine art direction. No edition-specific CSS. */
:root{--green:#073e2d;--dark:#05291f;--red:#a52b1d;--wine:#742116;--gold:#e8b84a;--cream:#fff4d8;--ink:#202b23;--line:#d6bf82;--serif:Georgia,'Times New Roman',serif;--sans:Arial,sans-serif}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:#eadcc0;color:var(--ink);font:16px/1.48 var(--serif)}a{color:inherit}a:focus-visible,input:focus-visible,select:focus-visible{outline:3px solid #c26c00;outline-offset:3px}img{display:block;max-width:100%;width:100%;height:auto;object-fit:contain}figure{margin:0;background:var(--dark);min-width:0}figcaption{background:#fff3d6;color:#312c20;padding:7px 11px;font:11px/1.45 var(--sans);overflow-wrap:anywhere;border-bottom:1px solid var(--line)}.wrap{width:min(1280px,calc(100% - 40px));margin:auto}.mast{background:linear-gradient(115deg,var(--red) 0%,var(--wine) 62%,var(--green) 62%);border-top:5px solid var(--gold);border-bottom:3px solid var(--gold);color:var(--cream)}.mast .wrap{padding:16px 0 12px}.brand{display:flex;align-items:end;justify-content:space-between;gap:10px}.logo{font:bold clamp(42px,8vw,108px)/.9 var(--serif);letter-spacing:-.075em;text-decoration:none}.logo em{color:var(--gold);font-style:normal}.edition{font:700 12px/1.4 var(--sans);text-align:right;text-transform:uppercase;letter-spacing:.08em}.strap{display:flex;justify-content:space-between;gap:12px;border-top:1px solid #e8b84a80;margin-top:11px;padding-top:7px;font:12px/1.4 var(--sans);color:#ffedb7}.nav{background:var(--green);color:var(--cream);border-bottom:2px solid var(--gold)}.nav .wrap{display:flex;flex-wrap:wrap;gap:12px 22px;padding:9px 0}.nav a{font:700 12px var(--sans);text-decoration:none}.edition-body{background:var(--cream);padding:14px 15px 28px;border-inline:1px solid var(--line)}.theme{font:700 12px var(--sans);text-transform:uppercase;letter-spacing:.13em;color:var(--wine);border-bottom:1px solid var(--line);padding:6px 0 9px;margin:0 0 12px}.hero{display:grid;grid-template-columns:minmax(0,8fr) minmax(0,5fr);background:var(--dark);color:var(--cream);border:1px solid var(--gold);border-bottom:6px solid var(--gold);align-items:stretch}.hero figure{align-self:center}.hero .copy{padding:clamp(18px,3.1vw,40px);background:linear-gradient(145deg,var(--green) 0%,var(--dark) 58%,var(--wine) 58%);display:flex;flex-direction:column;justify-content:center}.kicker,.read,.service,.section-label,.small,.filter{font-family:var(--sans)}.kicker{color:var(--wine);font-size:11px;font-weight:800;letter-spacing:.13em;text-transform:uppercase}.hero .kicker,.saturated .kicker{color:#ffdf81}.hero h1{font:bold italic clamp(36px,5.3vw,72px)/.99 var(--serif);letter-spacing:-.048em;margin:11px 0 16px;text-wrap:balance}.hero .deck{font-size:clamp(17px,1.8vw,23px);line-height:1.35;color:#ffedb7}.service{background:#f8e9c1;color:#302d20;border-left:4px solid var(--gold);padding:10px 12px;font-size:12px;line-height:1.48;margin:11px 0 0}.service b{display:block;color:var(--wine);font-size:12px}.service a{font-weight:700;display:inline-block;margin-top:5px}.hero .service{background:#fff4d8}.read{font-size:12px;font-weight:800;text-decoration:none;border-bottom:2px solid var(--gold);display:inline-block;margin-top:12px;padding:0 0 3px;width:fit-content}.hero-calls{display:grid;grid-template-columns:1fr 1fr;gap:7px;margin:8px 0 14px}.hero-calls a{background:var(--red);color:var(--cream);padding:11px 15px;font:bold 17px/1.22 var(--serif);text-decoration:none;border-bottom:3px solid var(--gold)}.hero-calls a:nth-child(2){background:var(--green)}.hero-calls small{display:block;color:#ffdf81;font:700 10px var(--sans);letter-spacing:.1em;margin-bottom:3px}.sectionhead{display:flex;align-items:center;justify-content:space-between;gap:12px;background:linear-gradient(105deg,var(--red) 0%,var(--wine) 73%,var(--green) 73%);color:var(--cream);border-block:2px solid var(--gold);padding:9px 15px;margin:22px 0 9px}.sectionhead h2{font:bold italic clamp(24px,3vw,40px)/1.04 var(--serif);letter-spacing:-.035em;margin:0}.section-label{font-size:11px;letter-spacing:.08em;text-align:right;color:#ffe2a0}.feature-mosaic{display:grid;grid-template-columns:minmax(0,7fr) minmax(0,5fr);gap:8px;align-items:start}.feature-mosaic>.feature-spotlight{grid-row:span 2}.story,.highlight{min-width:0;border:1px solid var(--line);background:#fff7e3}.story .copy,.highlight .copy{padding:14px}.story h2,.highlight h3{font:bold italic clamp(23px,2.9vw,39px)/1.05 var(--serif);letter-spacing:-.025em;margin:6px 0 9px;text-wrap:balance}.deck{margin:8px 0;font-size:17px;line-height:1.38}.feature-spotlight .copy{background:var(--green);color:var(--cream);padding:20px}.feature-spotlight .kicker{color:#ffdf81}.feature-spotlight h2{font-size:clamp(32px,4vw,52px)}.feature-split{display:grid;grid-template-columns:42% 58%;align-items:start}.feature-split .copy{padding:10px}.feature-split h2{font-size:clamp(21px,2.4vw,29px)}.feature-split .deck{font-size:15px}.feature-banner{border-top:4px solid var(--red)}.feature-banner .copy{border-bottom:3px solid var(--gold)}.feature-banner h2{font-size:clamp(24px,3vw,34px)}.feature-extended{margin-top:7px;display:grid;grid-template-columns:42% 58%}.ribbon{margin:12px 0;padding:13px 19px;background:var(--green);color:var(--cream);border:2px solid var(--gold);border-left:12px solid var(--red);font:bold italic 22px/1.25 var(--serif)}.ribbon span{color:var(--gold)}.highlight-mosaic{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:8px;align-items:start}.highlight{grid-column:span 4}.highlight.wide{grid-column:span 7}.highlight.side{grid-column:span 5}.highlight.thumbnail{display:grid;grid-template-columns:42% 58%;grid-column:span 6}.highlight.thumbnail .copy{padding:10px}.highlight.thumbnail h3{font-size:clamp(20px,2.3vw,28px)}.highlight .deck{font-size:15px}.highlight .service{font-size:12px}.saturated .copy{background:var(--green);color:var(--cream);border-bottom:3px solid var(--gold)}.saturated.red .copy{background:var(--wine)}.highlight.wide h3{font-size:clamp(29px,3.8vw,46px)}.typecard{padding:17px;background:var(--wine);color:var(--cream);border-bottom:4px solid var(--gold);font:bold italic 25px/1.15 var(--serif)}.typecard small{display:block;font:700 11px var(--sans);color:#ffe18b;margin-bottom:5px}.compact-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:7px}.agenda-row,.service-item,.route,.movie{padding:11px 12px;background:#fff8e6;border-top:3px solid var(--red);border-bottom:1px solid var(--line);min-width:0}.agenda-row:nth-child(3n+2),.service-item:nth-child(3n+2){border-top-color:var(--green)}.agenda-row h3,.service-item h3,.route h3,.movie h3{font:bold 18px/1.15 var(--serif);margin:4px 0 8px}.agenda-row p,.service-item p,.movie p{font:13px/1.45 var(--sans);margin:5px 0}.filter{display:flex;gap:9px;flex-wrap:wrap;padding:11px;background:#e8d6a4;margin:0 0 8px}.filter label{display:flex;flex:1 1 150px;flex-direction:column;min-width:0;gap:4px;font-size:12px;font-weight:700}.filter input,.filter select{width:100%;min-width:0;padding:9px;border:1px solid #937b47;background:#fffaf0;color:var(--ink);font:14px var(--sans)}[hidden]{display:none!important}.route{background:var(--green);color:var(--cream);border-color:var(--gold);padding:15px}.route h3{color:#ffdf81;font-size:23px}.route p{margin-bottom:4px}.foot{background:linear-gradient(110deg,var(--green) 0%,var(--green) 62%,var(--red) 62%);color:var(--cream);border-top:4px solid var(--gold);padding:18px 0}.foot .wrap{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px}.foot strong{font:700 24px var(--serif)}.foot a{color:#ffebae;font:700 15px var(--sans)}.mast.wrap{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:13px;color:var(--cream);width:min(1280px,calc(100% - 40px))}.mast.wrap .issue{font:700 11px var(--sans);text-align:right}.article{max-width:900px;margin:12px auto 24px;padding:18px;background:var(--cream);border:1px solid var(--line)}.article h1{font:bold italic clamp(32px,5vw,60px)/1.04 var(--serif);color:var(--wine);margin:9px 0}.article .tag,.article .back{font:700 12px var(--sans);color:var(--wine)}.article-back{display:block;font:700 12px var(--sans);margin:7px 0 10px;color:var(--wine)}.article-head{padding:18px 20px;background:linear-gradient(105deg,var(--wine),var(--red) 72%,var(--green) 72%);border-bottom:3px solid var(--gold);color:var(--cream)}.article-head .kicker{color:#ffdf81}.article-head h1{font:bold italic clamp(34px,6vw,72px)/1.02 var(--serif);letter-spacing:-.04em;margin:8px 0}.article-head .deck{color:#ffedb7;font-size:21px;max-width:820px}.article-feature{display:grid;grid-template-columns:minmax(0,7fr) minmax(0,5fr);gap:10px;margin:10px 0}.article-text{padding:13px 16px;background:#fff8e6}.article-text p{font-size:18px;line-height:1.62;margin:0 0 14px}.article-side{min-width:0}.article-side .service{margin-top:0}.article-side h2{background:var(--green);color:var(--cream);font:bold italic 23px var(--serif);padding:8px 12px;margin:12px 0 0;border-bottom:2px solid var(--gold)}.related-mosaic{display:grid;grid-template-columns:1fr 1fr;gap:6px}.related-mosaic .related-card{min-width:0;background:var(--wine);color:var(--cream);font:bold 15px/1.25 var(--serif);text-decoration:none;border-bottom:2px solid var(--gold)}.related-mosaic .related-card>a{display:block;color:var(--cream);text-decoration:none}.related-mosaic figcaption a{color:var(--ink)}.related-mosaic span{display:block;padding:8px}.sources{padding:10px;font:12px/1.5 var(--sans);overflow-wrap:anywhere}.sources a{display:block}.article-feature.layout-full{grid-template-columns:1fr}.article-feature.layout-full .article-side{display:grid;grid-template-columns:1fr 1fr;gap:10px}.article-feature.layout-reverse{grid-template-columns:minmax(0,5fr) minmax(0,7fr)}.article-feature.layout-reverse .article-side{grid-column:1;grid-row:1}.article-feature.layout-reverse .article-text{grid-column:2;grid-row:1}h1,h2,h3,p,a,figcaption{overflow-wrap:break-word}a:hover{text-decoration:underline}.skip{position:absolute;left:-10000px}.skip:focus{left:5px;top:5px;z-index:100;background:white;color:black;padding:10px}
@media(max-width:900px){.wrap{width:calc(100% - 24px)}.feature-mosaic{grid-template-columns:1fr 1fr}.feature-split,.highlight.thumbnail{display:block}.hero .copy{padding:18px}.hero h1{font-size:clamp(32px,4.5vw,54px)}.compact-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:680px){.wrap{width:calc(100% - 20px)}.edition-body{padding:8px 8px 18px}.mast .wrap{padding:11px 0 9px}.brand{align-items:center}.logo{font-size:clamp(34px,9vw,59px)}.edition{font-size:9px;letter-spacing:0}.strap{font-size:10px;gap:6px}.strap span:last-child{display:none}.nav .wrap{gap:8px 13px}.nav a{font-size:11px}.hero{grid-template-columns:1fr}.hero .copy{padding:15px}.hero h1{font-size:37px;margin:8px 0 11px}.hero .deck{font-size:17px}.hero figure{order:-1}.hero-calls a{font-size:15px;padding:9px}.theme{font-size:10px;padding:5px 0}.feature-mosaic,.highlight-mosaic,.compact-grid{grid-template-columns:1fr;gap:7px}.feature-mosaic>.feature-spotlight{grid-row:auto}.feature-split,.feature-extended,.highlight.thumbnail{display:grid;grid-template-columns:minmax(0,40fr) minmax(0,60fr)}.feature-split figcaption,.feature-extended figcaption,.highlight.thumbnail figcaption{font-size:10px;padding:5px}.feature-split .copy,.feature-extended .copy,.highlight.thumbnail .copy{padding:8px}.feature-split h2,.feature-extended h2,.highlight.thumbnail h3{font-size:22px}.feature-spotlight h2{font-size:34px}.highlight,.highlight.wide,.highlight.side,.highlight.thumbnail{grid-column:1}.highlight.wide h3{font-size:31px}.sectionhead{padding:8px 10px;margin-top:16px}.section-label{font-size:9px}.sectionhead h2{font-size:27px}.ribbon{padding:10px 13px;font-size:18px}.article-head{padding:14px}.article-head h1{font-size:37px}.article-head .deck{font-size:18px}.article-feature,.article-feature.layout-full,.article-feature.layout-reverse{display:flex;flex-direction:column}.article-feature.layout-full .article-side{display:block}.article-text{padding:11px}.article-text p{font-size:17px}.foot .wrap{align-items:start}.foot a{font-size:13px}.related-mosaic figcaption{font-size:10px}}
@media(max-width:360px){.hero h1{font-size:32px}.feature-split,.feature-extended,.highlight.thumbnail{display:block}}
"""
AGENDA_JS="""'use strict';
const q=document.getElementById('agenda-search'),c=document.getElementById('agenda-city'),p=document.getElementById('agenda-period');
const norm=s=>(s||'').normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').toLowerCase().trim();
function filterAgenda(){document.querySelectorAll('.agenda-row').forEach(el=>{el.hidden=!norm(el.dataset.search).includes(norm(q.value))||(c.value!==''&&el.dataset.city!==c.value)||(p.value!==''&&el.dataset.period!==p.value)});}
if(q&&c&&p){q.addEventListener('input',filterAgenda);c.addEventListener('change',filterAgenda);p.addEventListener('change',filterAgenda);filterAgenda();}
"""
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

SUMMER_VERSION = "entressala-editorial-template-v1.1-verao"
SUMMER_JS = """
function revealSummerEvent(){
 const id=location.hash.slice(1);
 if(!id.startsWith('verao-agenda-'))return;
 const target=document.getElementById(id);
 if(target && target.hidden && q && c && p){q.value=c.value=p.value='';filterAgenda();target.scrollIntoView();}
}
window.addEventListener('hashchange',revealSummerEvent);
document.addEventListener('click',e=>{const a=e.target.closest('a');if(a&&a.hash===location.hash)revealSummerEvent();});
revealSummerEvent();
"""
SUMMER_STYLE = """
/* Atlântico gaúcho: oceano, lagoa, areia e sol. */
#verao,.verao{--green:#00645f;--dark:#073957;--wine:#154862;--red:#075886;--cream:#fff8e9;--gold:#ffbb67;--line:#91c7c7;--ink:#10394b}
#verao{background:#f9f2df;border-bottom:5px solid #00958e;color:var(--ink);margin:16px 0 26px;overflow-wrap:anywhere}
#verao header{background:#073957;border-top:7px solid #14b9b0;color:#fff8e9;padding:clamp(14px,3vw,32px);display:flex;align-items:baseline;justify-content:space-between;gap:8px 20px;flex-wrap:wrap}
#verao h2{margin:0;font:bold italic clamp(28px,5vw,58px)/1.09 var(--serif);letter-spacing:-.045em}
#verao header span{font:700 12px/1.4 var(--sans);color:#ffce90;letter-spacing:.08em}
#verao h3{margin:0;padding:14px 16px 6px;font:bold italic 26px/1.1 var(--serif);color:#07526c}
.verao-lista{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,290px),1fr));gap:1px;background:#b4d5ce}
.verao-lista>a,.verao-lista>article{min-width:0;background:#fffaf0;padding:14px 16px;display:block;text-decoration:none}
.verao-lista a:hover{text-decoration:underline}
.verao-lista strong{display:block;font:bold 20px/1.2 var(--serif);margin:3px 0}
.verao-lista small,.verao-lista p,.verao-lista article a{font:14px/1.5 var(--sans);margin:4px 0;color:#124c53}
.verao-lista small,.verao-lista article a{font-weight:700}
.nav .verao-link{color:#ffce90;border-bottom:2px solid #14b9b0}
.hero.verao .copy,.article-head.verao{background:linear-gradient(152deg,#00645f,#073957 75%)}
.verao .service{background:#fff8e9;border-color:#00a69d}
"""

def summer(meta):
    return ("2026-12-19" <= meta.get("date","") <= "2027-03-20" and
            any(r.get("verao") is True for k in ("features","news","highlights","agenda","routes","sports","cinema","radar") for r in meta.get(k,[])))

def version_for(meta):
    return SUMMER_VERSION if summer(meta) else VERSION

def summer_section(meta,main,highlights):
    # Link to existing reporting once. Never duplicate photo inventory or event facts.
    parts=[]
    def group(label,items):
        if items:
            parts.append('<h3>'+label+'</h3><div class="verao-lista">'+''.join(items)+'</div>')
    stories=[]
    for rows,hl in ((main,False),(highlights,True)):
        for r in rows:
            if r.get("verao") is True:
                stories.append('<a href="'+esc(article_path(r,hl))+'"><small>'+esc(r.get("city") or r.get("category"))+'</small><strong>'+esc(r["title"] if hl else title(r))+' ↗</strong></a>')
    group("Em destaque",stories)
    group("Na agenda",['<a href="#verao-'+k+'-'+str(i)+'"><small>'+esc(" · ".join(str(x) for x in [r.get("city"),r.get("date")] if x))+'</small><strong>'+esc(r["title"])+' ↓</strong></a>' for k in ("agenda","cinema","sports","radar") for i,r in enumerate(meta.get(k,[])) if r.get("verao") is True])
    for kind,name in (("gastronomia","Guia gastronômico"),("roteiro","Experiências e passeios")):
        items=[]
        for r in meta.get("routes",[]):
            if r.get("verao") is not True:continue
            if r.get("tipo") not in ("gastronomia","roteiro"):raise ValueError("invalid summer route")
            if r["tipo"]!=kind:continue
            items.append('<article><small>'+esc(need(r.get("city"),"route city"))+'</small><strong>'+esc(need(r.get("title"),"route title"))+'</strong><p>'+esc(need(r.get("body"),"route body"))+'</p><a href="'+esc(https(r.get("source")))+'">Consultar a fonte ↗</a></article>')
        group(name,items)
    return '<section id="verao"><header><h2>ENTRESSALA. Verão</h2><span>LITORAL NORTE GAÚCHO · 2026/27</span></header>'+''.join(parts)+'</section>'

def summer_row(row,key,i,active):
    markup=compact(row,key=="agenda")
    if active and row.get("verao") is True:
        return markup.replace("<article ", '<article id="verao-'+key+'-'+str(i)+'" ',1)
    return markup

def mast(meta,up=""):
    day=need(meta.get("date"),"edition date")
    if not re.fullmatch(r"20\d{2}-\d{2}-\d{2}",day):raise ValueError("invalid edition date")
    return '<header class="mast"><div class="wrap"><div class="brand"><a class="logo" href="'+(up or "./")+'">ENTRESSALA<em>.</em></a><div class="edition">REVISTA CULTURAL<br>'+esc(day[8:]+"/"+day[5:7]+"/"+day[:4])+'</div></div><div class="strap"><span>CULTURA, MÚSICA, TEATRO E AGENDA</span><span>'+('LITORAL NORTE GAÚCHO · PORTO ALEGRE · SP' if summer(meta) else 'INDAIATUBA · CAMPINAS · JUNDIAÍ · SÃO PAULO')+'</span></div></div></header>'

def footer():
    return '<footer class="foot"><div class="wrap"><strong>ENTRESSALA.</strong><span>Curadoria independente. Confira serviço e disponibilidade na fonte.</span><a href="https://www.instagram.com/entressala_/">Siga @entressala_</a></div></footer>'

def document(meta,caption,body,up=""):
    return '<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="entressala-template" content="'+version_for(meta)+'"><title>'+esc(caption)+' | ENTRESSALA</title><link rel="stylesheet" href="'+up+'estilo.css"></head><body><a class="skip" href="#principal">Ir ao conteúdo</a>'+mast(meta,up)+body+footer()+'</body></html>\n'

def photo(row,u,up="",cover=False):
    if u.get("kind") not in ("photo","authorized_photo","authentic_artwork"):
        if cover:raise ValueError("cover photo required")
        return '<div class="typecard"><small>EM PAUTA · EXCEÇÃO EDITORIAL</small>'+esc(title(row))+'</div>'
    credit, origin = attribution(u)
    context=need(u.get("context"),"photo context")
    return '<figure><img '+('data-entressala-cover ' if cover else '')+'src="'+up+esc(local_asset(u["final_file"]))+'" alt="'+esc(need(u.get("depicts"),"photo alt"))+'"><figcaption>'+esc(need(credit,"credit"))+' · '+esc(context)+' · <a href="'+esc(https(origin))+'">Origem da foto</a></figcaption></figure>'

def service(row):
    parts=[esc(row.get(k)) for k in ("date","time") if row.get(k)]
    place=[esc(row.get(k)) for k in ("venue","city") if row.get(k)]
    return '<div class="service"><b>SERVIÇO</b><strong>'+" · ".join(parts)+'</strong><br>'+" · ".join(place)+'<br>'+esc(need(row.get("service"),"service"))+'<br><a href="'+esc(https(row["source"]))+'">Fonte oficial ↗</a>'+('<br><a href="'+esc(https(row["ticketUrl"]))+'">Ingressos ↗</a>' if row.get("ticketUrl") else '')+'</div>'

def card(row,u,layout,kind="story",cover=False):
    hl=kind=="highlight"
    tag="h1" if cover else "h3" if hl else "h2"
    ident=idof(row)
    return '<article class="'+kind+' '+layout+'" data-entressala-unit="'+ident+'" data-layout="'+layout.split()[0]+'"'+(' id="destaque-'+ident+'"' if hl else '')+'>'+photo(row,u,cover=cover)+'<div class="copy"><span class="kicker">'+esc(row.get("category") or row.get("city") or "CULTURA")+'</span><'+tag+'>'+esc(need(row.get("title"),"highlight title") if hl else title(row))+'</'+tag+'><p class="deck">'+esc(need(row.get("deck"),"deck"))+'</p>'+service(row)+'<a class="read" href="'+esc(article_path(row,hl))+'">Ler '+("destaque" if hl else "matéria")+' ↗</a></div></article>'

def section(ident,name,label,content):
    return '<section id="'+ident+'"><header class="sectionhead"><h2>'+esc(name)+'</h2><span class="section-label">'+esc(label)+'</span></header>'+content+'</section>'

def compact(row,agenda=False):
    city=esc(row.get("city"))
    period=esc(row.get("period") or row.get("date") or "Consultar fonte")
    search=" ".join(str(row.get(k) or "") for k in ("title","city","date","venue","service","period"))
    return '<article class="'+("agenda-row" if agenda else "service-item")+'"'+(' data-city="'+city+'" data-period="'+period+'" data-search="'+esc(search)+'"' if agenda else '')+'><span class="kicker">'+city+'</span><h3>'+esc(need(row.get("title"),"agenda title"))+'</h3><p><strong>'+esc(row.get("date"))+' · '+esc(row.get("time"))+'</strong><br>'+esc(row.get("venue"))+'<br>'+esc(row.get("service"))+'</p><a class="read" href="'+esc(https(row["source"]))+'">Fonte ↗</a></article>'

def select(ident,label,values):
    return '<label>'+label+'<select id="'+ident+'"><option value="">Todos</option>'+''.join('<option value="'+esc(x)+'">'+esc(x)+'</option>' for x in sorted(set(x for x in values if x)))+'</select></label>'

def agenda(rows,active=False):
    if not rows:raise ValueError("agenda cannot be empty")
    filt='<div class="filter"><label>Buscar<input id="agenda-search" placeholder="Evento, cidade, data"></label>'+select("agenda-city","Cidade",[r.get("city") or "" for r in rows])+select("agenda-period","Período",[r.get("period") or r.get("date") or "Consultar fonte" for r in rows])+'</div>'
    return filt+'<div class="compact-grid">'+''.join(summer_row(r,"agenda",i,active) for i,r in enumerate(rows))+'</div>'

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
    cover=main[0]
    navs=[("materias","Matérias"),("destaques","Destaques"),("agenda","Agenda"),("cinema","Cinema"),("esporte","Esporte"),("radar","Radar"),("roteiros","Roteiros")]
    active=summer(meta)
    lead='<a class="verao-link" href="#verao">Verão</a>' if active else ''
    nav='<nav class="nav"><div class="wrap">'+lead+''.join('<a href="#'+i+'">'+n+'</a>' for i,n in navs)+'</div></nav>'
    body=nav+'<main id="principal" class="wrap edition-body"><div class="theme">EDIÇÃO · '+esc(need(meta.get("title"),"edition title"))+'</div>'+card(cover,by[cover["id"]],"hero verao" if active and cover.get("verao") is True else "hero","cover",True)
    body+='<div class="hero-calls" data-component="secondary-calls">'+''.join('<a href="'+esc(article_path(x))+'"><small>'+esc(x.get("category") or "MATÉRIA")+'</small>'+esc(title(x))+' ↗</a>' for x in main[1:3])+'</div>'
    if active:body+=summer_section(meta,main,highlights)
    variants=["feature-spotlight","feature-split","feature-banner"]
    features='<div class="feature-mosaic" data-component="primary-mosaic">'+''.join(card(r,by[r["id"]],variants[i]) for i,r in enumerate(main[1:4]))+'</div>'
    features+=''.join(card(r,by[r["id"]],"feature-extended") for r in main[4:])
    body+=section("materias","Em primeiro plano",str(len(main))+" MATÉRIAS · INCLUINDO CAPA",features)
    body+='<div class="ribbon" data-component="editorial-ribbon"><span>ENTRESSALA · </span>'+esc(meta["title"])+'</div>'
    pattern=["wide saturated","side saturated red","thumbnail","thumbnail saturated","medium","medium saturated red","medium","wide saturated","side","thumbnail","thumbnail saturated red"]
    cards=''.join(card(r,by[r["id"]],pattern[i%len(pattern)],"highlight") for i,r in enumerate(highlights))
    body+=section("destaques","O que merece sua atenção",str(len(highlights))+" DESTAQUES",'<div class="highlight-mosaic" data-component="highlight-mosaic">'+cards+'</div>')
    body+=section("agenda","Agenda da semana","ENCONTRE SEU PRÓXIMO PROGRAMA",agenda(meta["agenda"],active))
    for key,ident,name in [("cinema","cinema","Cinema e audiovisual"),("sports","esporte","Esporte e movimento"),("radar","radar","Radar cultural")]:
        rows=meta.get(key,[])
        content='<div class="compact-grid">'+''.join(summer_row(r,key,i,active) for i,r in enumerate(rows))+'</div>'
        if not rows:content='<p class="small">Nenhuma entrada verificada nesta editoria.</p>'
        if key=="cinema" and meta.get("movies"):
            lookup={r.get("id"):r.get("title") for r in rows}
            movies=[]
            for m in meta["movies"]:
                movies.append('<article class="movie"><h3>'+esc(m.get("title") or lookup.get(m.get("key")) or m.get("key") or "Ficha de filme")+'</h3><p>'+esc(m.get("ficha"))+'</p><p>'+esc(m.get("synopsis"))+'</p><a href="'+esc(https(m["source"]))+'">Fonte ↗</a></article>')
            content+='<div class="compact-grid">'+''.join(movies)+'</div>'
        body+=section(ident,name,"SERVIÇO E FONTES",content)
    remaining=[r for r in meta.get("routes",[]) if not(active and r.get("verao") is True)]
    routes='<div class="compact-grid">'+''.join('<article class="route"><h3>'+esc(need(r.get("title"),"route title"))+'</h3><p>'+esc(need(r.get("body"),"route text"))+'</p></article>' for r in remaining)+'</div>'
    body+=section("roteiros","Roteiros para aproveitar","PARA SALVAR",routes if remaining or not active else '<a href="#verao">Voltar ao caderno Verão ↑</a>')+'</main><script src="agenda.js"></script>'
    return document(meta,meta["title"],body)

def article_html(meta,row,main,by,index):
    ident=idof(row);u=by[ident];up="../../"
    body='<main id="principal" class="wrap edition-body"><a class="article-back" href="../../">← VOLTAR À REVISTA</a><header class="article-head'+(' verao' if summer(meta) and row.get("verao") is True else '')+'"><span class="kicker">'+esc(row.get("category") or row.get("city") or "MATÉRIA")+'</span><h1>'+esc(title(row))+'</h1><p class="deck">'+esc(row["deck"])+'</p></header>'+photo(row,u,up)
    layout=["layout-split","layout-full","layout-reverse","layout-split"][index%4]
    paragraphs=row.get("body")
    if not isinstance(paragraphs,list) or not paragraphs or any(not isinstance(x,str) or not x.strip() for x in paragraphs):raise ValueError("primary article body required "+ident)
    body+='<div class="article-feature '+layout+'"><div class="article-text">'+''.join('<p>'+esc(x)+'</p>' for x in paragraphs)+'</div><aside class="article-side">'+service(row)
    related=[r for r in main if r["id"]!=ident][:2]
    body+='<div><h2>Também nesta edição</h2><div class="related-mosaic">'+''.join('<article class="related-card">'+photo(r,by[r["id"]],up)+'<a href="'+up+esc(article_path(r))+'"><span>'+esc(title(r))+' ↗</span></a></article>' for r in related)+'</div></div></aside></div>'
    # Related photos are credited and explicitly attached to their own topics, never to the article subject.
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
    head='<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ENTRESSALA | '+esc(meta["title"])+'</title></head><body style="margin:0;background:#eadcc0;color:#202b23;font-family:Georgia,serif"><table role="presentation" width="100%" cellspacing="0" cellpadding="0"><tr><td align="center"><table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:640px;background:#fff4d8"><tr><td style="background:#a52b1d;color:#fff4d8;padding:18px;border-top:5px solid #e8b84a;border-bottom:4px solid #e8b84a"><div style="font:bold 42px/1 Georgia,serif;letter-spacing:-2px">ENTRESSALA.</div><div style="font:12px Arial">CULTURA · '+esc(meta["date"])+'</div></td></tr><tr><td style="padding:16px;background:#073e2d;color:#fff4d8"><h1 style="font:bold italic 34px/1.06 Georgia;margin:0 0 12px">'+esc(meta["title"])+'</h1><a href="'+site+'" style="display:inline-block;background:#e8b84a;color:#05291f;font:bold 14px Arial;padding:10px 14px;text-decoration:none">ABRIR A REVISTA COMPLETA</a></td></tr>'
    if summer(meta):
        head+='<tr><td style="padding:14px 16px;background:#073957;border-top:5px solid #14b9b0"><a href="'+site+'#verao" style="color:#fff8e9;font:bold italic 26px Georgia">ENTRESSALA. Verão ↗</a><br><span style="font:13px Arial;color:#ffce90">Litoral Norte gaúcho · 2026/27</span></td></tr>'
    cards=[]
    main_ids={r["id"] for r in main}
    for i,row in enumerate(rows):
        sid=row["id"];u=by[sid]
        if u.get("kind") not in ("photo","authorized_photo","authentic_artwork"):raise ValueError("email image missing")
        link=site+article_path(row,sid not in main_ids)
        cards.append('<tr><td data-entressala-email-unit="'+sid+'" style="padding:14px 16px;border-bottom:3px solid #e8b84a;background:'+("#fff4d8" if i%2==0 else "#f2e0ad")+'"><a href="'+esc(link)+'"><img src="'+site+esc(local_asset(u["final_file"]))+'" alt="'+esc(u["depicts"])+'" width="608" style="display:block;width:100%;height:auto;border:0"></a><p style="font:11px/1.45 Arial;color:#352e20;margin:6px 0">'+esc(attribution(u)[0])+' · '+esc(u["context"])+'</p><h2 style="font:bold italic 26px/1.1 Georgia;color:#742116;margin:8px 0">'+esc(title(row))+'</h2><p style="font:16px/1.4 Georgia">'+esc(row["deck"])+'</p><a href="'+esc(link)+'" style="font:bold 13px Arial;color:#073e2d">LER NA REVISTA ↗</a></td></tr>')
    return '<!doctype html>'+head+''.join(cards)+'<tr><td style="background:#073e2d;color:#fff4d8;padding:16px;border-bottom:5px solid #e8b84a"><a href="'+site+'" style="color:#ffdf81">Ler toda a edição</a><br><a href="https://www.instagram.com/entressala_/" style="color:#fff4d8">Siga @entressala_</a></td></tr></table></td></tr></table></body></html>\n'

def render_files(meta,packet,visual):
    main,highlights,by=inventory(meta,packet,visual)
    if packet.get("index")!="index.html" or meta.get("id",meta.get("editionId"))!=packet.get("id") or "EC-"+meta.get("date","")!=packet.get("id"):raise ValueError("edition identity")
    out={"index.html":index_html(meta,packet,visual),"estilo.css":STYLE+(SUMMER_STYLE if summer(meta) else ""),"agenda.js":AGENDA_JS+(SUMMER_JS if summer(meta) else ""),"email-preview.html":email_html(meta,packet,visual)}
    for i,r in enumerate(main):
        out[article_path(r)+"index.html"]=article_html(meta,r,main,by,i)
    return out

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
            if not p.is_file() or p.read_bytes()!=content.encode("utf-8"):bad("TEMPLATE_BYTES",rel)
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
            path=safe_path(root,rel);path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(body.encode("utf-8"))
        v["template_version"]=VERSION
        if summer(m):v["template_variant"]=SUMMER_VERSION
        else:v.pop("template_variant",None)
        (root/"visual_gate.json").write_text(json.dumps(v,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    errors=check_template(root,m,p,False)
    print(json.dumps({"template":version_for(m),"errors":errors,"verdict":"BLOCKED" if errors else "PASS_STRUCTURE_ONLY"},ensure_ascii=False,indent=2))
    return bool(errors)

if __name__=="__main__":raise SystemExit(main())
