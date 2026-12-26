"""Publica uma edicao ja revisada. Nao envia e-mail. Uso, na raiz da branch de preparacao entressala-edicao-D:
  python claude/edicao/publicar.py AAAA-MM-DD --assunto "ENTRESSALA | Titulo" --texto resumo.txt
Etapas. Confere modo e revisao, leva a pasta e a pagina inicial para a main, espera o teste publico, grava a prova,
espera o segundo teste e monta o manifesto. Se a edicao ja estiver na main, retoma do ponto em que parou."""
import argparse, base64, hashlib, json, os, subprocess, sys, time
from datetime import datetime, timezone
from pathlib import Path
REPO = "luisedferrari-ctrl/primeira-fila-revista"; SITE = "https://primeira-fila-revista.pages.dev/edicoes/"
a = argparse.ArgumentParser(); a.add_argument("dia"); a.add_argument("--assunto", required=True); a.add_argument("--texto", type=Path, required=True)
a.add_argument("--main", default="../principal"); a = a.parse_args()
D, R, M = a.dia, Path.cwd(), Path(a.main).resolve(); rel = f"edicoes/{D}"; dados = f"{rel}/dados/edicao-{D}.json"
def sh(*c, cwd=R): return subprocess.run(c, cwd=cwd, check=True, text=True, capture_output=True).stdout.strip()
sh("git", "fetch", "origin", "entressala-piloto-2026-11")
modo = json.loads(sh("git", "show", "FETCH_HEAD:claude/MODO.json"))
if modo.get("revista") != "PRODUCAO": raise SystemExit("PARE. A revista nao esta em PRODUCAO")
if sh("git", "status", "--porcelain", "--", rel, "index.html"): raise SystemExit("PARE. Ha mudanca sem commit na edicao")
env = dict(os.environ, PYTHONPATH="controle/cor05")
subprocess.run([sys.executable, "controle/cor05/editorial_gate.py", "--root", rel, "--packet", rel + "/editorial_gate.json"], check=True, env=env, stdout=subprocess.DEVNULL)
texto = a.texto.read_text(encoding="utf-8").strip() + "\n\nLeia a edição completa em " + SITE + D + "/\n\nHorários, preços e lotação mudam. Confirme na fonte antes de sair."
if not a.assunto.startswith("ENTRESSALA | ") or "—" in a.assunto + texto: raise SystemExit("PARE. Assunto ou texto fora do padrao")
sh("git", "fetch", "origin", "main")
if not M.exists(): sh("git", "worktree", "add", "-B", "main-publicacao", str(M), "FETCH_HEAD")
else: sh("git", "reset", "--hard", "FETCH_HEAD", cwd=M)
def enviar(msg):
    sh("git", "add", "--", rel, "index.html", cwd=M); sh("git", "commit", "-m", msg, cwd=M); sh("git", "push", "origin", "HEAD:main", cwd=M)
    return esperar()
def esperar():
    c = sh("git", "rev-parse", "HEAD", cwd=M)
    for _ in range(60):
        time.sleep(15)
        for r in json.loads(sh("gh", "api", f"repos/{REPO}/actions/runs?head_sha={c}&per_page=20"))["workflow_runs"]:
            if r["path"].endswith("entressala-site-smoke.yml") and r["status"] == "completed":
                if r["conclusion"] != "success": raise SystemExit(f"PARE. Teste publico falhou, execucao {r['id']}")
                print("SITE OK", c[:7], r["id"], flush=True); return r["id"]
    raise SystemExit("PARE. Teste publico nao terminou")
alvo = M/dados
if not alvo.exists():
    p = subprocess.Popen(["git", "archive", "HEAD", rel, "index.html"], cwd=R, stdout=subprocess.PIPE); subprocess.run(["tar", "xf", "-"], cwd=M, stdin=p.stdout, check=True)
    base = enviar(f"EC-{D} | publicar edição")
else: base = None
m = json.loads(alvo.read_text(encoding="utf-8"))
if m.get("publicationVerification") != "VERIFIED_PRODUCTION_SMOKE":
    base = base or esperar()
    m.update(publishedVerifiedAt=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), publicationEvidence=f"https://github.com/{REPO}/actions/runs/{base}", publicationVerification="VERIFIED_PRODUCTION_SMOKE")
    alvo.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"); enviar(f"EC-{D} | registrar verificação pública")
html = (M/rel/"email-preview.html").read_bytes(); v = json.loads((M/rel/"visual_gate.json").read_text(encoding="utf-8"))
if hashlib.sha256(html).hexdigest() != v["review"]["email_sha256"]: raise SystemExit("PARE. E-mail difere do revisado")
s = json.dumps(dict(id="EC-" + D, tipo="edicao_web", assunto=a.assunto, texto=texto, html=html.decode("utf-8"), url=SITE + D + "/"), ensure_ascii=False).encode("utf-8")
f = R.parent/f"EC-{D}.json"; f.write_bytes(s)
print("MANIFESTO PRONTO", len(s), "bytes"); print("sha256:" + hashlib.sha256(s).hexdigest() + ":" + str(f))
