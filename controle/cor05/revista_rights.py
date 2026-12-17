"""Photo attribution and the legacy contract for archives and other media."""
import re
from datetime import datetime
from urllib.parse import urlsplit

from press_rights import BASIS, valid_press_basis

PRESS_TERMS = 'EDITORIAL USE TERMS'

def nonblank(v, n):
    return isinstance(v, str) and len(v.strip()) >= n

def url_ok(v):
    try:
        p = urlsplit(v or '')
        return isinstance(v, str) and p.scheme == 'https' and bool(p.hostname) and not p.username and not p.password and not re.search(r'\s', v)
    except (TypeError, ValueError, AttributeError):
        return False

PHOTO_KINDS = frozenset(("photo", "authorized_photo"))
PHOTO_POLICY_DAY = "2026-12-17"


def current_photos(packet, meta=None):
    """Use the issue or post date, never the runtime clock when replaying archives."""
    ident = str(packet.get("id", ""))
    if re.fullmatch(r"EC-20[0-9]{2}-[0-9]{2}-[0-9]{2}", ident):
        return ident[3:] >= PHOTO_POLICY_DAY
    if packet.get("channel") == "regular":
        day = (meta or {}).get("publish_local_date", "")
        if day:
            return day >= PHOTO_POLICY_DAY
        match = re.match(r"ENTRESSALA-IG-([0-9]{8})-", ident)
        return bool(match and match[1] >= PHOTO_POLICY_DAY.replace("-", ""))
    return False


def attribution(unit):
    """Prefer the supplied byline. A source label never identifies a guessed author."""
    legacy = unit.get("rights")
    legacy = legacy if isinstance(legacy, dict) else {}
    if unit.get("kind") not in PHOTO_KINDS:
        return legacy.get("credit"), legacy.get("evidence_url")
    source = unit.get("source_page_url") or unit.get("source_url")
    byline = unit.get("credit") or legacy.get("credit")
    if not nonblank(byline, 1):
        byline = "Fonte: " + (urlsplit(source).hostname if url_ok(source) else "origem da foto")
    # Older packages used evidence_url as the public link. Keep their exact HTML.
    if not unit.get("source_page_url") and url_ok(legacy.get("evidence_url")):
        source = legacy["evidence_url"]
    return byline, source


def valid_editorial_rights(rights, channel, unit, *, legacy_validator):
    if not isinstance(rights, dict):
        return False
    if rights.get('license') == BASIS:
        return (channel == 'revista' and unit.get('source_sha256') == unit.get('final_sha256')
                and valid_press_basis(rights, channel=channel, original_url=unit.get('source_url'), sources=unit.get('sources'), credit=rights.get('credit'), authentic=unit.get('kind') in ('photo','authorized_photo')))
    if rights.get('license') != PRESS_TERMS:
        return legacy_validator(rights, channel)
    if channel != 'revista' or unit.get('kind') not in ('photo', 'authorized_photo'):
        return False
    try:
        checked = datetime.fromisoformat(str(rights.get('checked_at', '')).replace('Z', '+00:00'))
    except ValueError:
        return False
    if not (nonblank(rights.get('holder'), 3) and nonblank(rights.get('credit'), 5)
            and url_ok(rights.get('evidence_url')) and url_ok(unit.get('source_url'))
            and isinstance(rights.get('channels'), list) and 'revista' in rights['channels']
            and nonblank(rights.get('terms_excerpt'), 12)
            and nonblank(rights.get('terms_scope'), 12)
            and rights.get('terms_reviewed') is True
            and rights.get('republication_allowed') is True
            and rights.get('restriction_conflict') is False
            and checked.tzinfo is not None):
        return False
    if unit.get('source_sha256') != unit.get('final_sha256') and rights.get('adaptation_allowed') is not True:
        return False
    return True
