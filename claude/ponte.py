#!/usr/bin/env python3
"""Ferramenta do Claude para o Instagram regular da ENTRESSALA.

Nao publica. Monta os recibos exigidos por instagram/bridge_contract.py, confere tudo
localmente com os validadores existentes e grava na branch de operacao.
Uso, na raiz do repositorio, com a main em ./canonical-source (git worktree ou clone):
  python claude/ponte.py inventario
  python claude/ponte.py inicio HH
  python claude/ponte.py triagem HH fotos.json
  python claude/ponte.py fechar HH decisao.json
  python claude/ponte.py revisar achados.json
  python claude/ponte.py estado
"""
import json, os, subprocess, sys, time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parents[1]
IG = RAIZ / "instagram"
FONTE = RAIZ / "canonical-source"
sys.path.insert(0, str(IG))
TZ = ZoneInfo("America/Sao_Paulo")
LICENCAS = ("CC0", "CC0 1.0", "PUBLIC DOMAIN", "DOMINIO PUBLICO", "CC BY ", "CC BY-SA ")
FLAGS = ("facts_checked", "subject_match_checked", "visual_mobile_checked", "caption_checked",
         "dedupe_checked", "editorial_appeal_checked", "authenticity_checked")


def agora():
    return datetime.now(TZ).replace(microsecond=0)


HOJE = agora().date().isoformat()


def ler(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def gravar(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def git(*a):
    return subprocess.run(["git", "-C", str(RAIZ), *a], check=True, text=True, capture_output=True).stdout.strip()


def branch():
    from render_social import BRANCH
    if git("branch", "--show-current") != BRANCH:
        raise SystemExit("PARE. Branch local difere da branch de operacao " + BRANCH)
    return BRANCH


def enviar(msg, *caminhos):
    b = branch()
    git("add", "--", *[str(c) for c in caminhos])
    git("commit", "-m", msg)
    git("push", "origin", "HEAD:refs/heads/" + b)
    sha = git("rev-parse", "HEAD")
    remoto = git("ls-remote", "origin", "refs/heads/" + b).split()[0]
    if remoto != sha:
        raise SystemExit("PARE. O remoto nao confirma o envio")
    print("ENVIADO", b, sha)
    return sha


def aguardar(sha, arquivo, limite=900):
    """Espera o workflow daquele commit e devolve (id, conclusao)."""
    repo = "luisedferrari-ctrl/primeira-fila-revista"
    fim = time.time() + limite
    while time.time() < fim:
        bruto = subprocess.run(["gh", "api", f"repos/{repo}/actions/runs?head_sha={sha}&per_page=20"],
                               text=True, capture_output=True)
        if bruto.returncode == 0:
            for r in json.loads(bruto.stdout)["workflow_runs"]:
                if r["path"].endswith(arquivo) and r["status"] == "completed":
                    return r["id"], r["conclusion"]
        time.sleep(12)
    raise SystemExit("TEMPO ESGOTADO esperando " + arquivo)


def registro(run):
    repo = "luisedferrari-ctrl/primeira-fila-revista"
    return subprocess.run(["gh", "run", "view", str(run), "--repo", repo, "--log"], text=True, capture_output=True).stdout


def edicao():
    from pipeline_preflight import latest_edition
    from bridge_contract import inventory
    ed = latest_edition(FONTE, HOJE)
    return ed, inventory(FONTE, ed)


def linhas():
    ed, itens = edicao()
    dados = {e["id"]: ler(FONTE / "edicoes" / e["date"] / "dados" / f"edicao-{e['date']}.json")
             for e in ed.get("editions", [ed])}
    unica = "editions" not in ed
    for k, v in itens.items():
        eid, resto = (ed["id"], k) if unica else k.split(":", 1)
        tipo, sid = resto.split(":", 1)
        grupo = ("highlights",) if tipo == "highlight" else ("features", "news")
        r = next((x for g in grupo for x in dados[eid].get(g, [])
                  if sid in (x["id"], x.get("relativeUrl", "").removeprefix("./").removeprefix("materias/").strip("/"))), {})
        yield k, eid, tipo, sid, v, r


def inventario():
    feitas = {p.get("source_article_url"): p["publish_local_date"] for p in ler(IG / "fila-editorial.json")["posts"]}
    for k, eid, tipo, sid, v, r in linhas():
        url = f"https://primeira-fila-revista.pages.dev/edicoes/{eid[3:]}/materias/" + ("destaque-" if tipo == "highlight" else "") + sid + "/"
        print(json.dumps({"key": k, "titulo": v["title"], "elegivel": v["eligible"], "ja_publicada": feitas.get(url),
                          "data": r.get("date"), "hora": r.get("time"), "cidade": r.get("city"), "local": r.get("venue"),
                          "servico": r.get("service"), "fonte": v["source"], "url": url}, ensure_ascii=False))


def base(hh, estado, tentativa):
    return {"version": "entressala-bridge-v1", "date": HOJE, "slot": hh, "origin": os.environ.get("ENTRESSALA_ORIGEM", "AGENDADA"),
            "at": agora().isoformat(), "attempt_id": tentativa, "status": estado}


def inicio(hh):
    from bridge_contract import validate_start
    p = IG / "ponte" / HOJE / f"{hh}-start.json"
    if p.exists():
        raise SystemExit("PARE. Inicio ja gravado nesta janela")
    r = base(hh, "STARTED", f"CLAUDE-{HOJE.replace('-', '')}-{hh}-A01")
    validate_start(r, HOJE, hh)
    gravar(p, r)
    enviar(f"ponte: inicio {HOJE} {hh}", p)


def triagem(hh, arquivo):
    fotos = ler(arquivo)
    ini = ler(IG / "ponte" / HOJE / f"{hh}-start.json")
    pasta = IG / "triagem" / HOJE
    n = 1
    while (pasta / f"{hh}-{n:02d}.json").exists():
        n += 1
    p = pasta / f"{hh}-{n:02d}.json"
    gravar(p, {"attempt_id": ini["attempt_id"], "photos": fotos})
    run, fim = aguardar(enviar(f"ponte: triagem {HOJE} {hh}-{n:02d}", p), "entressala-triagem-foto.yml")
    print("TRIAGEM", run, fim)
    for l in registro(run).splitlines():
        if "COR21_" in l or "Error" in l:
            print(l[l.find("COR21_") if "COR21_" in l else 0:][:900])


RAW = "https://raw.githubusercontent.com/luisedferrari-ctrl/primeira-fila-revista/"
ORIGENS = {
    # Foto de divulgacao do evento, na pagina oficial, do organizador ou da imprensa. Sem artista e sem rosto identificavel.
    "divulgacao": None,
    # Foto que Duda escolheu e enviou, pelo Drive ou em conversa.
    "duda": RAW + "entressala-piloto-2026-11/instagram/enviadas/",
    # Foto que ja esta no acervo publicado da revista.
    "acervo": RAW + "main/edicoes/",
}


def regras_claude(c):
    """Regra propria de foto. Livre, de divulgacao sem artista, enviada por Duda ou do acervo da revista."""
    for s in c["slides"]:
        tipo = s.get("asset_type")
        if not s.get("photographer") or not str(s.get("source_page_url", "")).startswith("https://"):
            raise SystemExit("PARE. Foto sem credito ou pagina de origem")
        if s["photographer"] not in c["caption"]:
            raise SystemExit("PARE. A legenda precisa do credito da foto")
        if tipo == "photo":
            if not str(s.get("license", "")).startswith(LICENCAS) or not str(s.get("license_url", "")).startswith("https://"):
                raise SystemExit("PARE. Foto sem licenca livre comprovada")
            if s["license"].strip() not in c["caption"]:
                raise SystemExit("PARE. A legenda precisa da licenca da foto")
        elif tipo == "web_photo":
            origem = s.get("origem_foto")
            if origem not in ORIGENS:
                raise SystemExit("PARE. Informe origem_foto divulgacao, duda ou acervo")
            if ORIGENS[origem] and not str(s.get("image_url", "")).startswith(ORIGENS[origem]):
                raise SystemExit("PARE. Endereco da imagem nao corresponde a origem " + origem)
        else:
            raise SystemExit("PARE. Use asset_type photo ou web_photo")
        if (tipo == "photo" or s.get("origem_foto") == "divulgacao") and s.get("identifiable_people") is not False:
            raise SystemExit("PARE. Declare identifiable_people false apos olhar a foto")


def fechar(hh, arquivo):
    """decisao.json = {candidate:{...}, selected:key, avaliacoes:{key:{decision,reason,code?,attempts?,editorial_priority?,priority_evidence?,sources?}}}"""
    from candidate_preflight import check_draft
    d = ler(arquivo)
    ed, itens = edicao()
    c = d["candidate"]
    regras_claude(c)
    aval = []
    for k, v in itens.items():
        a = dict(d["avaliacoes"][k], key=k)
        a["decision"] = "SELECTED" if k == d["selected"] else a["decision"]
        a.setdefault("editorial_priority", "OTHER")
        fontes = list(a.get("sources", []))
        if v["source"] and v["source"] not in fontes:
            fontes.insert(0, v["source"])
        a["sources"] = fontes
        aval.append(a)
    ini = ler(IG / "ponte" / HOJE / f"{hh}-start.json")
    f = base(hh, "READY", ini["attempt_id"])
    f.update(edition_id=c["source_edition_id"], edition_ids=[e["id"] for e in ed.get("editions", [ed])],
             evaluations=aval, candidate_id=c["id"], candidate_snapshot=c)
    print("CONFERIDO", check_draft(IG, FONTE, f, HOJE))
    fila = ler(IG / "fila-editorial.json")
    fila["posts"].append(c)
    pf, pq = IG / "ponte" / HOJE / f"{hh}-final.json", IG / "fila-editorial.json"
    gravar(pf, f)
    gravar(pq, fila)
    render(enviar(f"ponte: pauta {c['id']}", pf, pq), c["id"])


def render(sha, ident):
    run, fim = aguardar(sha, "entressala-imagens.yml", 1500)
    print("RENDER", run, fim)
    if fim != "success":
        print("\n".join(l[-300:] for l in registro(run).splitlines() if "rror" in l)[:3000])
        raise SystemExit(1)
    git("pull", "--ff-only", "origin", branch())
    q = next(p for p in ler(IG / "fila-publicavel.json")["posts"] if p["id"] == ident)["editorial_qa"]
    print("QA", q["status"], q["issues"])
    print("VEJA A ARTE", IG / "assets" / ident / "01.jpg")


def revisar(arquivo):
    """achados.json = {flag: observacao real de 15 ou mais caracteres} para as sete conferencias."""
    achados = ler(arquivo)
    if set(achados) != set(FLAGS):
        raise SystemExit("PARE. Preencha exatamente " + ", ".join(FLAGS))
    fila = ler(IG / "fila-editorial.json")
    p = next(x for x in fila["posts"] if x["publish_local_date"] == HOJE)
    v = ler(IG / "assets" / p["id"] / "QA-PREVIEW.json")
    p["editorial_review"] = dict(reviewer_type="assistant", reviewer="Claude", decision="APPROVED",
        checked_at=agora().isoformat(),
        evidence_url=f"https://github.com/luisedferrari-ctrl/primeira-fila-revista/blob/{git('rev-parse', 'HEAD')}/instagram/assets/{p['id']}/QA-PREVIEW.json",
        findings=achados, reviewed_media_sha256=v["media_sha256"], reviewed_caption_sha256=v["caption_sha256"],
        reviewed_candidate_sha256=v["candidate_sha256"], reviewed_credits_sha256=v["credits_sha256"],
        **{k: True for k in FLAGS})
    pq = IG / "fila-editorial.json"
    gravar(pq, fila)
    render(enviar(f"ponte: revisao {p['id']}", pq), p["id"])


def estado():
    for nome in ("fila-editorial", "fila-publicavel"):
        for p in ler(IG / f"{nome}.json")["posts"]:
            if p.get("publish_local_date") == HOJE:
                print(nome, p["id"], p.get("assetsReady"), (p.get("editorial_qa") or {}).get("status"))
    for p in sorted((IG / "ponte" / HOJE).glob("*.json")):
        print(p.name, ler(p)["status"])


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    {"inventario": inventario, "inicio": inicio, "triagem": triagem, "fechar": fechar,
     "revisar": revisar, "estado": estado}[sys.argv[1]](*sys.argv[2:])
