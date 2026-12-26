"""Pagina inicial do site, na mesma linguagem macia. Uso: python inicial.py AAAA-MM-DD, na raiz do repositorio."""
import json, sys, re
from html import escape as h
from pathlib import Path
D = sys.argv[1]; R = Path(__file__).resolve().parents[2]; B = f"/edicoes/{D}/"
m = json.loads((R/f"edicoes/{D}/dados/edicao-{D}.json").read_text(encoding="utf-8"))
u = {x["id"]: x for x in json.loads((R/f"edicoes/{D}/editorial_gate.json").read_text(encoding="utf-8"))["units"]}
MES = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()
data = lambda d: f"{int(d[8:])} de {MES[int(d[5:7])-1]}" + (f" de {d[:4]}" if d[:4] != D[:4] or d == D else "")
capa, resto = m["features"][0], m["features"][1:]
cidade = [r for r in resto if not r.get("verao")]; praia = [r for r in resto if r.get("verao")]
FORMAS = ("44% 56% 40% 60%/52% 40% 60% 48%", "60px 160px 60px 160px", "160px 60px 160px 60px", "120px 120px 48px 48px")
def link(r): return B + r["relativeUrl"].removeprefix("./")
def foto(r, forma, pronta=False):
    x = u[r["id"]]
    return (f'<figure><a href="{link(r)}" tabindex="-1" aria-hidden="true"><img src="{B}{x["final_file"]}" alt="{h(x["depicts"])}" style="border-radius:{forma}"' + ("" if pronta else ' loading="lazy"') +
            f'></a><figcaption>{h(x["context"])} Foto {h(x["credit"])}</figcaption></figure>')
def carta(r, i): return f'<article>{foto(r, FORMAS[i % 4])}<p class="onde">{h(r["category"])}</p><h3><a href="{link(r)}">{h(r["headline"])}</a></h3><p>{h(r["deck"])}</p></article>'
nomes = {}
for p in sorted((R/"edicoes").glob("20*"), reverse=True):
    if p.name == D or not (p/"index.html").is_file(): continue
    f = p/f"dados/edicao-{p.name}.json"
    nomes[p.name] = (json.loads(f.read_text(encoding="utf-8")).get("title") if f.is_file() else "") or ""
def rotulo(d, t):
    t = re.sub(r"^ENTRESSALA\s*[|·—–-]?\s*", "", t or "").replace("—", ",").replace("–", ",").strip()
    return h(t) if t and not re.match(r"(Edi[cç][aã]o|EC-|\d)", t) else ("Edição piloto" if d == "2026-11-17" else "Edição semanal")
acervo = "".join(f'<li><a href="/edicoes/{d}/"><span>{data(d)}</span>{rotulo(d, t)}</a></li>' for d, t in nomes.items())
css = """
@font-face{font-family:Macia;src:url(%sfontes/macia.woff2) format("woff2");font-weight:100 900;font-display:swap}
@font-face{font-family:Redonda;src:url(%sfontes/redonda.woff2) format("woff2");font-weight:200 1000;font-display:swap}
:root{--t:Macia,"Cooper Black",Georgia,serif;--c:Redonda,"Trebuchet MS",Verdana,sans-serif;--l:max(clamp(20px,5vw,72px),calc((100vw - 1200px)/2))}
*{box-sizing:border-box}html{scroll-behavior:smooth;-webkit-text-size-adjust:100%%}body{margin:0;background:#fff7ec;color:#4a2b35;font:450 18px/1.6 var(--c);overflow-wrap:break-word}
a{color:inherit;text-decoration:none}a:hover{text-decoration:underline;text-decoration-thickness:2px;text-underline-offset:5px}a:focus-visible{outline:3px solid #b43d56;outline-offset:5px;border-radius:18px}
h1,h2,h3,p,ul,figure{margin:0;padding:0}h1,h2,h3{font-family:var(--t);font-weight:560;font-variation-settings:"SOFT" 100,"WONK" 0;letter-spacing:-.025em;text-wrap:balance;line-height:1.02}img{display:block;width:100%%;height:auto}
figcaption{font-size:12.5px;line-height:1.45;padding:10px 14px 0;opacity:.8}
.abre{padding:34px var(--l) 110px;color:#fff6ea;background:linear-gradient(180deg,#5a2540 0,#7a2f4a 22%%,#a63f57 54%%,#e27d6b 80%%,#ffb98f 92%%,#fff7ec 100%%)}
.marca{font:560 clamp(58px,13vw,150px)/.9 var(--t);font-variation-settings:"SOFT" 100;letter-spacing:-.055em}.marca b{color:#ffc79b;font-weight:inherit}.dia{margin:14px 0 30px;max-width:34ch}
.capa{display:grid;gap:30px;align-items:center}.capa img{aspect-ratio:4/5;object-fit:cover}.capa h1{font-size:clamp(46px,8.6vw,104px)}.capa .fino{font-size:clamp(19px,2vw,23px);line-height:1.5;margin:20px 0 28px;max-width:38ch}
.botao{display:inline-block;background:#fff1dc;color:#5a2540;font-weight:800;padding:17px 28px;border-radius:40px}.botao:hover{text-decoration:none;background:#fff}
section{padding:70px var(--l)}section>h2{font-size:clamp(40px,6.4vw,78px);margin-bottom:12px}section>p{max-width:52ch;margin-bottom:38px;font-size:19px}
.grade{display:grid;gap:46px 34px}.grade img{aspect-ratio:5/4;object-fit:cover}.onde{font-weight:800;color:#a93450;margin:16px 0 4px}.grade h3{font-size:clamp(29px,3vw,38px);margin-bottom:8px}
.mar{color:#17424c;background:linear-gradient(180deg,#fff7ec 0,#cdeaf0 14%%,#a9dcdf 78%%,#ffeed6 100%%)}.mar .onde{color:#17606f}.mar>h2{color:#c9482c}.mar .botao{background:#17606f;color:#fff6ea;margin-top:42px}
.acervo{background:linear-gradient(180deg,#ffeed6 0,#ffd3cf 30%%,#ffb199 100%%);padding-bottom:90px}.acervo ul{list-style:none;display:grid;gap:12px}.acervo li a{display:block;background:rgba(255,250,240,.72);border-radius:32px;padding:18px 26px;font-weight:700}.acervo span{display:block;font:560 24px/1.15 var(--t);color:#93324b}
footer{background:#5a2540;color:#fff3e4;padding:46px var(--l);font-size:16px}footer a{font-weight:800;color:#ffd9ac}
@media(min-width:760px){.capa{grid-template-columns:1.05fr .95fr;gap:60px}.capa figure{order:2}.grade{grid-template-columns:repeat(2,1fr)}.acervo ul{grid-template-columns:repeat(2,1fr)}}
@media(min-width:1080px){.grade{grid-template-columns:repeat(3,1fr)}.grade.quatro{grid-template-columns:repeat(4,1fr)}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
""" % (B, B)
pagina = f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="index,follow"><meta name="theme-color" content="#5a2540"><title>ENTRESSALA | {h(m["title"])}</title><meta name="description" content="{h(capa["deck"])}"><meta property="og:title" content="ENTRESSALA | {h(m["title"])}"><meta property="og:image" content="https://primeira-fila-revista.pages.dev{B}{u[capa["id"]]["final_file"]}"><style>{css}</style></head><body>
<header class="abre"><a class="marca" href="/" aria-label="ENTRESSALA, página inicial">Entressala<b>.</b></a><p class="dia"><strong>{data(D)}</strong>. {h(m["praca"])}</p>
<div class="capa">{foto(capa, "999px 999px 60px 60px", True)}<div><h1><a href="{link(capa)}">{h(capa["headline"])}</a></h1><p class="fino">{h(capa["deck"])}</p><a class="botao" href="{B}">Abrir a revista</a></div></div></header>
<main><section><h2>Em primeiro plano</h2><p>{h(m["materiasBloco"]["intro"])}</p><div class="grade quatro">{"".join(carta(r, i) for i, r in enumerate(cidade))}</div></section>
<section class="mar"><h2>Caderno Verão</h2><p>{h(m["veraoBloco"]["intro"])}</p><div class="grade">{"".join(carta(r, i + 1) for i, r in enumerate(praia))}</div><a class="botao" href="{B}#verao">Abrir o caderno Verão</a></section>
<section class="acervo" id="arquivo"><h2>Edições anteriores</h2><p>O serviço de cada uma valia na data em que saiu.</p><ul>{acervo}</ul></section></main>
<footer>Curadoria independente. Horários, preços e lotação mudam. Confirme na fonte antes de sair. <a href="https://www.instagram.com/entressala_/">Siga @entressala_</a></footer></body></html>
'''
assert "—" not in pagina and "–" not in pagina
(R/"index.html").write_text(pagina, encoding="utf-8")
print("inicial", len(pagina), nomes)
