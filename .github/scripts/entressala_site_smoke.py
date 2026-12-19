"""Read-only public-site smoke. COR10 checks the approved local edition bytes."""
from entressala_release import START, SITE, extend
import hashlib
import json
import os
import re
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

CUTOFF = "2026-12-10"
TEMPLATE = 'name="entressala-template" content="entressala-editorial-template-v1"'
CSS_MARKERS = ("ENTRESSALA COR10", ".hero{", ".feature-mosaic{", ".highlight-mosaic{", ".agenda-row")
JS_MARKERS = ("filterAgenda", "agenda-search", "agenda-city", "agenda-period")
INDEX_MARKERS = (TEMPLATE, "data-entressala-cover", 'data-component="primary-mosaic"', 'data-component="highlight-mosaic"')
MAX_BYTES = 2 * 1024 * 1024

@dataclass(frozen=True)
class Target:
    route: str
    path: Path
    markers: tuple
    exact: bool = False

def latest_edition(repo):
    dates = sorted(p.name for p in (repo / "edicoes").iterdir()
                   if p.is_dir() and re.fullmatch(r"20\d{2}-\d{2}-\d{2}", p.name)
                   and (p / "index.html").is_file())
    if not dates:
        raise ValueError("Nenhuma edicao digital encontrada")
    return dates[-1]

def edition_markers(root, day):
    """Keep v1 as the delivery contract. Require the specific theme on every primary page."""
    if not "2026-12-19" <= day <= "2027-03-20":
        return TEMPLATE, INDEX_MARKERS
    visual = json.loads((root / "visual_gate.json").read_text(encoding="utf-8"))
    variant = visual.get("template_variant")
    if variant is None:
        return TEMPLATE, INDEX_MARKERS
    if variant != "entressala-editorial-template-v1.1-verao" or visual.get("template_version") != "entressala-editorial-template-v1":
        raise ValueError("Variante COR10 desconhecida")
    marker = 'name="entressala-template" content="entressala-editorial-template-v1.1-verao"'
    return marker, (marker, *INDEX_MARKERS[1:], 'id="verao"', 'href="#verao"', 'ENTRESSALA. Verão')


def targets_for(repo, day, *, strict=False):
    root = repo / "edicoes" / day
    index = root / "index.html"
    content = index.read_text(encoding="utf-8")
    marker, index_markers = edition_markers(root, day)
    cor10 = day >= CUTOFF or TEMPLATE in content
    if cor10 and marker not in content:
        raise ValueError("COR10 obrigatoria: marcador de template ausente no index")
    articles = sorted(root.glob("materias/*/index.html"))
    primary = [p for p in articles if not p.parent.name.startswith("destaque-")]
    if len(primary) < 3:
        raise ValueError("Edicao sem tres reportagens principais")
    prefix = "/edicoes/" + day + "/"
    targets = [
        Target("/", repo / "index.html", ("ENTRESSALA",)),
        Target(prefix, index, ("ENTRESSALA",) + index_markers if cor10 else ("ENTRESSALA",), cor10),
        Target(prefix+"estilo.css", root/"estilo.css", CSS_MARKERS if cor10 else ("cover",), cor10),
        Target(prefix+"agenda.js", root/"agenda.js", JS_MARKERS if cor10 else ("agenda",), cor10),
    ]
    for p in articles:
        marks = ("ENTRESSALA", marker) if cor10 and p in primary else ("ENTRESSALA",)
        targets.append(Target(prefix+"materias/"+p.parent.name+"/", p, marks, cor10))
    phase = None
    if day >= START or strict:
        phase = extend(repo, day, targets)
    # Fail immediately if the checked-out edition itself violates the contract.
    for target in targets:
        if not target.path.is_file():
            raise ValueError("Arquivo local ausente: " + target.route)
        err = validate(target, 200, target.path.read_bytes())
        if err:
            raise ValueError("Contrato local invalido: " + target.route + ": " + err)
    return ("COR10-" + phase if phase else "COR10" if cor10 else "LEGADO"), targets

def limit(target):
    return 16 * 1024 * 1024 if target.path.suffix.lower() in {".jpg",".jpeg",".png",".webp",".avif"} else MAX_BYTES

def validate(target, status, body):
    if status != 200:
        return "HTTP " + str(status)
    if len(body) > limit(target):
        return "Resposta acima do limite de verificacao"
    data = body.decode("utf-8", "replace") if target.markers or target.route.endswith("/") else ""
    for expected in target.markers:
        if expected.lower() not in data.lower():
            return "texto esperado ausente (" + expected + ")"
    if target.route.endswith("/") and "noindex" in data.lower():
        return "NOINDEX incorreto para publicacao"
    if target.exact:
        # Stronger than string markers: stale or substituted COR10 content
        # cannot pass, including compact note pages without the template meta.
        if hashlib.sha256(body).digest() != hashlib.sha256(target.path.read_bytes()).digest():
            return "SHA-256 remoto difere do arquivo aprovado no commit"
    return None

def canonical_preview(source, destination):
    return (re.fullmatch(re.escape(SITE)+r"/edicoes/20\d{2}-\d{2}-\d{2}/email-preview\.html", source)
            is not None and destination == source.removesuffix(".html"))


class SiteRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if canonical_preview(req.full_url, newurl):
            return super().redirect_request(req, fp, code, msg, headers, newurl)
        return None


def main(repo=Path("."), *, strict=False):
    day = latest_edition(repo)
    layout, targets = targets_for(repo, day, strict=strict)
    base = os.environ["BASE_URL"].rstrip("/")
    if base != SITE:
        raise ValueError("Origem de producao incorreta")
    client = build_opener(SiteRedirect())
    attempts = 2 if strict else 10
    for attempt in range(1, attempts + 1):
        failures = []
        for target in targets:
            try:
                req = Request(base+target.route, headers={
                    "User-Agent": "ENTRESSALA-public-smoke/1.1", "Cache-Control": "no-cache",
                    "Accept-Encoding": "identity"})
                with client.open(req, timeout=18) as response:
                    error = validate(target, response.status, response.read(limit(target)+1))
                    if response.geturl() != base+target.route:
                        if not canonical_preview(base+target.route, response.geturl()):
                            error = "Redirecionamento inesperado"
                        elif not error:
                            print("PREVIEW_CANONICAL", response.geturl(), "SHA256_OK")
                    if target.route.endswith("/") and "noindex" in response.headers.get("X-Robots-Tag","").lower():
                        error = "NOINDEX no cabecalho"
                if error:
                    failures.append(target.route+": "+error)
            except (HTTPError, URLError, TimeoutError, OSError) as exc:
                failures.append(target.route+": "+type(exc).__name__+": "+str(exc)[:170])
        if not failures:
            break
        print(f"Tentativa {attempt}/{attempts}: {len(failures)} paginas ainda sem confirmacao:", *failures, sep="\n", flush=True)
        if attempt < attempts:
            time.sleep(20)
    label = "ISOLATED_TEST" if strict else "PRODUCTION_SMOKE"
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write(f"## ENTRESSALA — Site publico {label}\nEdicao: **{day}** — {len(targets)} URLs conferidas.\n\n")
            f.write(f"Template: **{layout}** · Commit: {os.environ.get('GITHUB_SHA', 'local')}\n\n")
            f.write(("**SUCESSO**" if not failures else "**FALHA**")+"\n\n")
            for target in targets:
                f.write(f"- {base+target.route}\n")
            if failures:
                f.write("\n"+"\n".join(failures)+"\n")
    if failures:
        raise SystemExit("Site nao passou no teste publico: "+"; ".join(failures))
    print(label, "CONFIRMADO: HTTP 200 + marca correta + sem noindex em", len(targets), "rotas para", day,
          "| template", layout, "| commit", os.environ.get("GITHUB_SHA", "local"))

if __name__ == "__main__":
    main()
