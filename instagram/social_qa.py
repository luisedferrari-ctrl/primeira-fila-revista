"""Shared ENTRESSALA social editorial criteria; deterministic, never publishes."""
import hashlib
import math
import re
from datetime import datetime, timedelta
from urllib.parse import urlsplit

VERSION = "entressala-social-qa-v2.0"
EFFECTIVE_DATE = "2026-11-30"
PUBLIC_PHOTOS_FROM = "2026-12-17"
REQUIRED_REVIEW = (
    "facts_checked", "rights_evidence_checked", "subject_match_checked",
    "visual_mobile_checked", "caption_checked", "dedupe_checked",
    "editorial_appeal_checked", "authenticity_checked",
)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def sha_ok(value):
    return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value) is not None

def visual_issues(kinds):
    """Normalized kinds: photo, artwork (only justified authentic subject),
    poster, text, synthetic, invalid. Never waive the denominator."""
    issues=[]
    if not kinds or kinds[0] not in ("photo", "artwork"):
        issues.append(("COVER_NOT_AUTHENTIC", "slides[0]", "Capa sem fotografia autentica pertinente ou obra autentica justificada."))
    count=sum(k in ("photo","artwork") for k in kinds)
    minimum=(4*len(kinds)+4)//5
    if not kinds or count<minimum:
        issues.append(("PHOTO_RATIO", "slides", f"Midia autentica pertinente: {count}/{len(kinds)}; minimo {minimum}."))
    if any(k in ("synthetic","invalid") for k in kinds):
        issues.append(("MEDIA_INVALID", "slides", "Midia sintetica ou tipo nao permitido."))
    return issues

def nonblank(value, n):
    return isinstance(value,str) and len(value.strip())>=n

def https_url(value):
    if not isinstance(value,str) or re.search(r"\s",value):
        return False
    try:
        u=urlsplit(value)
        return u.scheme=="https" and bool(u.hostname) and not u.username and not u.password
    except ValueError:
        return False

def review_issues(review, media_hashes, caption, now, *, photos_only=False):
    """Same receipt for both social channels. Presence of a receipt is not proof
    of factual truth, rights, or actual visual inspection."""
    issues=[]
    fields = tuple(k for k in REQUIRED_REVIEW if not (photos_only and k == "rights_evidence_checked"))
    review=review if isinstance(review,dict) else {}
    findings=review.get("findings") if isinstance(review.get("findings"),dict) else {}
    if (review.get("reviewer_type")!="assistant"
        or not nonblank(review.get("reviewer"),4)
        or not any(n in review["reviewer"].casefold() for n in ("chatgpt", "claude"))
        or review.get("decision")!="APPROVED"
        or not https_url(review.get("evidence_url"))
        or any(review.get(k) is not True for k in fields)
        or any(not nonblank(findings.get(k),15) for k in fields)):
        issues.append(("REVIEW_MISSING","editorial_review","Segunda passagem editorial real com observacoes e evidencias obrigatoria."))
    try:
        checked=datetime.fromisoformat(review["checked_at"].replace("Z","+00:00"))
        if checked.tzinfo is None or not timedelta()<=now-checked<=timedelta(hours=48):
            raise ValueError("stale")
    except (KeyError,ValueError,TypeError,AttributeError):
        issues.append(("REVIEW_STALE","editorial_review.checked_at","Revisao sem horario valido ou fora da janela de 48 horas."))
    if (not media_hashes or any(not sha_ok(h) for h in media_hashes)
        or review.get("reviewed_media_sha256")!=media_hashes
        or not isinstance(caption,str) or not caption
        or review.get("reviewed_caption_sha256")!=sha(caption.encode("utf-8"))):
        issues.append(("REVIEW_CONTENT_MISMATCH","editorial_review","Revisao nao corresponde aos arquivos e legenda finais."))
    return issues

def prior_source_hash(history, digest, own_key=None, own_id=None):
    """Return conflicting registry key; allow only the same regular slot on retry."""
    if not sha_ok(digest):
        raise ValueError("Missing original-source SHA-256")
    for key, row in history.items():
        if not isinstance(row,dict):
            continue
        if row.get("source_image_sha256")==digest:
            if key==own_key and row.get("post_id")==own_id:
                continue
            return key
    return None
