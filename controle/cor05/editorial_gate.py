"""COR-05 v1: deterministic evidence check; never publishes or asserts factual truth.
All input paths are relative to the supplied package directory. No network calls."""
import argparse
import hashlib
import json
import math
import re
from pathlib import Path
from urllib.parse import urlsplit, unquote
from html.parser import HTMLParser
from PIL import Image
from html import unescape
from revista_rights import valid_editorial_rights, current_photos, attribution, PHOTO_KINDS
from editorial_origin import verified_permalinks

VERSION = "entressala-cor05-v1"
PHOTO = PHOTO_KINDS
ART = "authentic_artwork"
REVIEW_KEYS = ("facts", "rights", "subject", "visual", "service", "dedupe")
ALLOWED_LICENSE = re.compile(r"^(CC BY(?:-SA)?(?: [234]\.0)?|CC0(?: 1\.0)?|PUBLIC DOMAIN|DOMINIO PUBLICO|WRITTEN PERMISSION|PERMISSAO EDITORIAL)$", re.I)

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def digest(data):
    return hashlib.sha256(json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

def url_ok(s):
    if not isinstance(s,str):
        return False
    try:
        u=urlsplit(s)
        return u.scheme=="https" and bool(u.hostname) and not u.username and not u.password and not re.search(r"\s",s)
    except ValueError:
        return False

def nonblank(s,n=1):
    return isinstance(s,str) and len(s.strip())>=n

def legacy_rights_ok(rights, channel):
    return bool(ALLOWED_LICENSE.fullmatch(str(rights.get("license",""))) and nonblank(rights.get("holder"),3) and nonblank(rights.get("credit"),5) and url_ok(rights.get("evidence_url")) and channel in (rights.get("channels") or []) and nonblank(rights.get("checked_at")))

def local(root, name):
    if not nonblank(name) or "\\" in name:
        raise ValueError("INVALID_LOCAL_PATH")
    rel=Path(name)
    if rel.is_absolute() or ".." in rel.parts:
        raise ValueError("INVALID_LOCAL_PATH")
    p=root / rel
    if not p.resolve().is_relative_to(root.resolve()) or not p.is_file() or p.is_symlink():
        raise ValueError("LOCAL_FILE_MISSING_OR_UNSAFE")
    return p

class PageImages(HTMLParser):
    def __init__(self):
        super().__init__()
        self.sources=[]
        self.covers=[]
        self.invalid=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="img":
            src=a.get("src","")
            self.sources.append(src)
            if "data-entressala-cover" in a:
                self.covers.append(src)
            if a.get("srcset"):
                self.invalid.append("srcset must be checked in browser; use explicit src for this contract")
        elif tag=="source" and a.get("srcset"):
            self.invalid.append("picture source requires explicit src for this contract")

def page_images(root, path):
    p=local(root,path)
    parser=PageImages()
    parser.feed(p.read_text(encoding="utf-8"))
    for src in parser.sources:
        u=urlsplit(src)
        if u.scheme or u.netloc or not u.path or u.path.startswith("/"):
            raise ValueError("HOTLINK_OR_NONLOCAL_IMAGE")
        target=(p.parent/unquote(u.path)).resolve()
        if not target.is_relative_to(root.resolve()) or not target.is_file():
            raise ValueError("IMAGE_REFERENCE_MISSING")
    if parser.invalid:
        raise ValueError("UNSUPPORTED_IMAGE_REFERENCE")
    return p,parser

def appears(p, parser, root, asset, cover=False):
    srcs=parser.covers if cover else parser.sources
    target=local(root,asset).resolve()
    return any((p.parent/unquote(urlsplit(s).path)).resolve()==target for s in srcs)

def package_files(root, exclude=()):
    excluded=set(exclude)
    result={}
    for p in sorted(root.rglob("*")):
        if p.is_symlink():
            raise ValueError("PACKAGE_SYMLINK")
        if p.is_file():
            rel=p.relative_to(root).as_posix()
            if rel not in excluded:
                result[rel]=sha(p)
    return result

def check(packet, root, history=None, require_review=True):
    root=Path(root).resolve()
    errors=[]
    def bad(code,field):
        errors.append({"code":code,"field":field})
    if not isinstance(packet,dict):
        return {"version":VERSION,"verdict":"BLOCKED","errors":[{"code":"PACKET_INVALID","field":"packet"}]}
    if packet.get("version")!=VERSION:
        bad("VERSION","version")
    if not nonblank(packet.get("id")):
        bad("ID_MISSING","id")
    channel=packet.get("channel")
    if channel not in ("revista","regular"):
        bad("CHANNEL","channel")
    units=packet.get("units")
    if not isinstance(units,list) or not units:
        bad("EMPTY_DENOMINATOR","units")
        units=[]
    if any(not isinstance(u,dict) for u in units):
        bad("UNIT_INVALID","units")
        units=[u for u in units if isinstance(u,dict)]
    ids=[u.get("id") for u in units]
    if not all(nonblank(i) for i in ids) or len({str(i) for i in ids})!=len(ids):
        bad("UNIT_ID","units")
    actual=0
    cover=packet.get("cover_id")
    if not ids or cover not in ids or channel=="regular" and cover!=ids[0]:
        bad("COVER_REQUIRED","cover_id")
    source_hashes=set()
    final_hashes=set()
    page_cache={}
    def pages(path):
        if path not in page_cache:
            page_cache[path]=page_images(root,path)
        return page_cache[path]
    meta={}
    if channel=="revista":
        try:
            meta=json.loads(local(root,packet.get("edition_manifest")).read_text(encoding="utf-8"))
            if (meta.get("id") or meta.get("editionId"))!=packet.get("id"):
                bad("EDITION_ID","edition_manifest")
            if re.fullmatch(r'EC-20\d{2}-\d{2}-\d{2}',str(meta.get('id',''))) and meta['id'] >= 'EC-2026-12-10':
                highlights, exclusions = verified_permalinks(root,meta,True)
                published={h['id'] for h in meta.get('highlights',[]) if h.get('editorialStatus')=='PUBLISHED'}
                if exclusions or set(highlights)!=published:
                    bad('HIGHLIGHT_PERMALINKS','edition_manifest')
            items=meta.get("features",[])+meta.get("news",[])
            expected=[a["id"] for a in items]
            if not expected or len(expected)!=len(set(expected)) or set(ids)!=set(expected) or len(ids)!=len(expected):
                bad("DENOMINATOR_MISMATCH","units")
            expected_pages={}
            for a in items:
                rel=a.get("relativeUrl","")
                parsed=urlsplit(rel)
                if parsed.scheme or parsed.netloc or parsed.query or parsed.fragment or not re.fullmatch(r"(?:\./)?materias/[A-Za-z0-9_-]+/(?:index\.html)?",rel):
                    bad("ARTICLE_PATH","edition_manifest")
                    continue
                expected_pages[a["id"]]=rel.removeprefix("./").removesuffix("index.html")+"index.html"
            # Scan all article pages; no hidden hotlinks outside the selected photos.
            for path in [packet.get("index"),*expected_pages.values()]:
                pages(path)
            for u in units:
                if expected_pages.get(u.get("id"))!=u.get("page"):
                    bad("ARTICLE_MAPPING",str(u.get("id")))
        except Exception:
            bad("EDITION_INPUT_INVALID","edition_manifest")
    elif channel=="regular":
        try:
            meta=json.loads(local(root,packet.get("post_manifest")).read_text(encoding="utf-8"))
            if meta.get("id")!=packet.get("id") or not meta.get("caption") or not meta.get("source_article_url"):
                bad("POST_MAPPING","post_manifest")
            if not isinstance(meta.get("slides"),list) or ids!=[str(i+1) for i in range(len(meta["slides"]))]:
                bad("DENOMINATOR_MISMATCH","units")
            if not isinstance(history,dict) or not isinstance(history.get("used_sources"),dict):
                bad("HISTORY_MISSING","history")
        except Exception:
            bad("POST_INPUT_INVALID","post_manifest")
    current=current_photos(packet,meta)
    for u in units:
        label=str(u.get("id"))
        kind=u.get("kind")
        if not (nonblank(u.get("subject"),3) and nonblank(u.get("checked_at")) and isinstance(u.get("sources"),list) and u["sources"] and all(url_ok(s) for s in u["sources"])):
            bad("SOURCE_EVIDENCE",label)
        if u.get("class") not in ("event","radar","news") or not nonblank(u.get("service"),8):
            bad("SERVICE_EVIDENCE",label)
        if kind=="typography":
            if label==cover or channel=="regular":
                bad("COVER_OR_REGULAR_TYPOGRAPHY",label)
            attempts=u.get("attempts")
            if not (nonblank(u.get("reason"),15) and isinstance(attempts,list) and len(attempts)>=2 and all(nonblank(a,8) for a in attempts)):
                bad("SUBSTITUTION_NOT_DOCUMENTED",label)
            continue
        if kind not in PHOTO|{ART,"official_poster"}:
            bad("MEDIA_KIND",label)
            continue
        is_photo=kind in PHOTO or kind==ART and nonblank(u.get("artwork_reason"),20)
        if not is_photo and label==cover:
            bad("COVER_NOT_PHOTO",label)
        if kind==ART and not is_photo:
            bad("ARTWORK_EXCEPTION",label)
        rights=u.get("rights") if isinstance(u.get("rights"),dict) else {}
        needs_rights = not (current and kind in PHOTO)
        media_ok = not needs_rights or valid_editorial_rights(rights, channel, u, legacy_validator=legacy_rights_ok)
        if not media_ok:
            bad("RIGHTS_MISSING",label)
        if not (url_ok(u.get("source_url")) and nonblank(u.get("source_key"),5) and nonblank(u.get("depicts"),10) and u.get("subject_specific") is True and nonblank(u.get("context"),8)):
            bad("SUBJECT_OR_ORIGIN",label)
        if u.get("venue_photo") is True and u.get("venue_is_subject") is not True:
            bad("GENERIC_VENUE",label)
        if u.get("archive") is True and "arquivo" not in str(u.get("context","")).lower():
            bad("ARCHIVE_NOT_LABELED",label)
        try:
            src=local(root,u.get("source_file"))
            dst=local(root,u.get("final_file"))
            ds,df=sha(src),sha(dst)
            if ds!=u.get("source_sha256") or df!=u.get("final_sha256"):
                bad("HASH_MISMATCH",label)
            if ds in source_hashes or df in final_hashes:
                bad("DUPLICATE_IMAGE",label)
            source_hashes.add(ds);final_hashes.add(df)
            for file in (src,dst):
                with Image.open(file) as im:
                    im.verify()
            if channel=="regular":
                with Image.open(dst) as im:
                    if im.format!="JPEG" or im.size!=(1080,1350):
                        bad("SOCIAL_DIMENSIONS",label)
                hist=(history or {}).get("used_sources",{})
                prior=hist.get(u.get("source_key"))
                if prior and prior.get("post_id")!=packet.get("id"):
                    bad("HISTORICAL_SOURCE_REUSE",label)
                if any(isinstance(h,dict) and h.get("source_image_sha256")==ds and h.get("post_id")!=packet.get("id") for h in hist.values()):
                    bad("HISTORICAL_HASH_REUSE",label)
            elif channel=="revista":
                p,parser=pages(u.get("page"))
                if not appears(p,parser,root,u["final_file"]):
                    bad("PHOTO_NOT_IN_ARTICLE",label)
                if label==cover:
                    p,parser=pages(packet.get("index"))
                    if not appears(p,parser,root,u["final_file"],True):
                        bad("COVER_NOT_IN_HTML",label)
                credit = attribution(u)[0] if current and kind in PHOTO else rights.get("credit")
                if credit and credit not in unescape(p.read_text(encoding="utf-8")):
                    bad("CREDIT_NOT_IN_HTML",label)
            if is_photo and media_ok:
                actual+=1
        except Exception:
            bad("LOCAL_MEDIA_INVALID",label)
    # COR09 is prospective and revista-only; leave legacy and regular contracts untouched.
    if channel=="revista" and re.fullmatch(r'EC-20\d{2}-\d{2}-\d{2}',str(packet.get('id',''))) and packet['id'] >= 'EC-2026-12-10':
        try:
            from revista_visual import check_visual
            visual=check_visual(root,meta,packet,require_review,valid_editorial_rights,legacy_rights_ok)
            errors.extend(visual['errors'])
        except Exception as exc:
            bad('COR09_INPUT_INVALID',str(exc)[:240])
    # COR10 is a byte-exact template contract, independent from COR09.
    if channel=="revista" and re.fullmatch(r'EC-20\d{2}-\d{2}-\d{2}',str(packet.get('id',''))) and packet['id'] >= 'EC-2026-12-10':
        try:
            from revista_template import check_template
            errors.extend(check_template(root,meta,packet,require_review))
        except Exception as exc:
            bad('COR10_INPUT_INVALID',str(exc)[:240])
    minimum=math.ceil(len(units)*0.8)
    if actual<minimum:
        bad("PHOTO_RATIO","units")
    try:
        files=package_files(root,exclude=("editorial_gate.json",))
        package=digest(files)
    except Exception:
        bad("PACKAGE_INVALID","package")
        package=None
    packet_body={k:v for k,v in packet.items() if k!="review"}
    metadata=digest(packet_body)
    if require_review:
        review=packet.get("review") if isinstance(packet.get("review"),dict) else {}
        findings=review.get("findings") if isinstance(review.get("findings"),dict) else {}
        keys = REVIEW_KEYS
        if current and all(u.get("kind") in PHOTO | {"typography"} for u in units):
            keys = tuple(k for k in keys if k != "rights")
        if not (review.get("decision")=="APPROVED" and review.get("reviewer_type")=="assistant" and any(n in str(review.get("reviewer","")).lower() for n in ("chatgpt","claude")) and url_ok(review.get("evidence_url")) and nonblank(review.get("checked_at")) and all(nonblank(findings.get(k),15) for k in keys)):
            bad("REVIEW_MISSING","review")
        if review.get("package_sha256")!=package or review.get("metadata_sha256")!=metadata:
            bad("REVIEW_HASH_MISMATCH","review")
        if channel=="revista" and not (url_ok(review.get("browser_run_url")) and re.fullmatch(r"[a-f0-9]{40}",str(review.get("browser_commit","")))):
            bad("BROWSER_EVIDENCE_MISSING","review")
    return {"version":VERSION,"verdict":"BLOCKED" if errors else ("PASS_EVIDENCE_STRUCTURE" if require_review else "PASS_PREVIEW_STRUCTURE"),"id":packet.get("id"),"channel":channel,"photo_count":actual,"denominator":len(units),"minimum":minimum,"package_sha256":package,"metadata_sha256":metadata,"errors":errors,"limitation":"Structural gate only; check original sources, applicable non-photo permissions, visual review and actual browser run independently. Never a publishing authorization."}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--root",type=Path,required=True)
    ap.add_argument("--packet",type=Path,required=True)
    ap.add_argument("--history",type=Path)
    ap.add_argument("--preview",action="store_true")
    ap.add_argument("--out",type=Path)
    args=ap.parse_args()
    r=check(json.loads(args.packet.read_text(encoding="utf-8")),args.root,json.loads(args.history.read_text(encoding="utf-8")) if args.history else None,not args.preview)
    out=json.dumps(r,ensure_ascii=False,indent=2)
    print(out)
    if args.out:
        args.out.write_text(out,encoding="utf-8")
    return 1 if r["verdict"]=="BLOCKED" else 0
if __name__=="__main__":
    raise SystemExit(main())
