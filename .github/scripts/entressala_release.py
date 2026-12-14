"""Verify immutable editorial bytes and the separate production receipt. Read only."""
import datetime as dt
import hashlib
from html.parser import HTMLParser
import json
import os
import re
import subprocess
from pathlib import Path
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.parse import quote

START = "2026-12-17"
REPO = "luisedferrari-ctrl/primeira-fila-revista"
SITE = "https://primeira-fila-revista.pages.dev"
PROOF = {"publicationVerification", "publicationEvidence", "publishedVerifiedAt"}
RUN = "https://github.com/" + REPO + "/actions/runs/"
TEMPLATE = "entressala-editorial-template-v1"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def digest(obj):
    return sha(json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"),
                          allow_nan=False).encode())


def load(raw):
    def unique(items):
        d = dict(items)
        require(len(d) == len(items), "DUPLICATE_JSON_KEY")
        return d
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    require(isinstance(data, dict), "EXPECTED_OBJECT")
    return data


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def resolve(repo, day, number):
    require(re.fullmatch(r"[1-9]\d*", number), "RUN_ID")
    req = Request("https://api.github.com/repos/" + REPO + "/actions/runs/" + number,
                  headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"],
                           "Accept": "application/vnd.github+json"})
    with build_opener(NoRedirect()).open(req, timeout=25) as response:
        run = load(response.read())
    rev = verify_run(run, number)
    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args])
    folder = "edicoes/" + day
    path = folder + "/dados/edicao-" + day + ".json"
    git("merge-base", "--is-ancestor", rev, "HEAD")
    changes = git("diff", "--no-renames", "--name-only", rev, "HEAD", "--", "index.html", folder)
    require(changes.decode().splitlines() == [path], "UNEXPECTED_RELEASE_DIFF")
    return git("show", rev + ":" + path)


def verify_run(run, number):
    require(str(run.get("id")) == number and run.get("head_branch") == "main"
            and run.get("event") == "push" and run.get("status") == "completed"
            and run.get("conclusion") == "success"
            and run.get("path") == ".github/workflows/entressala-site-smoke.yml"
            and run.get("repository", {}).get("full_name") == REPO
            and re.fullmatch("[a-f0-9]{40}", run.get("head_sha", "")), "INVALID_SMOKE_RUN")
    return run["head_sha"]


def approved_data(repo, day, meta, raw, resolver):
    fields = PROOF.intersection(meta)
    if not fields:
        return raw, "BASE"
    require(fields == PROOF and meta["publicationVerification"] == "VERIFIED_PRODUCTION_SMOKE",
            "PARTIAL_PROOF")
    match = re.fullmatch(re.escape(RUN) + r"([1-9]\d*)", meta["publicationEvidence"])
    require(match, "EVIDENCE_URL")
    stamp = dt.datetime.fromisoformat(meta["publishedVerifiedAt"].replace("Z", "+00:00"))
    zone = dt.timezone(dt.timedelta(hours=-3))
    require(stamp.tzinfo and dt.date.fromisoformat(day) <= stamp.astimezone(zone).date()
            and stamp <= dt.datetime.now(zone) + dt.timedelta(minutes=1), "PROOF_TIME")
    initial = resolver(repo, day, match[1])
    original = load(initial)
    require(not PROOF.intersection(original), "CIRCULAR_PROOF")
    require(digest(original) == digest({k:v for k,v in meta.items() if k not in PROOF}),
            "EDITORIAL_MUTATION")
    return initial, "VERIFIED"


def inspect(repo, day, resolver=resolve):
    require(dt.date.fromisoformat(day).isoformat() == day, "INVALID_DATE")
    folder = repo / "edicoes" / day
    prefix = "/edicoes/" + day + "/"
    identity = "EC-" + day
    name = "dados/edicao-" + day + ".json"
    require(not any(p.is_symlink() for p in (repo/"edicoes", folder, repo/"index.html")), "SYMLINK")
    files = {}
    for p in sorted(folder.rglob("*")):
        require(not p.is_symlink(), "SYMLINK")
        if p.is_file():
            files[p.relative_to(folder).as_posix()] = sha(p.read_bytes())
    raw = (folder / name).read_bytes()
    m = load(raw)
    require(m.get("id") == m.get("editionId") == identity and m.get("date") == day
            and m.get("publicUrl") == SITE + prefix and m.get("brand") == "ENTRESSALA"
            and m.get("status") == "PUBLISHED" and m.get("qaPending") == [], "EDITION")
    require(len(m.get("features", []) + m.get("news", [])) >= 4 and len(m.get("highlights", [])) >= 2,
            "INVENTORY")
    approved, phase = approved_data(repo, day, m, raw, resolver)
    a = load((folder / "editorial_gate.json").read_bytes())
    v = load((folder / "visual_gate.json").read_bytes())
    ra, rv = a.pop("review"), v.pop("review")
    require(a["id"] == v["id"] == identity and a["channel"] == "revista"
            and v["template_version"] == TEMPLATE
            and ra["decision"] == rv["decision"] == "APPROVED"
            and ra["browser_commit"] == rv["browser_commit"]
            and re.fullmatch("[a-f0-9]{40}", ra["browser_commit"])
            and ra["browser_run_url"] == rv["browser_run_url"]
            and re.fullmatch(re.escape(RUN) + r"[1-9]\d*", ra["browser_run_url"]), "REVIEW")
    require(isinstance(v["email_units"], dict) and len(v["email_units"]) >= 3
            and a["cover_id"] in v["email_units"]
            and files["email-preview.html"] == rv["email_sha256"], "EMAIL")
    # Only the approved digest map uses the pre-smoke bytes. Every remote target
    # below is compared with its actual checked-out version, including the receipt.
    reviewed = dict(files)
    reviewed[name] = sha(approved)
    del reviewed["editorial_gate.json"]
    require(ra["package_sha256"] == digest(reviewed) and ra["metadata_sha256"] == digest(a), "COR05")
    del reviewed["visual_gate.json"]
    require(rv["package_sha256"] == digest(reviewed)
            and rv["metadata_sha256"] == digest({"cor09": v, "cor05": a}), "COR09")
    return phase, files


class HomeLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = set()

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.hrefs.add(dict(attrs).get("href"))


def extend(repo, day, targets, resolver=resolve):
    phase, files = inspect(repo, day, resolver)
    prefix = "/edicoes/" + day + "/"
    home = HomeLinks()
    home.feed((repo/"index.html").read_text(encoding="utf-8"))
    require(prefix in home.hrefs or SITE + prefix in home.hrefs, "HOME_LINK")
    target = type(targets[0])
    targets[0] = target("/", repo/"index.html", ("ENTRESSALA", prefix), True)
    known = {t.path for t in targets}
    for rel in files:
        p = repo/"edicoes"/day/rel
        if p not in known:
            route = prefix + quote(rel.removesuffix("index.html") if rel.endswith("/index.html") else rel)
            targets.append(target(route, p, (), True))
    require(len(targets) == len(files)+1 and len({t.route for t in targets}) == len(targets)
            and all(t.exact for t in targets), "INCOMPLETE_TARGETS")
    return phase
