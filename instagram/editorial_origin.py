"""Vinculo de pauta regular a edicao publicada. Sem rede ou escrita."""
import re
from html.parser import HTMLParser
from urllib.parse import urlsplit

SITE = 'https://primeira-fila-revista.pages.dev'
SLUG = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*\Z')
EDITION = re.compile(r'EC-\d{4}-\d{2}-\d{2}\Z')


def normalized(value):
    return ' '.join(str(value or '').split())


class HighlightCards(HTMLParser):
    """Extrai titulo e fonte do MESMO card dentro de #destaques."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.section_depth = 0
        self.in_highlights = False
        self.seen_section = 0
        self.article_depth = 0
        self.in_title = False
        self.card = None
        self.cards = []
        self.ids = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get('id'):
            ident = attrs['id']
            self.ids[ident] = self.ids.get(ident, 0) + 1
        if tag == 'section':
            if self.section_depth == 0 and attrs.get('id') == 'destaques':
                self.in_highlights = True
                self.seen_section += 1
            self.section_depth += 1
        if not self.in_highlights:
            return
        if tag == 'article':
            self.article_depth += 1
            if self.article_depth == 1 and 'highlight' in attrs.get('class', '').split():
                self.card = {'id': attrs.get('id'), 'title': [], 'links': set()}
        if self.card is not None:
            if tag == 'h3':
                self.in_title = True
            elif tag == 'a' and attrs.get('href'):
                self.card['links'].add(attrs['href'])

    def handle_data(self, data):
        if self.in_title and self.card is not None:
            self.card['title'].append(data)

    def handle_endtag(self, tag):
        if self.in_highlights:
            if tag == 'h3':
                self.in_title = False
            if tag == 'article' and self.article_depth:
                self.article_depth -= 1
                if self.article_depth == 0 and self.card is not None:
                    self.card['title'] = normalized(''.join(self.card['title']))
                    self.cards.append(self.card)
                    self.card = None
            if tag == 'section' and self.section_depth == 1:
                self.in_highlights = False
        if tag == 'section' and self.section_depth:
            self.section_depth -= 1


def highlight_registry(data, html, articles, edition_url):
    """Somente registros PUBLISHED, ID da edicao correto e card real no HTML."""
    parser = HighlightCards()
    parser.feed(html)
    parser.close()
    highlights = data.get('highlights', [])
    if not isinstance(highlights, list):
        raise ValueError('Invalid highlights array')
    result, excluded, seen = {}, {}, set(articles)
    for row in highlights:
        if not isinstance(row, dict):
            raise ValueError('Invalid highlight record')
        if row.get('editorialStatus') != 'PUBLISHED':
            continue
        sid = row.get('id')
        if not isinstance(sid, str) or not SLUG.fullmatch(sid):
            raise ValueError('Published highlight has invalid ID')
        if sid in seen:
            raise ValueError('Duplicate published source ID: ' + sid)
        seen.add(sid)
        if row.get('editionId') != data['id']:
            excluded[sid] = 'edition ID mismatch'
            continue
        title = normalized(row.get('title'))
        source = row.get('source')
        try:
            parsed = urlsplit(source or '')
            valid_source = isinstance(source, str) and parsed.scheme == 'https' and bool(parsed.hostname) and not parsed.username and not parsed.password and not re.search(r'\s', source)
        except (ValueError, TypeError, AttributeError):
            valid_source = False
        if not title or not valid_source:
            excluded[sid] = 'title or factual source missing'
            continue
        matches = [c for c in parser.cards if c['title'] == title and source in c['links']]
        if parser.seen_section != 1 or parser.ids.get('destaques') != 1 or len(matches) != 1:
            excluded[sid] = 'no unique matching published card'
            continue
        anchor = 'destaque-' + sid
        exact = matches[0]['id'] == anchor and parser.ids.get(anchor) == 1
        url = edition_url + '#' + (anchor if exact else 'destaques')
        result[sid] = {'id': sid, 'kind': 'highlight', 'url': url,
                       'title': title, 'factual_source': source}
    return result, excluded


def validate_origin_shape(post):
    """Valida sintaxe antes do render; membership exige preflight em main."""
    edition = post.get('source_edition_id')
    url = post.get('source_article_url')
    if not isinstance(edition, str) or not EDITION.fullmatch(edition) or not isinstance(url, str):
        raise ValueError('Source edition article URL missing or mismatched')
    base = SITE + '/edicoes/' + edition[3:] + '/'
    kind = post.get('source_item_kind', 'article')
    sid = post.get('source_item_id')
    if kind == 'article':
        prefix = base + 'materias/'
        if url.startswith(prefix) and url.endswith('/'):
            slug = url[len(prefix):-1]
            if SLUG.fullmatch(slug) and (sid is None or sid == slug):
                return kind, slug
    elif kind == 'highlight' and isinstance(sid, str) and SLUG.fullmatch(sid):
        if url in (base + '#destaques', base + '#destaque-' + sid):
            return kind, sid
    raise ValueError('Source edition article URL missing or mismatched')


def validate_origin_membership(post, edition):
    if post.get('source_edition_id') != edition['id']:
        raise ValueError('Candidate does not use latest published edition in main')
    kind, sid = validate_origin_shape(post)
    if kind == 'article':
        if sid in edition['articles']:
            return
    else:
        match = edition.get('highlights', {}).get(sid)
        if match and match['url'] == post['source_article_url']:
            if match['factual_source'] in post.get('factual_sources', []):
                return
            raise ValueError('Candidate highlight factual source is not present in factual_sources')
    raise ValueError('Candidate source article or highlight is not present in main')
