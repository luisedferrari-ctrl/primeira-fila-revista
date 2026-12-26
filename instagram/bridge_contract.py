"""CORR-20261207-IG-PONTE: deterministic receipt validation, no I/O to publishers.
The agent must research facts and inspect photos; this checks completeness,
origin, candidate identity and persisted checkpoints, not factual truth.
"""
import hashlib, json, re
from datetime import datetime
from pathlib import Path
from social_qa import PUBLIC_PHOTOS_FROM
from editorial_origin import validate_origin_shape, validate_origin_membership, active_editions, inventory_key

EFFECTIVE = "2026-12-08"
SLOTS = ("09", "10", "11")
VERSION = "entressala-bridge-v1"
DECISIONS = {"SELECTED", "ALTERNATIVE", "REJECTED"}
OBJECTIVE = {"EXPIRED", "DUPLICATE", "OUT_OF_SCOPE", "ORIGIN_INVALID"}
RESEARCH = {"FACTS", "SERVICE", "IMAGE", "RIGHTS", "QUALITY"}
STAGES = {"SOURCE", "POLICY", "QUEUE", "HISTORY", "FACTS", "RIGHTS", "WRITE", "READBACK", "TIME_LIMIT"}

def require(ok, message):
    if not ok:
        raise ValueError("BRIDGE_RECEIPT: " + message)

def detail(value, minimum=20):
    return isinstance(value, str) and len(value.strip()) >= minimum

def https(value):
    from press_rights import https as valid
    return valid(value)

def inventory(root, edition):
    """Exact published universe; excluded origin entries still require a reason."""
    if "editions" in edition:
        return {inventory_key(edition, e["id"], *key.split(":", 1)): value
                for e in active_editions(edition) for key, value in inventory(root, e).items()}
    day = edition["date"]
    folder = Path(root) / "edicoes" / day
    data = json.loads((folder/"dados"/("edicao-"+day+".json")).read_text(encoding="utf-8"))
    result = {}
    for row in data.get("features", []) + data.get("news", []):
        if row.get("editorialStatus", "PUBLISHED") != "PUBLISHED":
            continue
        sid = row.get("id")
        rel = row.get("relativeUrl", "")
        slug = rel.removeprefix("./").removeprefix("materias/").removesuffix("index.html").rstrip("/")
        if not sid or not slug:
            raise ValueError("BRIDGE_RECEIPT: primary inventory identity absent")
        key = "article:"+slug
        require(key not in result, "duplicate primary")
        result[key] = {"title": row.get("title") or row.get("headline"),
                       "source": row.get("source"), "eligible": slug in edition["articles"]}
    # Retain actual primary files even if a malformed legacy manifest omits them.
    for slug in edition["articles"]:
        result.setdefault("article:"+slug, {"title":slug,"source":None,"eligible":True})
    for row in data.get("highlights", []):
        if row.get("editorialStatus") != "PUBLISHED":
            continue
        key = "highlight:"+row["id"]
        require(key not in result,"duplicate highlight")
        result[key] = {"title":row.get("title"),"source":row.get("source"),
                       "eligible":row["id"] in edition.get("highlights",{})}
    require(bool(result), "empty source inventory")
    return result

def timestamp(s, day, slot, *, final=False):
    try:
        dt = datetime.fromisoformat(s.replace("Z","+00:00"))
        from zoneinfo import ZoneInfo
        local = dt.astimezone(ZoneInfo("America/Sao_Paulo"))
        if dt.tzinfo is None or local.date().isoformat()!=day or slot not in SLOTS:
            return False
        if day < "2026-12-20":
            return 8 <= local.hour <= 12
        # STARTED may fire up to 15 minutes early. A longer investigation
        # may finish in the next hour, but never in the COR16 window.
        minute=local.hour*60+local.minute
        return int(slot)*60-15 <= minute < (720 if final else (int(slot)+1)*60)
    except (ValueError, AttributeError, TypeError):
        return False

def common(r, day, slot):
    require(isinstance(r,dict),"receipt object required")
    require(r.get("version")==VERSION and r.get("date")==day and r.get("slot")==slot and slot in SLOTS,"date/slot/version mismatch")
    # SOB_DEMANDA registra com honestidade a rodada pedida por Duda em conversa. Mesma janela e mesmas provas.
    require(r.get("origin") in ("AGENDADA","SOB_DEMANDA") and timestamp(r.get("at"),day,slot,final=r.get("status")!="STARTED"),"scheduled origin/timestamp absent")
    require(isinstance(r.get("attempt_id"),str) and re.fullmatch(r"[A-Za-z0-9_-]{8,100}",r["attempt_id"]), "attempt ID invalid")

def validate_start(r, day, slot):
    common(r,day,slot)
    require(r.get("status")=="STARTED","start not persisted")
    return True

def validate_final(r, start, day, slot, edition, items, candidate=None):
    validate_start(start,day,slot)
    common(r,day,slot)
    require(r["attempt_id"]==start["attempt_id"],"attempt differs from start")
    if day >= "2026-12-20":
        require(datetime.fromisoformat(r["at"].replace("Z","+00:00")) >=
                datetime.fromisoformat(start["at"].replace("Z","+00:00")), "final predates STARTED")
    status=r.get("status")
    require(status in {"READY","BLOCKED_EDITORIAL","BLOCKED_ACCESS"},"no terminal receipt")
    rows=r.get("evaluations")
    require(isinstance(rows,list),"evaluations missing")
    keys=[x.get("key") for x in rows if isinstance(x,dict)]
    require(len(keys)==len(rows) and len(set(keys))==len(keys) and set(keys)<=set(items),"unknown or duplicate inventory item")
    if status=="BLOCKED_ACCESS":
        if day >= PUBLIC_PHOTOS_FROM:
            require(r.get("stage") != "RIGHTS", "photo rights are not an access blocker")
        require(r.get("stage") in STAGES and detail(r.get("reason")),"concrete access/timeout blocker required")
        require(candidate is None and not r.get("candidate_id"),"access blocker cannot claim success")
        return status
    require(r.get("edition_id") in {e["id"] for e in active_editions(edition)}, "wrong latest edition")
    if "editions" in edition:
        require(r.get("edition_ids")==[e["id"] for e in active_editions(edition)],"wrong active edition inventory")
    require(set(keys)==set(items),"complete published inventory required")
    selected=[]
    priorities={}
    for row in rows:
        key=row["key"]; info=items[key]; decision=row.get("decision")
        require(decision in DECISIONS and detail(row.get("reason")), "specific evaluation required: "+key)
        sources=row.get("sources")
        require(isinstance(sources,list) and bool(sources) and all(https(u) for u in sources),"source evidence missing: "+key)
        if info["source"] and https(info["source"]):
            require(info["source"] in sources,"canonical factual source missing: "+key)
        if day >= "2026-12-20":
            priority=row.get("editorial_priority")
            require(priority in {"MAJOR_SHOW","OTHER"}, "editorial priority missing: "+key)
            if priority=="MAJOR_SHOW":
                require(detail(row.get("priority_evidence")), "major show scale evidence missing: "+key)
            priorities[key]=priority
        if decision=="SELECTED":
            require(info["eligible"],"ineligible selected origin")
            selected.append(key)
        if decision=="ALTERNATIVE":
            require(info["eligible"] and status=="READY","unexplored alternative cannot close a blocked cycle")
        if decision=="REJECTED":
            code=row.get("code")
            if day >= PUBLIC_PHOTOS_FROM:
                require(code != "RIGHTS","photo rights are not a rejection reason")
            require(code in OBJECTIVE|RESEARCH,"rejection code missing: "+key)
            if code=="ORIGIN_INVALID":
                require(not info["eligible"],"valid origin cannot be rejected as invalid")
            if code in RESEARCH:
                attempts=row.get("attempts")
                require(isinstance(attempts,list) and len(attempts)>=2 and all(isinstance(a,dict) and https(a.get("url")) and detail(a.get("finding")) for a in attempts),"two documented research attempts required: "+key)
    if status=="BLOCKED_EDITORIAL":
        require(not selected and candidate is None and not r.get("candidate_id"),"blocked receipt cannot claim candidate")
        return status
    require(len(selected)==1 and isinstance(candidate,dict),"exactly one selected candidate")
    if priorities and priorities[selected[0]]!="MAJOR_SHOW":
        require(not any(r["decision"]=="ALTERNATIVE" and priorities[r["key"]]=="MAJOR_SHOW" for r in rows),
                "major show alternative must be tried before other cultural content")
    validate_origin_membership(candidate,edition)
    kind,sid=validate_origin_shape(candidate)
    require(r.get("edition_id")==candidate.get("source_edition_id") and selected[0]==inventory_key(edition,candidate["source_edition_id"],kind,sid) and candidate.get("id")==r.get("candidate_id") and candidate.get("publish_local_date")==day,"selected item/ID/date differs from queue")
    require(candidate.get("approved") is True and candidate.get("eligibleForScheduling") is True,"candidate not eligible")
    # Compare the entire candidate except the subsequent legitimate QA review.
    snapshot=r.get("candidate_snapshot")
    actual={k:v for k,v in candidate.items() if k!="editorial_review"}
    require(isinstance(snapshot,dict) and snapshot==actual,"candidate differs from atomically persisted snapshot")
    return status

def git_blob(path):
    raw = path.read_bytes()
    return hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest()


def photo_revision(candidate, previous, final, day):
    """A later real slot can repair an unrendered original. Never rewrite earlier receipts."""
    from render_social import image_source_url
    from photo_check import FROM, proof
    fix = final.get("supersedes")
    require(day >= FROM and previous and isinstance(fix,dict), "orphan photo correction")
    old_path, old = previous
    prior = old["candidate_snapshot"]
    require(fix.get("final_blob")==git_blob(old_path) and fix.get("code")=="PHOTO_TECHNICAL"
            and re.fullmatch(r"[1-9][0-9]{5,19}",str(fix.get("failed_run_id",""))),
            "invalid photo correction evidence")
    require(old["candidate_id"]==candidate["id"] and validate_origin_shape(prior)==validate_origin_shape(candidate)
            and old["attempt_id"]!=final["attempt_id"] and old["slot"]<final["slot"]
            and datetime.fromisoformat(final["at"])>datetime.fromisoformat(old["at"]),
            "photo correction changed ID, subject or order")
    # Only image evidence and related credits can change in a technical correction.
    for key in set(prior) | set(candidate):
        if key not in {"slides", "factual_sources", "caption"}:
            require(prior.get(key)==candidate.get(key), "photo correction changed editorial fields")
    require(prior.get("slides") and candidate.get("slides"), "missing slides for photo correction")
    for slide in candidate["slides"]:
        proof(slide)
    def fingerprint(p):
        return [(image_source_url(s),{k:v for k,v in (s.get('photo_check') or {}).items() if k!='run_id'})
                for s in p['slides']]
    require(fingerprint(prior)!=fingerprint(candidate), "photo correction did not change file or proof")


def technical_revision(candidate, previous, final, day, root):
    fix=final.get("supersedes")
    code=fix.get("code") if isinstance(fix,dict) else None
    if code=="PHOTO_TECHNICAL":
        photo_revision(candidate,previous,final,day)
        return
    require(day >= "2026-12-20" and previous and code in {"VALIDATION_TECHNICAL","UNRENDERED_ALTERNATIVE"},
            "unsupported technical correction")
    old_path,old=previous
    prior=old["candidate_snapshot"]
    require(fix.get("final_blob")==git_blob(old_path) and
            re.fullmatch(r"[1-9][0-9]{5,19}",str(fix.get("failed_run_id",""))) and
            detail(fix.get("finding")), "invalid technical correction evidence")
    require(old["attempt_id"]!=final["attempt_id"] and old["slot"]<final["slot"] and
            datetime.fromisoformat(final["at"])>datetime.fromisoformat(old["at"]), "technical correction order")
    base=Path(root).parent
    if code=="UNRENDERED_ALTERNATIVE":
        require(prior["id"]!=candidate["id"] and
                (prior["source_edition_id"],validate_origin_shape(prior)) !=
                (candidate["source_edition_id"],validate_origin_shape(candidate)), "alternative must be a different subject and ID")
        require(not (base/"assets"/prior["id"]).exists(), "previous candidate already rendered")
        feed=base/"fila-publicavel.json"
        if feed.exists():
            require(not any(p.get("id")==prior["id"] for p in json.loads(feed.read_text())["posts"]), "previous candidate already packaged")
        hist=base/"image-history.json"
        if hist.exists():
            require(not any(v.get("post_id")==prior["id"] for v in json.loads(hist.read_text())["used_sources"].values()), "previous candidate already reserved")
        return
    require(prior["id"]==candidate["id"], "technical validation changed ID")
    require({k:v for k,v in prior.items() if k!="slides"}==
            {k:v for k,v in candidate.items() if k!="slides"}, "technical validation changed editorial fields")
    fields={"link_label","title","eyebrow","subtitle","cta_label","venue_label","ticket_label","date_label","city","subject_label","news_deck"}
    require(len(prior["slides"])==len(candidate["slides"]), "technical validation changed slides")
    for a,b in zip(prior["slides"],candidate["slides"]):
        require({k:v for k,v in a.items() if k not in fields}=={k:v for k,v in b.items() if k not in fields},
                "technical validation changed photo or subject")
    require(prior!=candidate,"technical validation correction changed nothing")


def check_current_media(root, candidate, day):
    from render_social import candidate_signature
    # First pass must have no media for the old candidate. On QA and retries only
    # media made from the current signature are admissible.
    base=Path(root).parent
    sig=candidate_signature(candidate)
    require(re.fullmatch('[A-Za-z0-9_-]{1,100}',candidate['id']), 'unsafe ID')
    folder=base/'assets'/candidate['id']
    if folder.exists():
        require((folder/'_source_hash.txt').is_file() and
                (folder/'_source_hash.txt').read_text().strip()==sig, "already rendered previous candidate")
    feed=base/'fila-publicavel.json'
    if feed.exists():
        for p in json.loads(feed.read_text())["posts"]:
            if p.get('publish_local_date')==day:
                require(p.get('id')==candidate['id'] and p.get('editorial_qa',{}).get('candidate_sha256')==sig,
                        "existing publication package conflicts with revision")


def require_ready(root, source_root, edition, manifest, day):
    """Called only after existing inspect_queue, in real preflight from 08/12.
    Fail closed on no receipt or snapshot mismatch. Never writes or publishes."""
    items=inventory(source_root,edition)
    candidates=[p for p in manifest["posts"] if p.get("publish_local_date")==day and p.get("approved") is True and p.get("eligibleForScheduling") is True]
    require(len(candidates)==1,"exactly one existing approved candidate required")
    candidate=candidates[0]
    receipt_dir=Path(root)/day
    passed=[]; errors=[]; previous=None; revised=False
    for slot in SLOTS:
        path=receipt_dir/(slot+"-final.json")
        if not path.exists():
            continue
        try:
            final=json.loads(path.read_text(encoding="utf-8"))
            if final.get("status")!="READY":
                continue
            start=json.loads((receipt_dir/(slot+"-start.json")).read_text(encoding="utf-8"))
            # Validate the full chain of immutable receipts. Only an explicit,
            # hash-linked technical successor may retire a previous READY.
            snapshot = final.get("candidate_snapshot")
            validate_final(final,start,day,slot,edition,items,snapshot)
            if "supersedes" in final:
                technical_revision(snapshot,previous,final,day,root)
                revised=True
                passed=[]
            elif previous:
                require(previous[1]["candidate_snapshot"]==snapshot, "conflicting READY snapshot")
            previous=(path,final)
            passed.append(slot)
        except (ValueError, OSError, KeyError, TypeError) as e:
            errors.append(str(e))
    require(bool(passed),"no valid READY receipt: "+("; ".join(errors) or "missing"))
    require(not errors,"conflicting/invalid READY receipt: "+"; ".join(errors))
    require(previous[1]["candidate_snapshot"]=={k:v for k,v in candidate.items() if k!="editorial_review"},
            "candidate differs from atomically persisted snapshot")
    if revised:
        check_current_media(root,candidate,day)
    return candidate["id"],passed
