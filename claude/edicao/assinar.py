"""Registra a revisao real da edicao. Uso: PYTHONPATH=controle/cor05 python claude/edicao/assinar.py AAAA-MM-DD revisao.json"""
import json, sys
from datetime import datetime, timezone
from pathlib import Path
from revista_visual import check_visual
from editorial_gate import check, valid_editorial_rights, legacy_rights_ok
D, R = sys.argv[1], Path("edicoes")/sys.argv[1]
q = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
ler = lambda n: json.loads((R/n).read_text(encoding="utf-8"))
def gravar(n, o): (R/n).write_text(json.dumps(o, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
a, v, m = ler("editorial_gate.json"), ler("visual_gate.json"), ler(f"dados/edicao-{D}.json")
a.pop("review", None); v.pop("review", None); gravar("editorial_gate.json", a); gravar("visual_gate.json", v)
comum = dict(decision="APPROVED", reviewer_type="assistant", reviewer="Claude", checked_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
             browser_run_url=q["browser_run_url"], browser_commit=q["browser_commit"])
r = check_visual(R, m, a, False, valid_editorial_rights, legacy_rights_ok); assert not r["errors"], r["errors"]
v["review"] = dict(comum, mobile_screenshot_url=q["telas"], desktop_screenshot_url=q["telas"], email_screenshot_url=q["telas_email"],
                   package_sha256=r["package_sha256"], metadata_sha256=r["metadata_sha256"], email_sha256=r["email_sha256"], findings=q["visual"])
gravar("visual_gate.json", v)
r = check(a, R, None, False); assert not r["errors"], r["errors"]
a["review"] = dict(comum, evidence_url=q["telas"], findings=q["editorial"], package_sha256=r["package_sha256"], metadata_sha256=r["metadata_sha256"])
gravar("editorial_gate.json", a)
r = check(a, R, None, True); print(r["verdict"], r["errors"])
