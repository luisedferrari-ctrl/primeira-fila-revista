"""Vinculo de pauta regular a edicao publicada. Sem rede ou escrita."""
import re
import argparse
import json
from datetime import date
from pathlib import Path
from html import escape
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
            if SLUG.fullmatch(slug) and not slug.startswith('destaque-') and (sid is None or sid == slug):
                return kind, slug
    elif kind == 'highlight' and isinstance(sid, str) and SLUG.fullmatch(sid):
        if url == base + 'materias/destaque-' + sid + '/':
            return kind, sid
    raise ValueError('Source edition article URL missing or mismatched')


def active_editions(edition):
    return edition.get('editions', [edition])


def inventory_key(edition, edition_id, kind, sid):
    key = kind + ':' + sid
    return edition_id + ':' + key if 'editions' in edition else key


def validate_origin_membership(post, edition):
    edition = next((e for e in active_editions(edition) if post.get('source_edition_id') == e['id']), None)
    if edition is None:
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


def note_html(row, day):
    """Permalink de nota compacta ja publicada. Nenhum fato ou imagem novo."""
    e=lambda s: escape(str(s),quote=True).replace('&#x27;','&#39;')
    title=e(row['title'])
    when=e(row['date'])+(' · '+e(row['time']) if row.get('time') else '')
    where=' · '.join(e(row[k]) for k in ('venue','city') if row.get(k))
    return ('<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<title>'+title+' | ENTRESSALA</title><link rel="stylesheet" href="../../estilo.css"></head><body>'
            '<header class="mast wrap"><a class="logo" href="../../">ENTRESSALA<em>.</em></a>'
            '<div class="issue">DESTAQUE · '+e(day)+'</div></header>'
            '<main class="wrap"><article class="article"><a class="back" href="../../#destaques">← VOLTAR AOS DESTAQUES</a>'
            '<div class="tag">CURADORIA · '+e(row['city'])+'</div><h1>'+title+'</h1>'
            '<p class="deck">'+e(row['deck'])+'</p><aside><h2>Informações de serviço</h2>'
            '<div class="service"><p><strong>Quando:</strong> '+when+'<br><strong>Onde:</strong> '+where+
            '<br><strong>Serviço:</strong> '+e(row['service'])+'</p>'
            '<a rel="noopener" href="'+e(row['source'])+'">Fonte oficial / ingressos ↗</a></div></aside>'
            '<p>Informações da edição de '+e(day)+'; confirme alterações e disponibilidade na fonte oficial.</p>'
            '<a class="read" href="../../#destaques">Voltar à edição ↗</a></article></main>'
            '<footer class="foot"><div class="wrap"><strong>ENTRESSALA.</strong></div></footer></body></html>\n')


class HomeLinks(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links=set()
    def handle_starttag(self, tag, attrs):
        if tag=='a':
            self.links.add(dict(attrs).get('href'))


def expected_pages(root,data,require_home_links=False):
    root=Path(root)
    day=data['date']; date.fromisoformat(day)
    if data['id']!='EC-'+day:
        raise ValueError('Invalid edition identity')
    edition_url=SITE+'/edicoes/'+day+'/'
    html=(root/'index.html').read_text(encoding='utf-8')
    articles=sorted(p.parent.name for p in (root/'materias').glob('*/index.html') if not p.parent.name.startswith('destaque-'))
    reg,excluded=highlight_registry(data,html,articles,edition_url)
    rows={r['id']:r for r in data.get('highlights',[]) if r.get('editorialStatus')=='PUBLISHED'}
    links=HomeLinks(); links.feed(html)
    pages={}
    for sid in list(reg):
        row=rows[sid]
        slug='destaque-'+sid
        if not all(isinstance(row.get(k),str) and row[k].strip() for k in ('title','deck','date','city','service','source')):
            excluded[sid]='compact note missing service or description'
        elif require_home_links and not ({'materias/'+slug+'/','./materias/'+slug+'/'} & links.links):
            excluded[sid]='missing navigation link in edition'
        if sid in excluded:
            reg.pop(sid); continue
        pages['materias/'+slug+'/index.html']=note_html(row,day)
        reg[sid]['url']=edition_url+'materias/'+slug+'/'
    return pages,reg,excluded


def verified_permalinks(root,data,require_home_links=False):
    pages,reg,excluded=expected_pages(root,data,require_home_links)
    for sid in list(reg):
        rel='materias/destaque-'+sid+'/index.html'
        p=Path(root)/rel
        if not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(Path(root).resolve()) or p.read_bytes()!=pages[rel].encode('utf-8'):
            excluded[sid]='canonical compact-note page absent or differs from published record'
            reg.pop(sid)
    return reg,excluded


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--edition-root',type=Path,required=True)
    ap.add_argument('--check',action='store_true')
    ap.add_argument('--require-home-links',action='store_true')
    args=ap.parse_args()
    manifests=list((args.edition_root/'dados').glob('edicao-????-??-??.json'))
    if len(manifests)!=1: raise ValueError('Expected one edition manifest')
    data=json.loads(manifests[0].read_text(encoding='utf-8'))
    pages,reg,excluded=expected_pages(args.edition_root,data,args.require_home_links)
    if excluded: raise ValueError('HIGHLIGHT_SOURCE_BLOCKED: '+str(excluded))
    if args.check:
        _,rejected=verified_permalinks(args.edition_root,data,args.require_home_links)
        if rejected: raise ValueError('HIGHLIGHT_PERMALINK_BLOCKED: '+str(rejected))
    else:
        for rel,content in pages.items():
            p=args.edition_root/rel
            if p.is_symlink() or not p.resolve().is_relative_to(args.edition_root.resolve()) or (p.exists() and p.read_bytes()!=content.encode('utf-8')):
                raise ValueError('Refusing to replace existing file: '+rel)
        for rel,content in pages.items():
            p=args.edition_root/rel; p.parent.mkdir(parents=True,exist_ok=True)
            if not p.exists(): p.write_bytes(content.encode('utf-8'))
    print('HIGHLIGHT_PERMALINKS_OK',len(pages),sorted(pages))


if __name__=='__main__':
    main()
