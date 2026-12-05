"""Documented editorial press-photo basis, distinct from a copyright license.
Offline structural checks; editor must actually inspect source and restrictions.
No publication API, no inference that any public post is licensed.
"""
from datetime import date, datetime
from urllib.parse import urlsplit
import re

BASIS = "OFFICIAL PRESS RELEASE"
TRANSFORM = "proportional resize only; no crop or overlays"

def nonblank(value,n):
    return isinstance(value,str) and len(value.strip())>=n

def https(value):
    try:
        u=urlsplit(value)
        return isinstance(value,str) and u.scheme=="https" and bool(u.hostname) and not u.username and not u.password and not re.search(r"\s",value)
    except (TypeError,ValueError,AttributeError):
        return False

def valid_press_basis(rights, *, channel, original_url, sources, credit, authentic):
    if not isinstance(rights,dict) or not authentic or rights.get("license")!=BASIS:
        return False
    release=rights.get("evidence_url")
    if not (https(release) and isinstance(sources,list) and release in sources
            and https(original_url) and rights.get("source_image_url")==original_url
            and isinstance(rights.get("channels"),list) and channel in rights["channels"]
            and nonblank(rights.get("distributor"),3)
            and nonblank(rights.get("release_id"),3)
            and nonblank(rights.get("source_credit"),3)
            and nonblank(rights.get("credit"),5) and rights["credit"]==credit
            and rights["source_credit"].casefold() in credit.casefold()
            and nonblank(rights.get("distribution_evidence"),20)
            and nonblank(rights.get("asset_link_evidence"),20)
            and nonblank(rights.get("basis_note"),60)
            and rights.get("source_is_official_press_material") is True
            and rights.get("editorial_dissemination_supported") is True
            and rights.get("express_permission") is False
            and rights.get("editorial_only") is True
            and rights.get("restriction_conflict") is False
            and rights.get("photo_transform")==TRANSFORM):
        return False
    try:
        published=date.fromisoformat(rights["published_on"])
        checked=datetime.fromisoformat(rights["checked_at"].replace("Z","+00:00"))
        if checked.tzinfo is None or checked.utcoffset() is None or published>checked.date():
            return False
    except (KeyError,ValueError,TypeError,AttributeError):
        return False
    return True
