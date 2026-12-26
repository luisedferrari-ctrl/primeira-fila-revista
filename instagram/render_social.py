#!/usr/bin/env python3
"""Render ENTRESSALA's photographic Instagram carousels (never synthetic photos).

Requires: pillow, requests. Run on GitHub Actions; images fetched from Wikimedia Commons,
not baked into this repository. A bad fetch or invalid media stops publication output.
"""
import argparse
import base64
import hashlib
import io
import math
from email.utils import parsedate_to_datetime
import json
import os
import pathlib
import re
import textwrap
import time
import unicodedata
import ipaddress
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from urllib.parse import quote, urlsplit, urlunsplit

import requests
from PIL import Image, ImageDraw, ImageFont, ImageOps
from editorial_origin import validate_origin_shape
import photo_check
from press_rights import BASIS, valid_press_basis
from editorial_option_b import (
    is_option_b_post, validate_option_b_post, validate_option_b_slide,
    validate_news_service, slide_service, draw_news_first_card,
)

from social_qa import PUBLIC_PHOTOS_FROM, VERSION as SOCIAL_QA_VERSION, EFFECTIVE_DATE as SOCIAL_QA_DATE, visual_issues, review_issues, prior_source_hash, sha, sha_ok

ROOT = pathlib.Path(__file__).resolve().parent
SOURCE = ROOT / 'fila-editorial.json'
ASSET_DIR = ROOT / 'assets'
PUBLISH_FILE = ROOT / 'fila-publicavel.json'
IMAGE_HISTORY_FILE = ROOT / 'image-history.json'
POLICY_EFFECTIVE_DATE = '2026-11-19'
USER_AGENT = 'ENTRESSALACulturalEditorialBot/0.1 (https://github.com/luisedferrari-ctrl/primeira-fila-revista)'
PHOTO_CACHE = {}
NEXT_FETCH_EARLIEST = 0.0
OWNER = 'luisedferrari-ctrl/primeira-fila-revista'
BRANCH = 'entressala-piloto-2026-11'
W, H = 1080, 1350
COLOR_CREAM = (248, 244, 231)
COLOR_YELLOW = (224, 181, 99)


def commons_direct_url(name):
    normalized = name.replace(' ', '_')
    digest = hashlib.md5(normalized.encode('utf-8')).hexdigest()
    return 'https://upload.wikimedia.org/wikipedia/commons/{}/{}/{}'.format(digest[0], digest[:2], quote(normalized, safe='()_-.,'))


def commons_source_url(name):
    return 'https://commons.wikimedia.org/wiki/File:' + quote(name.replace(' ', '_'), safe='()_-.')


def is_new_post(post):
    return post.get('publish_local_date', '') >= POLICY_EFFECTIVE_DATE


def safe_https_image_url(url):
    parsed = urlsplit(str(url))
    host = parsed.hostname or ''
    if parsed.scheme != 'https' or not host or parsed.username or parsed.password or parsed.port not in (None, 443):
        raise ValueError('Official media must use a public HTTPS URL with no credentials')
    if host == 'localhost' or host.endswith('.local'):
        raise ValueError('Private media URL is not allowed')
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        raise ValueError('IP-address media URL is not allowed')
    return url


PHOTO_TYPES = ("photo", "authorized_photo", "press_photo", "web_photo")


def direct_image(slide):
    return (slide.get("asset_type") in ("official_poster", "authorized_photo", "press_photo", "web_photo")
            or (slide.get("asset_type", "photo") == "photo" and bool(slide.get("image_url"))))


def public_photos(post):
    return post.get("publish_local_date", "") >= PUBLIC_PHOTOS_FROM


def public_credits(post):
    # Keep the exact output reviewed before the change, including the current day's slot.
    review = post.get("editorial_review")
    if isinstance(review, dict) and review.get("decision") == "APPROVED":
        try:
            reviewed = datetime.fromisoformat(review["checked_at"].replace("Z", "+00:00"))
            if reviewed.tzinfo and reviewed < datetime.fromisoformat("2026-12-17T10:39:00-03:00"):
                return False
        except (KeyError, TypeError, ValueError, AttributeError):
            pass
    return public_photos(post)


def image_source_url(slide):
    if direct_image(slide):
        return slide['image_url']
    return commons_direct_url(slide['file'])


def image_credit_source(slide):
    if slide.get('source_page_url'):
        return slide['source_page_url']
    if direct_image(slide):
        return slide['image_url']
    return commons_source_url(slide['file'])


def image_license_evidence(slide):
    if direct_image(slide):
        return slide.get('press_rights', {}).get('evidence_url', '') if slide.get('asset_type') == 'press_photo' else slide.get('permission_evidence_url', '')
    return slide.get('license_url', '')


def image_key(slide):
    if direct_image(slide):
        safe_https_image_url(slide.get('image_url', ''))
        u = urlsplit(slide['image_url'])
        kind = 'official_poster' if slide.get('asset_type') == 'official_poster' else 'authorized_photo'  # existing dedupe namespace
        return kind + ':' + urlunsplit(('https', u.netloc.casefold(), u.path, '', ''))
    filename = unicodedata.normalize('NFKC', str(slide.get('file', '')))
    return 'commons:' + filename.replace('_', ' ').strip().casefold()


def load_image_history():
    if IMAGE_HISTORY_FILE.exists():
        data = json.loads(IMAGE_HISTORY_FILE.read_text(encoding='utf-8'))
        if not isinstance(data.get('used_sources'), dict) or not isinstance(data.get('visual_hashes'), dict):
            raise ValueError('Invalid image history registry')
        return data
    return {'version': 1, 'effective_from': POLICY_EFFECTIVE_DATE,
            'used_sources': {}, 'visual_hashes': {}}


def check_image_uniqueness(manifest, history):
    # Every published/historical source is reserved forever, including old duplicates
    # which are grandfathered but MUST NOT be used again.
    known = dict(history['used_sources'])
    for post in manifest['posts']:
        if not is_new_post(post):
            for slide in post.get('slides', []):
                key = image_key(slide)
                known.setdefault(key, {'post_id': post['id'], 'publish_local_date': post['publish_local_date']})

    for post in manifest['posts']:
        if not is_new_post(post) or not (post.get('approved') is True and post.get('eligibleForScheduling') is True):
            continue
        seen_inside = set()
        for slide in post.get('slides', []):
            key = image_key(slide)
            if key in seen_inside:
                raise ValueError('Repeated image INSIDE carousel {}: {}'.format(post['id'], key))
            seen_inside.add(key)
            owner = known.get(key)
            if owner and owner.get('post_id') != post['id']:
                raise ValueError('Previously used image cannot be reused: {} (prior post {})'.format(
                    key, owner.get('post_id')))
            known[key] = {**(owner or {}), 'post_id': post['id'], 'publish_local_date': post['publish_local_date']}
    return known


def image_visual_hash(img):
    # 256-bit difference hash on underlying ORIGINAL image, not graphic/text overlay.
    small = img.convert('L').resize((17, 16), Image.Resampling.LANCZOS)
    px = list(small.getdata())
    value = 0
    for y in range(16):
        for x in range(16):
            value = (value << 1) | (1 if px[y * 17 + x] > px[y * 17 + x + 1] else 0)
    return '{:064x}'.format(value)


def register_visual_hash(img, slide, post, number, history):
    key = image_key(slide)
    digest = image_visual_hash(img)
    for prior_hash, prior in history['visual_hashes'].items():
        distance = (int(prior_hash, 16) ^ int(digest, 16)).bit_count()
        identical_slot = (prior.get('post_id') == post['id']
                          and prior.get('slide_number') == number
                          and prior.get('image_key') == key)
        if distance <= 3 and not identical_slot:
            raise ValueError('Same/near-identical photo detected across slides/posts: {} (used in {})'.format(
                key, prior.get('post_id')))
    history['visual_hashes'][digest] = {
        'post_id': post['id'], 'slide_number': number, 'image_key': key,
        'publish_local_date': post['publish_local_date']
    }


def get_font(kind, size):
    # Fontes da direcao de arte macia, com licenca SIL OFL 1.1 em instagram/fontes.
    propria = {'macia': 'macia.ttf', 'redonda': 'redonda.ttf', 'redonda_forte': 'redonda-forte.ttf'}
    if kind in propria:
        return ImageFont.truetype(str(pathlib.Path(__file__).resolve().parent / 'fontes' / propria[kind]), size=size)
    fonts = {
        'serif': [
            '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf',
            '/usr/share/fonts/truetype/liberation2/LiberationSerif-Regular.ttf'
        ],
        'serif_bold': [
            '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf',
            '/usr/share/fonts/truetype/liberation2/LiberationSerif-Bold.ttf'
        ],
        'sans': [
            '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
            '/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf'
        ],
        'sans_bold': [
            '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
            '/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf'
        ]
    }
    for candidate in fonts[kind]:
        if os.path.exists(candidate):
            return ImageFont.truetype(candidate, size=size)
    raise FileNotFoundError('Missing available font: ' + kind)


# COR15. Shared by the single render in this process, never used for writes.
PHOTO_RETRIES_LEFT = 4
PHOTO_RETRY_SECONDS_LEFT = 180


def _retry_seconds(value, attempt):
    if value is None:
        return 30 * attempt
    value = value.strip()
    if value.isascii() and value.isdigit():
        return max(7, int(value))
    try:
        retry_date = parsedate_to_datetime(value)
        if retry_date.tzinfo is None:
            raise ValueError('missing timezone')
        return max(7, math.ceil(retry_date.timestamp() - time.time()))
    except (ValueError, TypeError, OverflowError, OSError) as exc:
        raise RuntimeError('COR15 invalid Retry-After, no retry') from exc


def _download_photo(source):
    global NEXT_FETCH_EARLIEST, PHOTO_RETRIES_LEFT, PHOTO_RETRY_SECONDS_LEFT
    for attempt in range(1, 5):
        wait = NEXT_FETCH_EARLIEST - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        retry_after = None
        try:
            response = requests.get(source, headers={'User-Agent': USER_AGENT}, timeout=60)
        except (requests.exceptions.SSLError, requests.exceptions.ProxyError):
            raise
        except (requests.Timeout, requests.exceptions.ChunkedEncodingError) as exc:
            failure = type(exc).__name__
        except requests.ConnectionError as exc:
            if not re.search(r'connection (reset|aborted)|temporary failure in name resolution|read timed out', str(exc), re.I):
                raise
            failure = 'ConnectionError'
        else:
            if response.status_code not in (408, 429, 500, 502, 503, 504):
                response.raise_for_status()
                return response
            failure = str(response.status_code)
            retry_after = response.headers.get('Retry-After')
            response.close()
        finally:
            # Keep the original minimum spacing even on a transport error.
            NEXT_FETCH_EARLIEST = time.monotonic() + 7.0
        if attempt == 4 or PHOTO_RETRIES_LEFT <= 0:
            raise RuntimeError('COR15 photo retries exhausted (' + failure + ')')
        delay = _retry_seconds(retry_after, attempt)
        if delay > PHOTO_RETRY_SECONDS_LEFT:
            raise RuntimeError('COR15 photo wait budget exceeded (' + failure + ')')
        PHOTO_RETRIES_LEFT -= 1
        PHOTO_RETRY_SECONDS_LEFT -= delay
        print(f'COR15 photo GET {failure}, retry={attempt} wait_s={delay}', flush=True)
        time.sleep(delay)


def fetch_photo(slide, test_placeholders=False, slide_number=0):
    if test_placeholders:
        # Development-only reference texture, NEVER published.
        img = Image.new('RGB', (1080, 1350), (29 + slide_number * 17, 55 + slide_number * 8, 47))
        d = ImageDraw.Draw(img)
        d.text((90, 400), 'TESTE DE LAYOUT - SEM FOTO REAL', fill=(255, 220, 200), font=get_font('sans_bold', 40))
        return img
    filename = slide.get('file') or slide.get('image_url')
    key = image_key(slide)
    if key in PHOTO_CACHE:
        return PHOTO_CACHE[key].copy()
    source = image_source_url(slide)
    if direct_image(slide):
        safe_https_image_url(source)
    response = _download_photo(source)
    if direct_image(slide):
        safe_https_image_url(response.url)
    if not response.headers.get('Content-Type', '').lower().startswith('image/'):
        raise ValueError('Commons did not return image: ' + source)
    img, _ = photo_check.measure(response.content, filename)
    PHOTO_CACHE[key] = img.copy()
    return img


def fit_title(draw, text, max_width=920, max_lines=3):
    for size in range(79, 48, -2):
        font = get_font('serif_bold', size)
        lines = []
        current = ''
        for word in text.split():
            trial = word if not current else current + ' ' + word
            if draw.textbbox((0, 0), trial, font=font)[2] > max_width and current:
                lines.append(current)
                current = word
            else:
                current = trial
        if current:
            lines.append(current)
        if len(lines) <= max_lines:
            return font, lines
    raise ValueError('Headline is too long to fit three lines: ' + text)


def draw_card(photo, slide, number, total, fresh=False):
    if slide.get('asset_type') in ('press_photo','web_photo'):
        im = Image.new('RGBA', (W,H), (15,26,25,255))
        intact = ImageOps.contain(photo.convert('RGB'), (940,610), Image.Resampling.LANCZOS)
        im.paste(intact, ((W-intact.width)//2, 135+(610-intact.height)//2))
    else:
        im = ImageOps.fit(photo, (W, H), method=Image.Resampling.LANCZOS, centering=(0.5, 0.42)).convert('RGBA')
        overlay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        grad = ImageDraw.Draw(overlay)
        for y in range(0, 180):
            a = int(105 * (1 - y / 180))
            grad.line((0, y, W, y), fill=(6, 15, 12, a))
        for y in range(675, H):
            f = min(1.0, (y - 675) / 520.0)
            a = int(235 * (f ** 0.7))
            grad.line((0, y, W, y), fill=(6, 15, 12, a))
        im = Image.alpha_composite(im, overlay)
    draw = ImageDraw.Draw(im)
    x = 70
    draw.text((x, 47), 'E N T R E S S A L A', font=get_font('serif', 28), fill=COLOR_CREAM)
    draw.text((868, 55), '{:02d}/{:02d}'.format(number, total), font=get_font('sans', 27), fill=COLOR_CREAM)
    draw.line((70, 116, 1010, 116), fill=COLOR_YELLOW, width=3)
    kicker = slide['eyebrow'].upper()
    if slide.get('date_label') and slide.get('city'):
        kicker = '{}  ·  {}'.format(slide['date_label'], slide['city']).upper()
    kicker_font = get_font('sans_bold', 29)
    if draw.textbbox((0, 0), kicker, font=kicker_font)[2] > 935:
        kicker_font = get_font('sans_bold', 23)
    if draw.textbbox((0, 0), kicker, font=kicker_font)[2] > 935:
        raise ValueError('Date and city label too long: ' + kicker)
    draw.text((x, 766 if fresh else 812), kicker, font=kicker_font, fill=COLOR_YELLOW)
    font, lines = fit_title(draw, slide['title'])
    line_height = int(font.size * 1.18)
    top = 811 if fresh else 863
    for line in lines:
        draw.text((x, top), line, font=font, fill=COLOR_CREAM, stroke_width=1, stroke_fill=(0, 0, 0))
        top += line_height
    subtitle = slide['subtitle']
    font_sub = get_font('sans', 29)
    if draw.textbbox((0, 0), subtitle, font=font_sub)[2] > 920:
        font_sub = get_font('sans', 25)
    draw.text((x, min(top + (9 if fresh else 16), 1100 if fresh else 1168)), subtitle, font=font_sub, fill=COLOR_CREAM)
    if fresh:
        # Keep practical venue and conversion CTA readable within a 4:5 image.
        venue = 'LOCAL: ' + str(slide['venue_label']).strip()
        venue_size = 30
        venue_font = get_font('sans_bold', venue_size)
        while draw.textbbox((0, 0), venue, font=venue_font)[2] > 945 and venue_size > 23:
            venue_size -= 1
            venue_font = get_font('sans_bold', venue_size)
        if draw.textbbox((0, 0), venue, font=venue_font)[2] > 945:
            raise ValueError('Venue too long to fit visual: ' + venue)
        draw.text((x, 1147), venue, font=venue_font, fill=COLOR_YELLOW)
        # Service information stays on the image, not only in the caption.
        for y, value in ((1183, str(slide['ticket_label']).strip()),
                         (1218, 'SITE OFICIAL: ' + str(slide['link_label']).strip())):
            text_size = 29
            text_font = get_font('sans', text_size)
            while draw.textbbox((0, 0), value, font=text_font)[2] > 945 and text_size > 23:
                text_size -= 1
                text_font = get_font('sans', text_size)
            if draw.textbbox((0, 0), value, font=text_font)[2] > 945:
                raise ValueError('Service detail too long to fit: ' + value)
            draw.text((x, y), value, font=text_font, fill=COLOR_CREAM)
        if number == total:
            cta = str(slide['cta_label']).strip()
            cta_size = 30
            cta_font = get_font('sans_bold', cta_size)
            while draw.textbbox((0, 0), cta, font=cta_font)[2] > 945 and cta_size > 23:
                cta_size -= 1
                cta_font = get_font('sans_bold', cta_size)
            if draw.textbbox((0, 0), cta, font=cta_font)[2] > 945:
                raise ValueError('Follow CTA too long to fit visual: ' + cta)
            draw.text((x, 1253), cta, font=cta_font, fill=COLOR_YELLOW)
        draw.line((x, 1290, 1010, 1290), fill=(192, 182, 160), width=2)
        credit_kind = 'Arte' if slide.get('asset_type') == 'official_poster' else 'Foto'
        credit = '{}: {}'.format(credit_kind, slide.get('photographer') or 'autoria não informada')
        if 'ARQUIVO' in str(slide.get('context', '')).upper() or slide.get('is_archival'):
            credit += ' · arquivo'
        font_credit = get_font('sans', 19)
        if draw.textbbox((0, 0), credit, font=font_credit)[2] > 945:
            raise ValueError('Image credit too long to fit: ' + credit)
        draw.text((x, 1305), credit, font=font_credit, fill=COLOR_CREAM)
    else:
        # Historical cards retain their original layout without retroactive changes.
        draw.line((x, 1248, 1010, 1248), fill=(192, 182, 160), width=2)
        credit_kind = 'Arte' if slide.get('asset_type') == 'official_poster' else 'Foto'
        line = '{}  ·  {}: {} ({})  ·  {}  ·  diagramação'.format(
            slide.get('context', ''), credit_kind, slide['photographer'],
            slide.get('year', 's.d.'), slide['license'])
        size = 19
        font_credit = get_font('sans', size)
        while draw.textbbox((0,0), line, font=font_credit)[2] > 945 and size > 14:
            size -= 1
            font_credit = get_font('sans', size)
        draw.text((x, 1270), line, font=font_credit, fill=COLOR_CREAM)
    return im.convert('RGB')


def validate_social_service(post):
    """Mandatory, factual reader-service and growth CTA for all new Instagram posts.

    Multiple service_items support mixed-event carousels. A radar announcement
    is explicitly distinguished from a dated, visitable event.
    """
    caption = str(post.get('caption') or '')
    if not re.search(r'\bsiga\s+@entressala_', caption, flags=re.IGNORECASE):
        raise ValueError('Caption must contain a concrete CTA to follow @entressala_: ' + post['id'])
    items = post.get('service_items')
    if not isinstance(items, list) or not items:
        raise ValueError('Post must contain verified service_items: ' + post['id'])
    for index, service in enumerate(items, start=1):
        if not isinstance(service, dict) or service.get('kind') not in ('event', 'radar', 'news'):
            raise ValueError('Service item must be kind event or radar: ' + post['id'])
        if service.get('kind') == 'news':
            if not is_option_b_post(post):
                raise ValueError('News editorial category requires option B effective date: ' + post['id'])
            validate_news_service(service, caption, post['id'],
                                  post.get('factual_sources', []), safe_https_image_url)
            continue
        for field in ('when', 'where', 'admission', 'official_url'):
            value = str(service.get(field) or '').strip()
            if len(value) < (14 if field == 'official_url' else 7):
                raise ValueError('Missing service {} in item {}: {}'.format(field, index, post['id']))
            if unicodedata.normalize('NFKC', value).casefold() not in unicodedata.normalize('NFKC', caption).casefold():
                raise ValueError('Caption omits verified service {} in item {}: {}'.format(field, index, post['id']))
        safe_https_image_url(service['official_url'])
        when = unicodedata.normalize('NFKC', str(service['when'])).upper()
        admission = unicodedata.normalize('NFKC', str(service['admission'])).upper()
        if not re.search(r'\b20\d{2}\b', when):
            raise ValueError('Service must include the event/reference YEAR: ' + post['id'])
        if service['kind'] == 'radar':
            if 'DATAS A ANUNCIAR' not in when or 'INGRESSOS AINDA NAO DIVULGADOS' not in unicodedata.normalize(
                    'NFKD', admission).encode('ascii', 'ignore').decode('ascii'):
                raise ValueError('Undated radar must clearly announce unknown dates and tickets: ' + post['id'])
        elif not (re.search(r'\b\d{1,2}\s*[Hh](?:\d{2})?\b', when) or
                  'HORARIO' in unicodedata.normalize('NFKD', when).encode('ascii', 'ignore').decode('ascii')):
            raise ValueError('Dated event must state time or explicitly say time is unknown: ' + post['id'])
    return True


def canonical_host(host):
    return (host or '').casefold().rstrip('.').removeprefix('www.')


def official_link_matches(label, urls):
    # Visual service labels historically permit a bare domain or domain/path.
    # Do not accept substring matches, sibling subdomains, or arbitrary embedded URLs.
    value = str(label or '').strip()
    value = re.sub(r'^(?:SITE OFICIAL|SITE|FONTE|INGRESSOS|LINK OFICIAL|LINK)\s*:\s*', '', value, flags=re.I)
    try:
        parsed = urlsplit(value if '://' in value else 'https://' + value)
        if parsed.scheme != 'https' or parsed.username or parsed.password or parsed.port not in (None, 443):
            return False
        if not parsed.hostname or not re.fullmatch(r'[a-zA-Z0-9.-]+', parsed.hostname) or re.search(r'\s|\\', value):
            return False
        return canonical_host(parsed.hostname) in {canonical_host(urlsplit(u).hostname) for u in urls}
    except (ValueError, TypeError):
        return False


def validate(post):
    if not (post.get('approved') is True and post.get('eligibleForScheduling') is True):
        return False
    slides = post['slides']
    if not 1 <= len(slides) <= 20:
        raise ValueError('1-20 image slides required')
    if len(post.get('caption', '')) > 2100:
        raise ValueError('Instagram caption too long: ' + post['id'])
    fresh = is_new_post(post)
    if fresh:
        validate_origin_shape(post)
        if not post.get('verified_at') or not post.get('valid_through_local_date') or not post.get('factual_sources'):
            raise ValueError('Verified source, expiry and fact-check are required: ' + post['id'])
        validate_social_service(post)
        if is_option_b_post(post):
            validate_option_b_post(post)
    secondary_seen = False
    for idx, slide in enumerate(slides, start=1):
        if post.get('publish_local_date','') >= photo_check.FROM:
            photo_check.proof(slide)
        asset_type = slide.get('asset_type', 'photo')
        if public_photos(post) and asset_type in PHOTO_TYPES:
            if direct_image(slide):
                safe_https_image_url(slide.get('image_url'))
                safe_https_image_url(image_credit_source(slide))
            elif not str(slide.get('file') or '').strip():
                raise ValueError('Photograph source missing: ' + post['id'])
        elif not slide.get('photographer') or not slide.get('rights_checked_at'):
            raise ValueError('Incomplete attribution/rights: ' + post['id'])
        elif asset_type == 'press_photo':
            rights = slide.get('press_rights', {})
            if not (fresh and slide.get('license') == BASIS and slide.get('source_page_url') == rights.get('evidence_url')
                    and valid_press_basis(rights, channel='regular', original_url=slide.get('image_url'), sources=post.get('factual_sources'), credit=slide['photographer'], authentic=True)
                    and rights['credit'] in post.get('caption','') and rights['evidence_url'] in post.get('caption','')):
                raise ValueError('Official press photo lacks documented editorial basis: ' + post['id'])
            safe_https_image_url(slide['image_url'])
            safe_https_image_url(slide['source_page_url'])
        elif asset_type in ('official_poster', 'authorized_photo'):
            if not (fresh and slide.get('image_url') and slide.get('source_page_url')
                    and slide.get('permission_evidence_url') and slide.get('instagram_use_allowed') is True
                    and slide.get('license') == 'PERMISSAO EDITORIAL'):
                raise ValueError('Official image/poster lacks documented republication rights: ' + post['id'])
            safe_https_image_url(slide['image_url'])
            safe_https_image_url(slide['source_page_url'])
            safe_https_image_url(slide['permission_evidence_url'])
        else:
            if asset_type != 'photo' or not slide.get('file') or not slide.get('license_url'):
                raise ValueError('Missing photograph or license: ' + post['id'])
            license_name = slide.get('license', '')
            if not (license_name.startswith('CC BY ') or license_name.startswith('CC BY-SA ')
                    or (fresh and license_name in ('CC0', 'CC0 1.0', 'PUBLIC DOMAIN', 'DOMINIO PUBLICO'))):
                raise ValueError('License not allowed: ' + slide['file'])
            if license_name in ('CC0', 'CC0 1.0', 'PUBLIC DOMAIN', 'DOMINIO PUBLICO'):
                safe_https_image_url(slide['license_url'])
        if fresh:
            if not slide.get('date_label') or not slide.get('city'):
                raise ValueError('Visible DATE and CITY are mandatory on every NEW slide: ' + post['id'])
            if not re.search(r'\b20\d{2}\b', str(slide['date_label'])):
                raise ValueError('Each new slide must show a verified year: ' + post['id'])
            if is_option_b_post(post):
                validate_option_b_slide(post, slide, idx)
            else:
                if not str(slide.get('venue_label') or '').strip():
                    raise ValueError('Visible VENUE is mandatory on every NEW slide: ' + post['id'])
                if not str(slide.get('ticket_label') or '').strip():
                    raise ValueError('Visible TICKETS/ENTRY are mandatory on every NEW slide: ' + post['id'])
                if len(post['service_items']) == 1 and post['service_items'][0]['kind'] == 'radar':
                    visual_date = unicodedata.normalize('NFKD', str(slide['date_label']).upper()).encode(
                        'ascii', 'ignore').decode('ascii')
                    visual_tickets = unicodedata.normalize('NFKD', str(slide['ticket_label']).upper()).encode(
                        'ascii', 'ignore').decode('ascii')
                    if 'DATAS A ANUNCIAR' not in visual_date or 'INGRESSOS AINDA NAO DIVULGADOS' not in visual_tickets:
                        raise ValueError('Radar image must show unannounced dates and tickets: ' + post['id'])
            if not str(slide.get('link_label') or '').strip():
                raise ValueError('Visible OFFICIAL SITE domain is mandatory on every NEW slide: ' + post['id'])
            if not official_link_matches(slide['link_label'], [x.get('official_url') or x.get('source_url') for x in post['service_items']]):
                raise ValueError('Official link label does not match verified source: ' + post['id'])
            if idx == len(slides) and not re.search(r'\bsiga\s+@entressala_', str(slide.get('cta_label') or ''), flags=re.IGNORECASE):
                raise ValueError('Last new slide must include readable follow CTA: ' + post['id'])
            if not slide.get('depicts') or slide.get('specific_to_subject') is not True:
                raise ValueError('Generic or unverified visual subject: ' + post['id'])
            if 'FOTO DO LOCAL' in str(slide.get('context', '')).upper() and not slide.get('venue_is_subject'):
                raise ValueError('Generic venue photograph cannot illustrate unrelated events: ' + post['id'])
            tier = slide.get('appeal_tier')
            if tier not in ('cover', 'mass', 'secondary'):
                raise ValueError('Slide appeal_tier missing: ' + post['id'])
            if tier == 'cover' and idx != 1:
                raise ValueError('Only the first slide may be the cover: ' + post['id'])
            if tier == 'mass' and secondary_seen:
                raise ValueError('Mass attraction after secondary attraction: ' + post['id'])
            if tier == 'secondary':
                secondary_seen = True
    if post.get('publish_local_date', '') >= SOCIAL_QA_DATE:
        kinds = ['photo' if s.get('asset_type', 'photo') in PHOTO_TYPES
                 else 'poster' if s.get('asset_type') == 'official_poster' else 'invalid'
                 for s in slides]
        issues = visual_issues(kinds)
        if issues:
            raise ValueError('SOCIAL_QA: ' + '; '.join(code + ': ' + finding for code, _, finding in issues))
    return True

def validate_manifest(manifest):
    if manifest.get('brand') != 'ENTRESSALA' or manifest.get('channel') != '@entressala_' or not isinstance(manifest.get('posts'), list):
        raise ValueError('Invalid ENTRESSALA editorial manifest')
    seen_ids = set()
    scheduled_dates = {}
    for post in manifest['posts']:
        pid = post.get('id')
        if not pid or pid in seen_ids:
            raise ValueError('Duplicate or missing post ID: {}'.format(pid))
        seen_ids.add(pid)
        if not (is_new_post(post) and post.get('approved') is True and post.get('eligibleForScheduling') is True):
            continue
        intended = datetime.strptime(post['publish_local_date'], '%Y-%m-%d').date()
        if intended in scheduled_dates:
            raise ValueError('More than one approved automatic post for local date {}: {} and {}'.format(
                intended, scheduled_dates[intended], pid))
        scheduled_dates[intended] = pid


def create_credits(post):
    out = ['# ENTRESSALA — créditos de imagens: ' + post['id'], '',
           'Fotografias e fontes editoriais.' if public_credits(post) else 'Fotografias reais ou cartazes oficiais com direitos documentados.',
           'Imagens de arquivo não são necessariamente registros da edição anunciada.',
           'As mídias podem ter cortes, vinheta e texto editorial sobreposto.', '']
    for idx, slide in enumerate(post['slides'], start=1):
        if public_credits(post) and slide.get("asset_type","photo") in PHOTO_TYPES:
            credit = slide.get("photographer") or "autoria não informada"
            out.append(f"{idx}. **{slide['title']}** — Foto: {credit}. Fonte: {image_credit_source(slide)}. Original: {image_source_url(slide)}. {slide.get('context', '')}"
                       + (f" Licença: {slide['license']} ({slide.get('license_url', '')}). Adaptação: corte, moldura e texto." if slide.get('license') else "")
                       + (f" Esta arte é distribuída sob {slide['license']}." if str(slide.get('license', '')).startswith('CC BY-SA') else ""))
            continue
        if slide.get('asset_type') == 'press_photo':
            rights = slide['press_rights']
            out.append('{}. **{}** — Foto: {}. Divulgação oficial de {}. Fonte: {}. Original: {}. Base editorial, sem autorização expressa. {}. Foto integral, redimensionada proporcionalmente.'.format(idx, slide['title'], rights['credit'], rights['published_on'], rights['evidence_url'], rights['source_image_url'], rights['basis_note']))
            continue
        asset_name = ('Cartaz oficial' if slide.get('asset_type') == 'official_poster'
                      else 'Fotografia autorizada' if slide.get('asset_type') == 'authorized_photo'
                      else 'Fotografia')
        out.append('{}. **{}** — {}: {}, {}. Fonte: {}. Direitos: {} ({}). Contexto: {}. Adaptação: corte, vinheta e diagramação.'.format(
            idx, slide['title'], asset_name, slide['photographer'],
            slide.get('year', 's.d.'), image_credit_source(slide),
            slide['license'], image_license_evidence(slide),
            slide.get('context', '')))
        if slide.get('permission_evidence_url'):
            out.append('   Evidência de permissão: ' + slide['permission_evidence_url'])
    out.append('')
    out.append('Quando aplicável, respeitar todas as condições de atribuição e compartilhamento de obras CC BY-SA.')
    return '\n'.join(out) + '\n'

def final_caption(post, credits_url):
    # Identical to eV3LegendaComCreditos_: hash the text actually sent to Buffer.
    caption = str(post.get('caption') or '')
    if credits_url not in caption:
        caption += ('\n\nCréditos: ' if public_credits(post) else '\n\nCréditos e licença: ') + credits_url
    if not caption or len(caption.encode('utf-16-le'))//2 > 2200:
        raise ValueError('Final caption exceeds Instagram limit')
    return caption

def candidate_signature(post):
    payload = {k:v for k,v in post.items() if k != 'editorial_review'} if post.get('publish_local_date','') >= SOCIAL_QA_DATE else post
    return sha(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode('utf-8'))

def write_social_preview(folder, post, files, signature, credits_url, source_hashes, test_only=False):
    # Small UTF-8 JSON previews from actual final JPEGs, because the Chat GitHub
    # connector cannot read binary repository files. No new service or trigger.
    media = []
    hashes = []
    for path in files:
        digest = sha(path.read_bytes())
        hashes.append(digest)
        with Image.open(path) as im:
            if im.format != 'JPEG' or im.size != (W,H):
                raise ValueError('Invalid final JPEG for editorial review')
            mobile=im.convert('RGB')
            mobile.thumbnail((390,488), Image.Resampling.LANCZOS)
            buf=io.BytesIO()
            mobile.save(buf,'JPEG',quality=83,optimize=True)
        media.append({'file':path.name,'final_sha256':digest,'preview_jpeg_base64':base64.b64encode(buf.getvalue()).decode('ascii')})
    caption=final_caption(post, credits_url)
    credits_hash=sha((folder/'CREDITOS.md').read_bytes())
    preview={'version':SOCIAL_QA_VERSION,'id':post['id'],'test_only':test_only,
             'candidate_sha256':signature,'media_sha256':hashes,
             'source_sha256':source_hashes,'caption_sha256':sha(caption.encode('utf-8')),
             'credits_sha256':credits_hash,'caption':caption,'media':media}
    (folder/'QA-PREVIEW.json').write_text(json.dumps(preview,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
    review=post.get('editorial_review')
    photos_only = public_photos(post) and all(s.get("asset_type", "photo") in PHOTO_TYPES for s in post.get("slides", []))
    issues=review_issues(review,hashes,caption,datetime.now(ZoneInfo('America/Sao_Paulo')), photos_only=photos_only)
    if not isinstance(review,dict) or review.get('reviewed_candidate_sha256')!=signature or review.get('reviewed_credits_sha256')!=credits_hash:
        issues.append(('REVIEW_CONTENT_MISMATCH','editorial_review','Pauta ou creditos mudaram depois da revisao.'))
    qa={k:v for k,v in preview.items() if k not in ('caption','media')}
    if public_credits(post):
        qa['photo_source_policy'] = 'public' if photos_only else 'mixed'
    qa['status']='TEST_ONLY' if test_only else 'APPROVED' if not issues else 'BLOCKED_REVIEW' if review else 'PENDING_REVIEW'
    qa['issues']=[{'code':c,'field':f,'finding':m} for c,f,m in issues]
    qa['preview_file']='instagram/assets/'+post['id']+'/QA-PREVIEW.json'
    return qa

def render(manifest_path, test_placeholders=False):
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    validate_manifest(manifest)
    history = load_image_history()
    known_sources = check_image_uniqueness(manifest, history)
    processed = []
    local_today = datetime.now(ZoneInfo('America/Sao_Paulo')).date()
    for post in manifest['posts']:
        # An unrendered prior-day candidate must not poison the next daily run.
        day = post.get('publish_local_date', '')
        if (not test_placeholders and photo_check.FROM <= day < local_today.isoformat()
                and not (ASSET_DIR / post['id'] / '_source_hash.txt').exists()):
            print('COR21_UNRENDERED_PAST_DAY_SKIP ' + post['id'], flush=True)
            continue
        if not validate(post):
            continue
        # Fila curta: apenas posts recentes e proximos 10 dias; nunca reusar pauta vencida.
        intended_date = datetime.strptime(post['publish_local_date'], '%Y-%m-%d').date()
        expiry = datetime.strptime(post['valid_through_local_date'], '%Y-%m-%d').date()
        if not test_placeholders and (expiry < local_today or intended_date > local_today + timedelta(days=10)):
            continue
        folder = ASSET_DIR / post['id']
        folder.mkdir(parents=True, exist_ok=True)
        urls = []
        credits_url = 'https://github.com/{}/blob/{}/instagram/assets/{}/CREDITOS.md'.format(OWNER, BRANCH, post['id'])
        firstcomment = ([('Fontes das imagens: ' if public_credits(post) else 'Fontes e direitos das imagens: ') + credits_url] if is_new_post(post)
                        else ['Créditos das fotografias (todas de arquivo, com cortes e sobreposição editorial):'])
        unified = post.get('publish_local_date','') >= SOCIAL_QA_DATE
        signature = candidate_signature(post)
        sigfile = folder / '_source_hash.txt'
        expected_files = [folder / '{:02d}.jpg'.format(index) for index in range(1, len(post['slides']) + 1)]
        cached = (not test_placeholders and sigfile.exists() and sigfile.read_text().strip() == signature
                  and all(p.exists() and p.stat().st_size > 50000 for p in expected_files))
        if unified and cached and not all(sha_ok(known_sources.get(image_key(s),{}).get('source_image_sha256')) for s in post['slides']):
            cached = False
        source_hashes = []
        if cached:
            print('Reusing already credited JPEGs (no Wikimedia download): ' + post['id'], flush=True)
        for index, slide in enumerate(post['slides'], start=1):
            filename = '{:02d}.jpg'.format(index)
            if not cached:
                measured = not test_placeholders and post['publish_local_date'] >= photo_check.FROM
                img = None
                if measured:
                    img = photo_check.from_edition(ROOT.parent/'canonical-source', post, slide, image_source_url(slide))
                if img is None:
                    img = fetch_photo(slide, test_placeholders, index)
                if measured:
                    photo_check.verify(slide, img)
                if is_new_post(post) and not test_placeholders:
                    register_visual_hash(img, slide, post, index, history)
                composed = (draw_news_first_card(img, post, slide, index, len(post['slides']), get_font)
                            if is_option_b_post(post) else
                            draw_card(img, slide, index, len(post['slides']), fresh=is_new_post(post)))
                composed.save(folder / filename, 'JPEG', quality=89, optimize=True, subsampling=0)
            if unified and not test_placeholders:
                key = image_key(slide)
                digest = known_sources.get(key,{}).get('source_image_sha256') if cached else img.info.get('entressala_source_sha256')
                if post['publish_local_date'] >= photo_check.FROM and digest != photo_check.proof(slide)['sha256']:
                    raise ValueError('COR21_CACHE_MISMATCH')
                conflict=prior_source_hash(known_sources,digest,key,post['id'])
                if conflict is not None:
                    raise ValueError('Original source SHA-256 already used across channels: ' + conflict)
                known_sources[key]['source_image_sha256']=digest
                known_sources[key]['channel']='Buffer'
                source_hashes.append(digest)
            rawpath = 'instagram/assets/{}/{}'.format(post['id'], filename)
            urls.append('https://raw.githubusercontent.com/{}/{}/{}'.format(OWNER, BRANCH, rawpath))
            if not is_new_post(post):
                firstcomment.append('{}: {} ({}) · {}. Fonte: {} · licença/permissão {}'.format(
                    index, slide['photographer'], slide.get('year', 's.d.'), slide['license'],
                    image_credit_source(slide), image_license_evidence(slide)))
        if not test_placeholders:
            sigfile.write_text(signature + '\n', encoding='utf-8')
        if is_new_post(post) or not (folder / 'CREDITOS.md').exists():
            (folder / 'CREDITOS.md').write_text(create_credits(post), encoding='utf-8')
        item = {k:v for k,v in post.items() if k != 'slides'}
        item['images'] = urls
        item['credits_document'] = credits_url
        item['first_comment'] = '\n'.join(firstcomment)[:2100]
        item['assetsReady'] = not test_placeholders
        if unified:
            qa=write_social_preview(folder,post,expected_files,signature,credits_url,source_hashes,test_placeholders)
            item['editorial_qa']=qa
            item['assetsReady']=not test_placeholders and qa['status']=='APPROVED'
            print('SOCIAL_QA '+post['id']+' '+qa['status'],flush=True)
        if is_new_post(post):
            item['date_city_visible'] = True
            item['image_uniqueness_checked'] = not test_placeholders
            if is_option_b_post(post):
                item['newsfirst_option_b_checked'] = True
        processed.append(item)
    result = {'brand': manifest['brand'], 'channel': manifest['channel'], 'version':3,
              'editorial_policy': 'entressala-newsfirst-option-b-2026-11-23', 'posts':processed,
              'notice': 'Publishing must verify images, factual validity and idempotency. Auto-publish only after verified assets; no synthesized event photography.'}
    path = ROOT / ('fila-preview-TESTE.json' if test_placeholders else 'fila-publicavel.json')
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    if not test_placeholders:
        history['used_sources'] = known_sources
        IMAGE_HISTORY_FILE.write_text(json.dumps(history, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print('Processed {} posts with {} images. Manifest: {}'.format(len(processed), sum(len(p['images']) for p in processed), path))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--test-placeholders', action='store_true', help='TEST ONLY: artificial placeholders, assetsReady false, never publish')
    ap.add_argument('--manifest', type=pathlib.Path, default=SOURCE)
    args = ap.parse_args()
    render(args.manifest, args.test_placeholders)
