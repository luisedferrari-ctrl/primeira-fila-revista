"""COR09 revista-only deterministic visual evidence checks. No network or publishing.
A structural PASS is never an aesthetic or copyright approval."""
import hashlib
import json
import math
import re
from pathlib import Path
from revista_rights import current_photos, attribution, PHOTO_KINDS
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote

VERSION = "entressala-cor09-v2"
FINDINGS = ("cover", "density_rhythm", "hierarchy", "image_quality", "mobile", "desktop", "email", "email_rights")
PHOTO = {"photo", "authorized_photo", "authentic_artwork"}
SITE = "https://primeira-fila-revista.pages.dev"

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def digest(v):
    return hashlib.sha256(json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

def text(v,n=1):
    return isinstance(v,str) and len(v.strip()) >= n

def url(v):
    try:
        p=urlsplit(v)
        return p.scheme=="https" and bool(p.hostname) and not p.username and not p.password and not re.search(r"\s",v)
    except (TypeError,ValueError,AttributeError):
        return False

def file(root,rel):
    if not text(rel) or "\\" in rel or Path(rel).is_absolute() or ".." in Path(rel).parts:
        raise ValueError("unsafe relative file")
    p=root/rel
    if not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(root.resolve()):
        raise ValueError("missing or unsafe file "+str(rel))
    return p

class Cards(HTMLParser):
    """Collect images and text only within the owning card, without trusting CSS flags."""
    VOID={"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}
    def __init__(self, attribute):
        super().__init__(convert_charrefs=True)
        self.attribute=attribute
        self.stack=[]
        self.cards={}
        self.links=[]
        self.all_images=[]
        self.duplicates=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        owner=self.stack[-1][1] if self.stack else None
        if self.attribute in a:
            owner=a[self.attribute]
            if not owner or owner in self.cards: self.duplicates.append(owner)
            self.cards.setdefault(owner,{"images":[],"text":[],"links":[]})
        if tag=="a" and a.get("href"):
            self.links.append(a["href"])
            if owner: self.cards[owner]["links"].append(a["href"])
        if tag=="img":
            self.all_images.append(a)
            if owner: self.cards[owner]["images"].append(a)
        if tag not in self.VOID: self.stack.append((tag,owner))
    def handle_startendtag(self,tag,attrs):
        self.handle_starttag(tag,attrs)
        if tag not in self.VOID: self.handle_endtag(tag)
    def handle_endtag(self,tag):
        for i in range(len(self.stack)-1,-1,-1):
            if self.stack[i][0]==tag:
                del self.stack[i:]
                break
    def handle_data(self,data):
        if self.stack and self.stack[-1][1]:
            self.cards[self.stack[-1][1]]["text"].append(data)

def same_local(root,src,path):
    try:
        p=urlsplit(src)
        return not p.scheme and not p.netloc and not p.path.startswith("/") and file(root,unquote(p.path)).resolve()==file(root,path).resolve()
    except (TypeError,ValueError,AttributeError):
        return False

def check_visual(root, meta, packet, require_review, rights_validator, legacy_validator):
    from PIL import Image
    root=Path(root).resolve()
    errors=[]
    def bad(code,field): errors.append({"code":"COR09_"+code,"field":str(field)})
    v=json.loads(file(root,"visual_gate.json").read_text(encoding="utf-8"))
    if v.get("version")!=VERSION or v.get("id")!=packet.get("id"): bad("IDENTITY","visual_gate.json")
    rows=meta.get("features",[])+meta.get("news",[])+meta.get("highlights",[])
    ids=[a["id"] for a in rows]
    main={u["id"]:u for u in packet["units"]}
    expected_main={a["id"] for a in meta.get("features",[])+meta.get("news",[])}
    highlight_rows=meta.get("highlights",[])
    expected_highlights={a["id"] for a in highlight_rows}
    hrows=v.get("highlights",[])
    if not isinstance(hrows,list): raise ValueError("highlights must be a list")
    extra={u["id"]:u for u in hrows}
    if len(ids)!=len(set(ids)) or not ids or len(main)!=len(packet["units"]) or set(main)!=expected_main or len(extra)!=len(hrows) or set(extra)!=expected_highlights or set(main)&set(extra) or set(main)|set(extra)!=set(ids):
        bad("DENOMINATOR","features+news+highlights")
    cards=Cards("data-entressala-unit")
    cards.feed(file(root,packet["index"]).read_text(encoding="utf-8"))
    if cards.duplicates or set(cards.cards)!=set(ids): bad("CARD_MAPPING","index")
    current = current_photos(packet)
    count=0
    approved={}
    hashes=set()
    for ident,u in {**main,**extra}.items():
        card=cards.cards.get(ident,{})
        kind=u.get("kind")
        if kind not in PHOTO:
            if ident==packet.get("cover_id"): bad("COVER_NOT_PHOTO",ident)
            if not text(u.get("reason"),15) or not isinstance(u.get("attempts"),list) or len(u["attempts"])<2 or not all(text(a,8) for a in u["attempts"]): bad("EXCEPTION_UNDOCUMENTED",ident)
            continue
        if kind=="authentic_artwork" and not text(u.get("artwork_reason"),20):
            bad("ARTWORK_EXCEPTION",ident); continue
        r=u.get("rights",{})
        if not (current and kind in PHOTO_KINDS):
            if not rights_validator(r,"revista",u,legacy_validator=legacy_validator):
                bad("RIGHTS",ident); continue
        if not (url(u.get("source_url")) and text(u.get("source_key"),5) and text(u.get("depicts"),10) and u.get("subject_specific") is True and text(u.get("context"),8)) or u.get("venue_photo") is True and u.get("venue_is_subject") is not True:
            bad("ORIGIN",ident); continue
        if ident in extra and not (isinstance(u.get("sources"),list) and u["sources"] and all(url(s) for s in u["sources"]) and text(u.get("checked_at")) and next(a["source"] for a in highlight_rows if a["id"]==ident) in u["sources"]):
            bad("FACTUAL_SOURCE",ident); continue
        if u.get("archive") is True and ("arquivo" not in str(u.get("context","")).lower() or not text(u.get("archive_reason"),20)):
            bad("ARCHIVE_JUSTIFICATION",ident); continue
        try:
            source=file(root,u["source_file"]); final=file(root,u["final_file"])
            ds,df=sha(source),sha(final)
            if ds!=u.get("source_sha256") or df!=u.get("final_sha256"): bad("HASH",ident); continue
            if ds in hashes or df in hashes: bad("DUPLICATE",ident); continue
            hashes.update({ds,df})
            for p in (source,final):
                with Image.open(p) as im: im.verify()
        except Exception:
            bad("IMAGE_BYTES",ident); continue
        matches=[a for a in card.get("images",[]) if same_local(root,a.get("src",""),u["final_file"]) and not ("hidden" in a or a.get("aria-hidden")=="true") and text(a.get("alt"),4)]
        if len(matches)!=1 or (ident==packet.get("cover_id") and "data-entressala-cover" not in matches[0]):
            bad("CARD_IMAGE",ident); continue
        if attribution(u)[0] not in " ".join(card.get("text",[])):
            bad("CARD_CREDIT",ident); continue
        approved[ident]=u
        count+=1
    # COR09.1: independent coverage, never compensate a missing main story
    # with surplus highlight photos. Keep the original global floor.
    main_count=len(expected_main & approved.keys())
    highlight_count=len(expected_highlights & approved.keys())
    main_minimum=len(expected_main)
    highlight_minimum=(9*len(expected_highlights)+9)//10
    minimum=max(math.ceil(.8*len(ids)),main_minimum+highlight_minimum)
    if main_count<main_minimum: bad("MAIN_PHOTO_RATIO",f"{main_count}/{main_minimum}; 100% required")
    if highlight_count<highlight_minimum: bad("HIGHLIGHT_PHOTO_RATIO",f"{highlight_count}/{len(expected_highlights)}; min {highlight_minimum}")
    if count<minimum: bad("PHOTO_RATIO",f"{count}/{len(ids)}; min {minimum}")
    # Planning target, not permission to manufacture or drop stories.
    if len(ids)<13 and not text(v.get("density_target_note"),40):
        bad("DENSITY_TARGET_NOTE","fewer than 13 legitimate editorial units; specific explanation required")
    email=file(root,"email-preview.html")
    mail=Cards("data-entressala-email-unit")
    mail.feed(email.read_text(encoding="utf-8"))
    edition=SITE+"/edicoes/"+packet["id"][3:]+"/"
    if edition not in mail.links or mail.duplicates or len(mail.cards)<3 or packet.get("cover_id") not in mail.cards:
        bad("EMAIL_STRUCTURE","cover + 2 secondary cards and edition link")
    email_units=v.get("email_units",{})
    if set(mail.cards)!=set(email_units) or len(mail.all_images)!=len(mail.cards): bad("EMAIL_MAPPING","email_units")
    require_email_rights = not current
    for ident,card in mail.cards.items():
        u=approved.get(ident)
        if not u:
            bad("EMAIL_UNAPPROVED_IMAGE",ident); continue
        if not current or u.get("kind") not in PHOTO_KINDS:
            require_email_rights = True
            if not text(email_units.get(ident),30): bad("EMAIL_RIGHTS_BASIS",ident)
        src=edition+u["final_file"]
        if len(card["images"])!=1 or card["images"][0].get("src")!=src or not text(card["images"][0].get("alt"),4) or attribution(u)[0] not in " ".join(card["text"]):
            bad("EMAIL_IMAGE_OR_CREDIT",ident)
    # No self-referential review digest; COR05 review is emitted after COR09 review.
    files={p.relative_to(root).as_posix():sha(p) for p in sorted(root.rglob("*")) if p.is_file() and not p.is_symlink() and p.name not in {"editorial_gate.json","visual_gate.json"}}
    package=digest(files)
    metadata=digest({"cor09":{k:x for k,x in v.items() if k!="review"},"cor05":{k:x for k,x in packet.items() if k!="review"}})
    if require_review:
        review=v.get("review",{})
        fields = FINDINGS if require_email_rights else tuple(k for k in FINDINGS if k != "email_rights")
        if not (review.get("decision")=="APPROVED" and review.get("reviewer_type")=="assistant" and any(n in str(review.get("reviewer","")).lower() for n in ("chatgpt","claude")) and text(review.get("checked_at")) and url(review.get("browser_run_url")) and re.fullmatch(r"[a-f0-9]{40}",str(review.get("browser_commit",""))) and all(url(review.get(k)) for k in ("mobile_screenshot_url","desktop_screenshot_url","email_screenshot_url")) and all(text(review.get("findings",{}).get(k),30) for k in fields)):
            bad("AESTHETIC_REVIEW","actual screenshot review required")
        if review.get("package_sha256")!=package or review.get("metadata_sha256")!=metadata or review.get("email_sha256")!=sha(email): bad("REVIEW_HASH","package, metadata, email")
    return {"version":VERSION,"errors":errors,"verdict":"BLOCKED" if errors else "PASS_STRUCTURE_ONLY","photo_count":count,"denominator":len(ids),"minimum":minimum,"main_photo_count":main_count,"main_denominator":len(expected_main),"main_minimum":main_minimum,"highlight_photo_count":highlight_count,"highlight_denominator":len(expected_highlights),"highlight_minimum":highlight_minimum,"planning_photo_target":13,"email_photo_count":len(mail.cards),"email_photo_target":4,"package_sha256":package,"metadata_sha256":metadata,"email_sha256":sha(email)}
