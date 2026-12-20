"""Read-only gate: resolve published editions from main, never the social branch."""
import argparse
import json
import pathlib
from datetime import date, datetime
from zoneinfo import ZoneInfo

from editorial_origin import SITE, verified_permalinks, validate_origin_membership


DUAL_SOURCE_FROM = "2026-12-20"


def latest_edition(root, today):
    editions = []
    for path in pathlib.Path(root).glob('edicoes/????-??-??/dados/edicao-*.json'):
        data = json.loads(path.read_text(encoding='utf-8'))
        day = path.parents[1].name
        date.fromisoformat(day)
        if data.get('status') != 'PUBLISHED' or day > today:
            continue
        # Daily source pool is frozen at the start of the earliest accepted
        # morning slot; an afternoon edition must not invalidate morning QA.
        # An older issue may be verified today after the cutoff, too.
        if today >= DUAL_SOURCE_FROM:
            verified = data.get('publishedVerifiedAt')
            if verified:
                stamp = datetime.fromisoformat(verified.replace('Z', '+00:00'))
                local = ZoneInfo('America/Sao_Paulo')
                if stamp.tzinfo is None:
                    stamp = stamp.replace(tzinfo=local)
                if stamp.astimezone(local) > datetime.fromisoformat(today+'T08:45:00-03:00'):
                    continue
        if data.get('id') != 'EC-' + day or data.get('date') != day:
            raise ValueError('Published edition has inconsistent identity: ' + str(path))
        if data.get('publicUrl') != SITE + '/edicoes/' + day + '/':
            raise ValueError('Published edition lacks canonical public URL: ' + day)
        if not data.get('publishedVerifiedAt') or not data.get('publicationEvidence'):
            raise ValueError('Published edition lacks recorded publication evidence: ' + day)
        if not (path.parents[1] / 'index.html').is_file():
            raise ValueError('Published edition HTML missing: ' + day)
        articles = sorted(p.parent.name for p in (path.parents[1] / 'materias').glob('*/index.html') if not p.parent.name.startswith('destaque-'))
        if not articles:
            raise ValueError('Published edition has no articles: ' + day)
        highlights, excluded = verified_permalinks(path.parents[1], data, require_home_links=day >= '2026-12-10')
        # A standalone summer issue must not displace the weekly magazine.
        # Mixed weekly editions have at least one non-summer editorial item.
        rows = [r for k in ('features', 'news', 'highlights') for r in data.get(k, [])
                if r.get('editorialStatus', 'PUBLISHED') == 'PUBLISHED']
        summer = data.get('editionKind') == 'SUMMER' or bool(rows and all(r.get('verao') is True for r in rows))
        editions.append({'summer_only': summer, 'id': data['id'], 'date': day, 'url': data['publicUrl'],
                         'publication_evidence': data['publicationEvidence'], 'articles': articles,
                         'highlights': highlights, 'excluded_highlights': excluded})
    if not editions:
        raise ValueError('NO_PUBLISHED_EDITION_IN_MAIN: source unavailable or no eligible edition; never infer from Instagram queue')
    latest = max(editions, key=lambda item: item['date'])
    if today < DUAL_SOURCE_FROM:
        return latest
    regular = max((e for e in editions if not e['summer_only']), key=lambda e: e['date'], default=None)
    summer = max((e for e in editions if e['summer_only']), key=lambda e: e['date'], default=None)
    active = sorted([e for e in (regular, summer) if e], key=lambda e: e['date'], reverse=True)
    if len(active) == 1:
        return active[0]
    return dict(latest, editions=active)


def inspect_queue(manifest, edition, today):
    from render_social import validate, validate_manifest
    validate_manifest(manifest)
    candidates = [p for p in manifest['posts'] if p.get('publish_local_date') == today
                  and p.get('approved') is True and p.get('eligibleForScheduling') is True]
    if len(candidates) != 1:
        raise ValueError('EDITORIAL_BLOCKED: expected one approved candidate for ' + today + ', found ' + str(len(candidates)))
    p = candidates[0]
    validate_origin_membership(p, edition)
    checked = date.fromisoformat(p['verified_at'])
    age = (date.fromisoformat(today) - checked).days
    if not 0 <= age <= 2 or p['valid_through_local_date'] < today:
        raise ValueError('Candidate facts are stale, future-dated or expired')
    if not validate(p):
        raise ValueError('Candidate is not eligible')
    return p['id']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--source-root', type=pathlib.Path, required=True)
    ap.add_argument('--manifest', type=pathlib.Path)
    ap.add_argument('--date', default=datetime.now(ZoneInfo('America/Sao_Paulo')).date().isoformat())
    args = ap.parse_args()
    date.fromisoformat(args.date)  # Every local calendar date has a regular slot.
    edition = latest_edition(args.source_root, args.date)
    print(json.dumps({'canonical_edition': edition}, ensure_ascii=False))
    if args.manifest:
        manifest = json.loads(args.manifest.read_text(encoding='utf-8'))
        candidate_id = inspect_queue(manifest, edition, args.date)
        from bridge_contract import EFFECTIVE, require_ready
        if args.date >= EFFECTIVE:
            ident, slots = require_ready(args.manifest.parent / 'ponte', args.source_root, edition, manifest, args.date)
            print('BRIDGE_READY_VERIFIED: ' + ident + ' slots=' + ','.join(slots))
        print('READY_TO_RENDER: ' + candidate_id)


if __name__ == '__main__':
    main()
