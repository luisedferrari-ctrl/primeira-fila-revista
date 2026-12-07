"""CORR-20261207-IG-PONTE: deterministic receipt validation, no I/O to publishers.
The agent must research facts and inspect photos; this checks completeness,
origin, candidate identity and persisted checkpoints, not factual truth.
"""
import json, re
from datetime import date, datetime
from pathlib import Path
from editorial_origin import validate_origin_shape, validate_origin_membership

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

def timestamp(s, day, slot):
    try:
        dt = datetime.fromisoformat(s.replace("Z","+00:00"))
        from zoneinfo import ZoneInfo
        local = dt.astimezone(ZoneInfo("America/Sao_Paulo"))
        return dt.tzinfo is not None and local.date().isoformat()==day and 8 <= local.hour <= 12
    except (ValueError, AttributeError, TypeError):
        return False

def common(r, day, slot):
    require(isinstance(r,dict),"receipt object required")
    require(r.get("version")==VERSION and r.get("date")==day and r.get("slot")==slot and slot in SLOTS,"date/slot/version mismatch")
    require(r.get("origin")=="AGENDADA" and timestamp(r.get("at"),day,slot),"scheduled origin/timestamp absent")
    require(date.fromisoformat(day).weekday()<5,"not a regular day")
    require(isinstance(r.get("attempt_id"),str) and re.fullmatch(r"[A-Za-z0-9_-]{8,100}",r["attempt_id"]), "attempt ID invalid")

def validate_start(r, day, slot):
    common(r,day,slot)
    require(r.get("status")=="STARTED","start not persisted")
    return True

def validate_final(r, start, day, slot, edition, items, candidate=None):
    validate_start(start,day,slot)
    common(r,day,slot)
    require(r["attempt_id"]==start["attempt_id"],"attempt differs from start")
    status=r.get("status")
    require(status in {"READY","BLOCKED_EDITORIAL","BLOCKED_ACCESS"},"no terminal receipt")
    rows=r.get("evaluations")
    require(isinstance(rows,list),"evaluations missing")
    keys=[x.get("key") for x in rows if isinstance(x,dict)]
    require(len(keys)==len(rows) and len(set(keys))==len(keys) and set(keys)<=set(items),"unknown or duplicate inventory item")
    if status=="BLOCKED_ACCESS":
        require(r.get("stage") in STAGES and detail(r.get("reason")),"concrete access/timeout blocker required")
        require(candidate is None and not r.get("candidate_id"),"access blocker cannot claim success")
        return status
    require(r.get("edition_id")==edition["id"],"wrong latest edition")
    require(set(keys)==set(items),"complete published inventory required")
    selected=[]
    for row in rows:
        key=row["key"]; info=items[key]; decision=row.get("decision")
        require(decision in DECISIONS and detail(row.get("reason")), "specific evaluation required: "+key)
        sources=row.get("sources")
        require(isinstance(sources,list) and bool(sources) and all(https(u) for u in sources),"source evidence missing: "+key)
        if info["source"] and https(info["source"]):
            require(info["source"] in sources,"canonical factual source missing: "+key)
        if decision=="SELECTED":
            require(info["eligible"],"ineligible selected origin")
            selected.append(key)
        if decision=="ALTERNATIVE":
            require(info["eligible"] and status=="READY","unexplored alternative cannot close a blocked cycle")
        if decision=="REJECTED":
            code=row.get("code")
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
    validate_origin_membership(candidate,edition)
    kind,sid=validate_origin_shape(candidate)
    require(selected[0]==kind+":"+sid and candidate.get("id")==r.get("candidate_id") and candidate.get("publish_local_date")==day,"selected item/ID/date differs from queue")
    require(candidate.get("approved") is True and candidate.get("eligibleForScheduling") is True,"candidate not eligible")
    # Compare the entire candidate except the subsequent legitimate QA review.
    snapshot=r.get("candidate_snapshot")
    actual={k:v for k,v in candidate.items() if k!="editorial_review"}
    require(isinstance(snapshot,dict) and snapshot==actual,"candidate differs from atomically persisted snapshot")
    return status

def require_ready(root, source_root, edition, manifest, day):
    """Called only after existing inspect_queue, in real preflight from 08/12.
    Fail closed on no receipt or snapshot mismatch. Never writes or publishes."""
    items=inventory(source_root,edition)
    candidates=[p for p in manifest["posts"] if p.get("publish_local_date")==day and p.get("approved") is True and p.get("eligibleForScheduling") is True]
    require(len(candidates)==1,"exactly one existing approved candidate required")
    candidate=candidates[0]
    receipt_dir=Path(root)/day
    passed=[]; errors=[]
    for slot in SLOTS:
        path=receipt_dir/(slot+"-final.json")
        if not path.exists():
            continue
        try:
            final=json.loads(path.read_text(encoding="utf-8"))
            if final.get("status")!="READY":
                continue
            start=json.loads((receipt_dir/(slot+"-start.json")).read_text(encoding="utf-8"))
            validate_final(final,start,day,slot,edition,items,candidate)
            passed.append(slot)
        except (ValueError, OSError, KeyError, TypeError) as e:
            errors.append(str(e))
    require(bool(passed),"no valid READY receipt: "+("; ".join(errors) or "missing"))
    require(not errors,"conflicting/invalid READY receipt: "+"; ".join(errors))
    return candidate["id"],passed
