"""Offline, actual preflight and renderer; no publishing."""
import json, tempfile, unittest
from pathlib import Path
from editorial_origin import SITE,note_html,expected_pages
from pipeline_preflight import latest_edition,inspect_queue
from test_image_policy import post

DAY='2026-12-03'; TODAY='2026-12-04'; BASE=SITE+'/edicoes/'+DAY+'/'; SOURCE='https://example.org/official'
CARD='<section id="destaques"><article class="highlight"><h3>Fixture cultural</h3><a href="'+SOURCE+'">Fonte</a></article></section>'
class PermalinkTest(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.root=Path(t.name)
        self.folder=self.root/'edicoes'/DAY; (self.folder/'dados').mkdir(parents=True)
        (self.folder/'materias/blues').mkdir(parents=True); (self.folder/'materias/blues/index.html').write_text('fixture')
        self.row={'id':'fixture','editionId':'EC-'+DAY,'editorialStatus':'PUBLISHED','title':'Fixture cultural','source':SOURCE,'deck':'Descricao','date':DAY,'time':'19h','city':'Campinas','venue':'Teatro','service':'Gratuito'}
        self.data={'id':'EC-'+DAY,'date':DAY,'status':'PUBLISHED','publicUrl':BASE,'publishedVerifiedAt':DAY,'publicationEvidence':'fixture','highlights':[self.row]}
        self.write()
        self.page=self.folder/'materias/destaque-fixture/index.html'; self.page.parent.mkdir(); self.page.write_bytes(note_html(self.row,DAY).encode())
    def write(self,html=CARD):
        (self.folder/'index.html').write_text(html); (self.folder/'dados'/('edicao-'+DAY+'.json')).write_text(json.dumps(self.data))
    def candidate(self):
        p=post('TEST-ONLY',TODAY)
        p.update(source_edition_id='EC-'+DAY,source_article_url=BASE+'materias/destaque-fixture/',source_item_kind='highlight',source_item_id='fixture',verified_at=DAY,valid_through_local_date='2026-12-13')
        return p
    def run_gate(self,p):
        return inspect_queue({'brand':'ENTRESSALA','channel':'@entressala_','posts':[p]},latest_edition(self.root,TODAY),TODAY)
    def test_valid(self): self.assertEqual(self.run_gate(self.candidate()),'TEST-ONLY')
    def reject(self,p=None):
        with self.assertRaises(ValueError): self.run_gate(self.candidate() if p is None else p)
    def test_missing(self): self.page.unlink(); self.reject()
    def test_changed_bytes(self): self.page.write_text('fake'); self.reject()
    def test_no_card(self): self.write('<section id="destaques"></section>'); self.reject()
    def test_draft(self): self.row['editorialStatus']='DRAFT'; self.write(); self.reject()
    def test_other_edition(self): self.row['editionId']='EC-2026-11-26'; self.write(); self.reject()
    def test_source_missing(self):
        p=self.candidate(); p['factual_sources']=['https://example.org/other']; self.reject(p)
    def test_fake_slug(self):
        p=self.candidate(); p['source_item_id']='other'; self.reject(p)
    def test_fragment(self):
        p=self.candidate(); p['source_article_url']=BASE+'#destaques'; self.reject(p)
    def test_reserved_slug(self):
        p=self.candidate(); p.pop('source_item_kind'); p.pop('source_item_id'); self.reject(p)
    def test_unlicensed(self):
        p=self.candidate(); p['slides'][0]['license']='PUBLICLY AVAILABLE'; self.reject(p)
    def test_pd(self):
        p=self.candidate(); p['slides'][0].update(license='PUBLIC DOMAIN',license_url='https://creativecommons.org/publicdomain/mark/1.0/'); self.assertEqual(self.run_gate(p),'TEST-ONLY')
    def test_cc0(self):
        p=self.candidate(); p['slides'][0].update(license='CC0 1.0',license_url='https://creativecommons.org/publicdomain/zero/1.0/'); self.assertEqual(self.run_gate(p),'TEST-ONLY')
    def test_press_terms(self):
        p=self.candidate(); p['slides'][0].update(asset_type='authorized_photo',image_url='https://example.org/press/photo.jpg',source_page_url='https://example.org/press',permission_evidence_url='https://example.org/press-terms',instagram_use_allowed=True,license='PERMISSAO EDITORIAL'); self.assertEqual(self.run_gate(p),'TEST-ONLY')
    def test_future_links(self):
        self.assertIn('fixture',expected_pages(self.folder,self.data,True)[2])
        self.write(CARD.replace('</article>','<a href="materias/destaque-fixture/">Leia</a></article>'))
        self.assertFalse(expected_pages(self.folder,self.data,True)[2])
