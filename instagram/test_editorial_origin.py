"""Offline tests using the existing real renderer validator, never publish."""
import json
import tempfile
import unittest
from pathlib import Path
from editorial_origin import SITE, highlight_registry, validate_origin_shape
from pipeline_preflight import latest_edition, inspect_queue
from test_image_policy import post
from render_social import validate, candidate_signature

DAY='2026-12-03'
TODAY='2026-12-04'
BASE=SITE+'/edicoes/'+DAY+'/'
SOURCE='https://example.org/official'
CARD='<section id="destaques"><article class="highlight"><h3>Fixture cultural</h3><a href="'+SOURCE+'">Fonte</a></article></section>'

class EditorialOriginTest(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        self.folder=self.root/'edicoes'/DAY
        (self.folder/'dados').mkdir(parents=True)
        (self.folder/'materias'/'blues').mkdir(parents=True)
        (self.folder/'materias'/'blues'/'index.html').write_text('fixture')
        self.data={'id':'EC-'+DAY,'date':DAY,'status':'PUBLISHED','publicUrl':BASE,'publishedVerifiedAt':DAY,'publicationEvidence':'synthetic-test','highlights':[{'id':'fixture','editionId':'EC-'+DAY,'editorialStatus':'PUBLISHED','title':'Fixture cultural','source':SOURCE}]}
        self.write()
    def write(self, body=CARD):
        (self.folder/'index.html').write_text(body)
        (self.folder/'dados'/('edicao-'+DAY+'.json')).write_text(json.dumps(self.data))
    def candidate(self):
        p=post('TEST-ONLY',TODAY)
        p.update(source_edition_id='EC-'+DAY,source_article_url=BASE+'#destaques',source_item_kind='highlight',source_item_id='fixture',verified_at=DAY,valid_through_local_date='2026-12-13')
        return p
    def run_gate(self,p):
        return inspect_queue({'brand':'ENTRESSALA','channel':'@entressala_','posts':[p]},latest_edition(self.root,TODAY),TODAY)
    def test_highlight_passes_real_validator(self):
        self.assertEqual(self.run_gate(self.candidate()),'TEST-ONLY')
    def test_missing_card(self):
        self.write('<section id="destaques"></section>')
        with self.assertRaisesRegex(ValueError,'not present'): self.run_gate(self.candidate())
    def test_source_mismatch(self):
        p=self.candidate(); p['factual_sources']=['https://example.org/other']
        with self.assertRaisesRegex(ValueError,'factual source'): self.run_gate(p)
    def test_other_id(self):
        p=self.candidate(); p['source_item_id']='unknown'
        with self.assertRaisesRegex(ValueError,'not present'): self.run_gate(p)
    def test_draft(self):
        self.data['highlights'][0]['editorialStatus']='DRAFT'; self.write()
        with self.assertRaisesRegex(ValueError,'not present'): self.run_gate(self.candidate())
    def test_wrong_edition_id(self):
        self.data['highlights'][0]['editionId']='EC-2026-11-26'; self.write()
        with self.assertRaisesRegex(ValueError,'not present'): self.run_gate(self.candidate())
    def test_fake_anchor(self):
        p=self.candidate(); p['source_article_url']=BASE+'#destaque-fixture'
        with self.assertRaisesRegex(ValueError,'not present'): self.run_gate(p)
    def test_exact_anchor(self):
        self.write(CARD.replace('class="highlight"','class="highlight" id="destaque-fixture"'))
        p=self.candidate(); p['source_article_url']=BASE+'#destaque-fixture'
        self.assertEqual(self.run_gate(p),'TEST-ONLY')
    def test_wrong_section(self):
        self.write(CARD.replace('id="destaques"','id="agenda"'))
        with self.assertRaisesRegex(ValueError,'not present'): self.run_gate(self.candidate())
    def test_url_traversal(self):
        p=self.candidate(); p.update(source_item_kind='article',source_item_id=None,source_article_url=BASE+'materias/../')
        with self.assertRaises(ValueError): validate_origin_shape(p)
    def test_dedupe_id(self):
        self.data['highlights'].append(dict(self.data['highlights'][0])); self.write()
        with self.assertRaisesRegex(ValueError,'Duplicate'): latest_edition(self.root,TODAY)
    def test_signature_binds_origin(self):
        p=self.candidate(); old=candidate_signature(p); p['source_item_id']='other'
        self.assertNotEqual(old,candidate_signature(p))
    def test_image_rights_still_required(self):
        p=self.candidate(); p['slides'][0]['license']='PUBLICLY AVAILABLE'
        with self.assertRaisesRegex(ValueError,'License not allowed'): self.run_gate(p)
    def test_no_candidate(self):
        with self.assertRaisesRegex(ValueError,'EDITORIAL_BLOCKED'):
            inspect_queue({'brand':'ENTRESSALA','channel':'@entressala_','posts':[]},latest_edition(self.root,TODAY),TODAY)
    def test_expired(self):
        p=self.candidate(); p['valid_through_local_date']=DAY
        with self.assertRaisesRegex(ValueError,'expired'): self.run_gate(p)
    def test_old_article(self):
        p=self.candidate(); p.pop('source_item_kind'); p.pop('source_item_id'); p['source_article_url']=BASE+'materias/blues/'
        self.assertEqual(self.run_gate(p),'TEST-ONLY')
