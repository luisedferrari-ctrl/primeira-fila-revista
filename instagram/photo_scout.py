"""Read-only photo qualification for the existing editorial bridge. No publishing."""
import html
import io
import ipaddress
import json
import os
from pathlib import Path
import re
import socket
import subprocess
from datetime import datetime
from urllib.parse import urljoin, urlsplit
from zoneinfo import ZoneInfo

import requests
from PIL import Image, ImageChops, ImageStat

from bridge_contract import inventory, validate_start
from photo_check import catalog, measure, MAX_BYTES, MAX_PIXELS
from pipeline_preflight import latest_edition
from render_social import (safe_https_image_url, image_key, register_visual_hash,
                           prior_source_hash, load_image_history, USER_AGENT)


def public(url):
    safe_https_image_url(url)
    host = urlsplit(url).hostname
    if (not re.fullmatch(r'[A-Za-z0-9.-]+', host) or '.' not in host
            or any(ord(c) < 33 or c == chr(92) for c in url)
            or not host.rsplit('.', 1)[-1].isalpha() or len(url) > 1600):
        raise ValueError('UNSAFE_URL')
    addresses = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    if not addresses or any(not ipaddress.ip_address(x[4][0]).is_global for x in addresses):
        raise ValueError('NON_PUBLIC_HOST')


def get(url, page=False):
    limit = 2_000_000 if page else MAX_BYTES
    for _ in range(4):
        public(url)
        with requests.get(url, headers={'User-Agent': USER_AGENT}, allow_redirects=False,
                          stream=True, timeout=(4, 9)) as r:
            if r.is_redirect:
                url = urljoin(url, r.headers['Location'])
                continue
            r.raise_for_status()
            if not r.headers.get('Content-Type','').lower().startswith('text/html' if page else 'image/'):
                raise ValueError('CONTENT_TYPE')
            data = bytearray()
            for chunk in r.iter_content(65536):
                if len(data) + len(chunk) > limit:
                    raise ValueError('SIZE_LIMIT')
                data.extend(chunk)
            return bytes(data)
    raise ValueError('REDIRECT_LIMIT')


def originals(url, page, fetch):
    # Only related filenames explicitly linked in the source. Never guess or enlarge.
    m = re.fullmatch(r'(https://[^?#]+/[^/?#]+?)-[0-9]{2,5}x[0-9]{2,5}(\.(?:jpe?g|png|webp))', url, re.I)
    if not m or not page:
        return []
    body = html.unescape(fetch(page, True).decode('utf-8', 'replace')).replace(r'\/', '/')
    pattern = re.escape(m[1]) + r'(?:-[0-9]{2,5}x[0-9]{2,5})?' + re.escape(m[2]) + r'''(?=["'\s,<>])'''
    links = set(re.findall(pattern, body))
    links.discard(url)
    return sorted(links, key=lambda s: (s != m[1]+m[2], s))[:4]


def same_image(a, b):
    def thumb(raw):
        with Image.open(io.BytesIO(raw)) as im:
            if im.width*im.height > MAX_PIXELS:
                raise ValueError('PIXELS')
            return im.width/im.height, im.convert('RGB').resize((48, 48), Image.Resampling.LANCZOS)
    x, u = thumb(a)
    y, v = thumb(b)
    return abs(x/y - 1) <= .01 and max(ImageStat.Stat(ImageChops.difference(u,v)).mean) <= 6


def inspect_one(item, history, run, fetch=get):
    url = item['url']
    safe_https_image_url(url)
    errors = []
    raw = item.get('local') or fetch(url)
    def check(link, data):
        pic, metrics = measure(data, link)
        slide = {'image_url':link, 'asset_type':'press_photo'}
        used = history['used_sources']
        if image_key(slide) in used or prior_source_hash(used, metrics['sha256']):
            raise ValueError('DUPLICATE')
        # Never reserve a photo by probing it.
        register_visual_hash(pic, slide, {'id':'PROBE', 'publish_local_date':''}, 1,
                             {'visual_hashes':dict(history['visual_hashes'])})
        return dict(key=item['key'], url=link, page=item.get('page'), photo_check=dict(metrics, run_id=run),
                    method='original' if link==url else 'linked_full_size', attempts=errors)
    try:
        return check(url, raw)
    except ValueError as exc:
        if not str(exc).startswith(('Image insufficiently resolved','Image unexpectedly small')):
            raise
        errors.append(dict(url=url, reason=str(exc).split(':')[0]))
    for link in originals(url, item.get('page'), fetch):
        try:
            data = fetch(link)
            if not same_image(raw, data):
                raise ValueError('DIFFERENT_IMAGE')
            return check(link, data)
        except (ValueError, OSError, Image.DecompressionBombError) as exc:
            errors.append(dict(url=link,reason=reason(exc)))
    return dict(key=item['key'], attempts=errors, reason='NO_SUITABLE_SIZE')


def reason(exc):
    if isinstance(exc, requests.exceptions.HTTPError):
        return 'HTTP_' + str(exc.response.status_code)
    if isinstance(exc, ValueError):
        return str(exc).split(':')[0][:65]
    return type(exc).__name__


def shortlist(items, eligible, history, run, fetch=get):
    # Try other photos for the same story before advancing to the next eligible story.
    groups = {}
    for item in items:
        if item['key'] in eligible:
            groups.setdefault(item['key'], []).append(item)
    results = []
    for group in groups.values():
        for item in group:
            try:
                row = inspect_one(item, history, run, fetch)
            except (ValueError, OSError, Image.DecompressionBombError) as exc:
                row = dict(key=item['key'], url=item['url'], reason=reason(exc))
            results.append(row)
            if row.get('photo_check'):
                break
    return results


def request(paths, day, root=Path('instagram')):
    if len(paths)!=1:
        raise ValueError('COR21_EXPECT_SINGLE_INPUT')
    m = re.fullmatch('instagram/(ponte|triagem)/'+day+r'/(09|10|11)(-start|-[0-9]{2})\.json',paths[0])
    if not m or (m[1]=='ponte') != (m[3]=='-start'):
        raise ValueError('COR21_WRONG_DATE_OR_PATH')
    start = json.loads((root/'ponte'/day/(m[2]+'-start.json')).read_text())
    validate_start(start,day,m[2])
    if m[1]=='ponte':
        return None
    data = json.loads((root/'triagem'/day/Path(paths[0]).name).read_text())
    items = data['photos']
    if (data['attempt_id'] != start['attempt_id'] or not isinstance(items,list)
            or not 1<=len(items)<=12 or any(not isinstance(i,dict) or not {'key','url'}<=i.keys()
            or i.keys()-{'key','url','page'} or not all(isinstance(x,str) for x in i.values()) for i in items)):
        raise ValueError('COR21_INVALID_REQUEST')
    return items


def main():
    day = datetime.now(ZoneInfo('America/Sao_Paulo')).date().isoformat()
    paths = subprocess.check_output(['git','diff','--name-only',os.environ['BEFORE'],'HEAD'],text=True).splitlines()
    items = request(paths,day)
    root = Path('canonical-source')
    ed = latest_edition(root,day)
    eligible = {k for k,v in inventory(root,ed).items() if v['eligible']}
    run = os.environ['GITHUB_RUN_ID']
    rows = shortlist(catalog(root,ed) if items is None else items, eligible, load_image_history(), run)
    print('COR21_SCAN',day,ed['id'],run)
    for entry in rows:
        print('COR21_PHOTO',json.dumps(entry,ensure_ascii=True,separators=(',',':')))
    # Only a technical recommendation. Editorial facts, attribution and QA still mandatory.
    if items is not None:
        print('COR21_FIRST_TECHNICAL_MATCH',next((r['key'] for r in rows if r.get('photo_check')), 'NONE'))
    print('COR21_MEASURED',sum('photo_check' in row for row in rows),'TECHNICAL_ONLY')


if __name__=='__main__':
    main()
