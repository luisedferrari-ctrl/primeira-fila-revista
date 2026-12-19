"""COR23: verify a draft using the production validators before committing READY.
Read-only with respect to the repository and publication destinations.
"""
import argparse
import json
import shutil
import tempfile
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from bridge_contract import require_ready
from pipeline_preflight import latest_edition, inspect_queue
from render_social import (candidate_signature, check_image_uniqueness, image_key,
                           prior_source_hash, load_image_history, get_font,
                           draw_news_first_card, image_source_url)
from photo_check import proof

def check_draft(root, source, final, day, run_layout=True):
    from bridge_contract import SLOTS
    from PIL import Image
    if final.get("date") != day or final.get("slot") not in SLOTS or final.get("status") != "READY":
        raise ValueError("COR23_WRONG_DRAFT_DATE_OR_STATE")
    p = final["candidate_snapshot"]
    if "editorial_review" in p or p["publish_local_date"] != day:
        raise ValueError("COR23_DRAFT_MUST_BE_UNREVIEWED")
    queue = json.loads((root/"fila-editorial.json").read_text())
    prior = [x for x in queue["posts"] if x.get("publish_local_date")==day]
    if prior:
        if len(prior)!=1 or not final.get("supersedes") or prior[0].get("editorial_review"):
            raise ValueError("COR23_EXISTING_CANDIDATE_NO_SAFE_REVISION")
        old_finals=[json.loads(x.read_text()) for x in sorted((root/"ponte"/day).glob("*-final.json"))]
        old_ready=[f for f in old_finals if f.get("status")=="READY"]
        if not old_ready or old_ready[-1]["candidate_snapshot"]!=prior[0]:
            raise ValueError("COR23_EXISTING_SNAPSHOT_MISMATCH")
        if (root/"assets"/prior[0]["id"]).exists() or (root/"assets"/p["id"]).exists():
            raise ValueError("COR23_EXISTING_RENDER")
        feed = root/"fila-publicavel.json"
        if feed.exists() and any(x.get("publish_local_date")==day for x in json.loads(feed.read_text())["posts"]):
            raise ValueError("COR23_EXISTING_PACKAGE")
    queue["posts"] = [x for x in queue["posts"] if x.get("publish_local_date")!=day]+[p]
    ed = latest_edition(source, day)
    inspect_queue(queue, ed, day)
    history = json.loads((root/"image-history.json").read_text())
    known = check_image_uniqueness(queue, history)
    hashes=set()
    for n, slide in enumerate(p["slides"],1):
        digest=proof(slide)["sha256"]
        if digest in hashes or prior_source_hash(known,digest,image_key(slide),p["id"]):
            raise ValueError("COR23_DUPLICATE_ORIGINAL")
        hashes.add(digest)
        # Geometry only: no visual approval, no asset write, no external requests.
        if run_layout:
            draw_news_first_card(Image.new("RGB",(1080,1350)),p,slide,n,len(p["slides"]),get_font)
    with tempfile.TemporaryDirectory() as tmp:
        receipts=Path(tmp)/"ponte"/day
        shutil.copytree(root/"ponte"/day, receipts)
        target=receipts/(final["slot"]+"-final.json")
        if target.exists():
            raise ValueError("COR23_FINAL_ALREADY_EXISTS")
        target.write_text(json.dumps(final,ensure_ascii=False),encoding="utf-8")
        # Mirror relevant immutable audit evidence. No repository write.
        for name in ("fila-publicavel.json","image-history.json"):
            if (root/name).exists():
                shutil.copyfile(root/name, Path(tmp)/name)
        require_ready(receipts.parent,source,ed,queue,day)
    return p["id"],candidate_signature(p)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--draft",type=Path,required=True)
    ap.add_argument("--source-root",type=Path,default=Path("canonical-source"))
    ap.add_argument("--root",type=Path,default=Path("instagram"))
    args=ap.parse_args()
    day=datetime.now(ZoneInfo("America/Sao_Paulo")).date().isoformat()
    final=json.loads(args.draft.read_text(encoding="utf-8"))
    if args.draft.parent.name!=day or not args.draft.name.startswith(final["slot"]+"-"):
        raise ValueError("COR23_WRONG_DRAFT_PATH")
    ident,digest=check_draft(args.root,args.source_root,final,day)
    print("COR23_DRAFT_VALID",ident,digest,"SCHEMA_ORIGIN_SERVICE_LAYOUT_DEDUPE_RECEIPT_ONLY")

if __name__=="__main__":
    main()
