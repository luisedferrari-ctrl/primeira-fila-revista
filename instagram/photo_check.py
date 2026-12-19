"""COR21. Measure originals, bind the approved file to the preview and reject drift."""
import hashlib
import io
import re
import json
from PIL import Image

FROM = '2026-12-15'
MIN_SIDE = 700
MIN_BYTES = 18_000
MAX_BYTES = 24 * 1024 * 1024
MAX_PIXELS = 48_000_000


def measure(data, name):
    if len(data) < MIN_BYTES:
        raise ValueError('Image unexpectedly small: ' + name)
    if len(data) > MAX_BYTES:
        raise ValueError('Image too large: ' + name)
    with Image.open(io.BytesIO(data)) as im:
        if min(im.size) < MIN_SIDE:
            raise ValueError('Image insufficiently resolved: {} {}'.format(name, im.size))
        if im.width * im.height > MAX_PIXELS:
            raise ValueError('Image pixel limit exceeded')
        im.load()
        pic = im.convert('RGB')
    digest = hashlib.sha256(data).hexdigest()
    pic.info['entressala_source_sha256'] = digest
    pic.info['entressala_source_bytes'] = len(data)
    return pic, dict(width=pic.width, height=pic.height, bytes=len(data), sha256=digest)


def proof(slide):
    p = slide.get('photo_check')
    if not isinstance(p, dict) or not all(type(p.get(k)) is int for k in ('width','height','bytes')):
        raise ValueError('COR21_MISSING_MEASUREMENT')
    if (min(p['width'],p['height']) < MIN_SIDE or p['width']*p['height'] > MAX_PIXELS
            or not MIN_BYTES <= p['bytes'] <= MAX_BYTES
            or not re.fullmatch('[a-f0-9]{64}', str(p.get('sha256','')))
            or not re.fullmatch('[1-9][0-9]{5,19}', str(p.get('run_id','')))):
        raise ValueError('COR21_INVALID_MEASUREMENT')
    return p


def verify(slide, pic):
    p = proof(slide)
    if (p['sha256'] != pic.info.get('entressala_source_sha256')
            or p['bytes'] != pic.info.get('entressala_source_bytes')
            or (p['width'], p['height']) != pic.size):
        raise ValueError('COR21_SOURCE_CHANGED')


def catalog(root, ed):
    if 'editions' in ed:
        for edition in ed['editions']:
            for entry in catalog(root, edition):
                yield dict(entry, key=edition['id']+':'+entry['key'])
        return
    folder = root/'edicoes'/ed['date']
    for kind, file, field in [('article','editorial_gate.json','units'),
                               ('highlight','visual_gate.json','highlights')]:
        path = folder/file
        if not path.is_file():
            continue
        for row in json.loads(path.read_text(encoding='utf-8')).get(field, []):
            if not row.get('source_url'):
                continue
            rights = row.get('rights') or {}
            result = dict(key=kind+':'+row['id'], url=row['source_url'], page=row.get('source_page_url') or rights.get('evidence_url') or row['source_url'])
            src = (folder/row.get('source_file','')).resolve()
            if src.is_relative_to(folder.resolve()) and src.is_file() and src.stat().st_size <= MAX_BYTES:
                data = src.read_bytes()
                if hashlib.sha256(data).hexdigest() == row.get('source_sha256'):
                    result['local'] = data
            yield result


def from_edition(folder, post, slide, url):
    """Try only the published original, with its manifest hash and today's measured hash."""
    ed = post.get('source_edition_id', '')
    if not re.fullmatch(r'EC-\d{4}-\d{2}-\d{2}', ed):
        return None
    from editorial_origin import validate_origin_shape
    key = ':'.join(validate_origin_shape(post))
    for entry in catalog(folder, {'date':ed[3:]}):
        if entry['key'] != key or entry['url'] != url or 'local' not in entry:
            continue
        if hashlib.sha256(entry['local']).hexdigest() == proof(slide)['sha256']:
            pic, _ = measure(entry['local'], url)
            verify(slide, pic)
            return pic
    return None
