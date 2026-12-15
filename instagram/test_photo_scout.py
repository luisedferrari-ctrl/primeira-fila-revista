"""Offline COR21 regressions. Only in-memory images and temporary files."""
import copy
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image, ImageDraw

import photo_check as pc
import photo_scout as scout
import render_social as render
import test_image_policy as fixtures

DAY='2026-12-15'
KEY='article:blues'
PAGE='https://example.org/news'
ORIG='https://example.org/uploads/picture.jpg'
SMALL=ORIG.replace('.jpg','-800x480.jpg')
RUN='12345678'


def encode(im):
    buf=io.BytesIO()
    im.save(buf,'JPEG',quality=91)
    return buf.getvalue()


class Qualification(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        full=Image.effect_noise((1200,720),65).convert('RGB')
        ImageDraw.Draw(full).ellipse((80,50,610,660),fill='red')
        cls.large=encode(full)
        cls.small=encode(full.resize((800,480)))
        cls.other=encode(Image.effect_noise((1200,720),55).convert('RGB'))
        cls.pic,meta=pc.measure(cls.large,ORIG)
        cls.metrics=dict(meta,run_id=RUN)

    def setUp(self):
        self.item=dict(key=KEY,url=SMALL,page=PAGE)
        self.data={SMALL:self.small,PAGE:('<img src="'+SMALL+'" srcset="'+ORIG+' 1200w">').encode(),ORIG:self.large}
        self.hist=fixtures.history()
        self.slide={'photo_check':self.metrics}
        self.post=fixtures.post('TEST-ONLY',DAY)
        self.post.update(source_item_id='blues',source_item_kind='article',valid_through_local_date=DAY,verified_at=DAY)
        self.post['slides'][0]['photo_check']=self.metrics
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)

    def fetch(self,url,page=False):
        v=self.data[url]
        if isinstance(v,Exception):raise v
        return v

    def scan(self,*entries):
        return scout.shortlist(entries or [self.item],{KEY,'highlight:b'},self.hist,RUN,self.fetch)

    def test_recovers_linked_full_size_and_keeps_registry_read_only(self):
        a=self.scan()[0]
        self.assertEqual(a['url'],ORIG)
        self.assertEqual(a['photo_check'],self.metrics)
        self.assertEqual(a['attempts'][0]['url'],SMALL)
        self.assertEqual(self.hist,fixtures.history())

    def test_never_guess_url(self):
        self.data[PAGE]=b'<img src="https://wrong.org/uploads/picture.jpg">'
        self.assertEqual(self.scan()[0]['reason'],'NO_SUITABLE_SIZE')

    def test_reject_unrelated_original(self):
        self.data[ORIG]=self.other
        self.assertEqual(self.scan()[0]['attempts'][-1]['reason'],'DIFFERENT_IMAGE')

    def test_try_alternative_before_next_story(self):
        self.data[PAGE]=b''
        backup={'key':KEY,'url':ORIG}
        rows=self.scan(self.item,dict(backup,key='highlight:b'),backup)
        self.assertEqual([r['key'] for r in rows if 'photo_check' in r],[KEY,'highlight:b'])

    def test_skip_bad_story_and_continue_on_timeout(self):
        self.data[SMALL]=TimeoutError()
        rows=self.scan(self.item,dict(key='highlight:b',url=ORIG))
        self.assertEqual(rows[0]['reason'],'TimeoutError')
        self.assertEqual(next(x for x in rows if x.get('photo_check'))['key'],'highlight:b')

    def test_unsupported_item_not_fetched(self):
        self.assertEqual(self.scan(dict(key='unknown',url='no-request')),[])

    def test_previously_used_bytes_rejected_across_channels(self):
        self.hist['used_sources']['other']={'source_image_sha256':self.metrics['sha256'],'channel':'Metricool'}
        self.assertNotIn('photo_check',self.scan()[0])

    def test_previously_used_visual_rejected(self):
        self.hist['visual_hashes'][render.image_visual_hash(self.pic)]={'post_id':'prior'}
        self.assertNotIn('photo_check',self.scan()[0])

    def test_content_size_and_dimensions(self):
        for raw in (b'jpeg',b'x'*18000,self.small,encode(Image.effect_noise((699,1300),60))):
            with self.assertRaises((ValueError,OSError)):pc.measure(raw,SMALL)
        self.assertEqual(pc.measure(encode(Image.effect_noise((700,900),60)),ORIG)[0].size,(700,900))

    def test_before_approval_and_legacy(self):
        self.assertTrue(render.validate(self.post))
        del self.post['slides'][0]['photo_check']
        with self.assertRaisesRegex(ValueError,'COR21_MISSING'):render.validate(self.post)
        self.post['publish_local_date']='2026-12-14'
        self.assertTrue(render.validate(self.post))

    def test_invalid_proof_fails_closed(self):
        for k,v in [('width',699),('height',480),('bytes',17999),('sha256','none'),('run_id',True),('height',True)]:
            with self.subTest(k=k),self.assertRaises(ValueError):pc.proof(dict(photo_check=dict(self.metrics,**{k:v})))

    def test_drift_on_new_download(self):
        pc.verify(self.slide,self.pic)
        for k,v in [('width',1201),('height',719),('bytes',56789),('sha256','a'*64)]:
            with self.subTest(k=k),self.assertRaisesRegex(ValueError,'COR21_SOURCE_CHANGED'):
                pc.verify(dict(photo_check=dict(self.metrics,**{k:v})),self.pic)

    def test_canonical_copy_must_be_identical_and_same_story(self):
        d=self.root/'edicoes'/'2026-11-19'
        d.mkdir(parents=True)
        src=d/'a.jpg'
        src.write_bytes(self.large)
        (d/'editorial_gate.json').write_text(json.dumps(dict(units=[dict(id='blues',source_file='a.jpg',source_url=ORIG,source_sha256=self.metrics['sha256'])])))
        self.assertEqual(pc.from_edition(self.root,self.post,self.slide,ORIG).size,(1200,720))
        self.assertIsNone(pc.from_edition(self.root,self.post,self.slide,SMALL))
        src.write_bytes(self.other)
        self.assertIsNone(pc.from_edition(self.root,self.post,self.slide,ORIG))

    def test_no_private_or_insecure_destination(self):
        for url in ['http://example.org/a','https://127.0.0.1/a','https://user:pass@example.org/a','https://localhost/x','https://example.org:8443/a']:
            with self.assertRaises(ValueError):scout.public(url)
        with patch.object(scout.socket,'getaddrinfo',return_value=[(None,None,None,None,('10.0.0.1',443))]):
            with self.assertRaisesRegex(ValueError,'NON_PUBLIC_HOST'):scout.public(ORIG)

    def test_pause_resume_and_wrong_attempt(self):
        start={'date':DAY,'slot':'09','at':DAY+'T09:00:00-03:00','version':'entressala-bridge-v1','status':'STARTED','origin':'AGENDADA','attempt_id':'TEST-START-09'}
        a=self.root/'ponte'/DAY/'09-start.json'
        b=self.root/'triagem'/DAY/'09-01.json'
        for f in [a,b]:f.parent.mkdir(parents=True)
        a.write_text(json.dumps(start))
        a1='instagram/ponte/'+DAY+'/09-start.json'
        b1='instagram/triagem/'+DAY+'/09-01.json'
        self.assertIsNone(scout.request([a1],DAY,self.root))
        for attempt in ['WRONG',start['attempt_id']]:
            b.write_text(json.dumps(dict(attempt_id=attempt,photos=[self.item])))
            if attempt=='WRONG':
                with self.assertRaises(ValueError):scout.request([b1],DAY,self.root)
            else:self.assertEqual(scout.request([b1],DAY,self.root),[self.item])
        self.assertEqual(json.loads(a.read_text()),start)
        for paths in [[a1,b1],[b1.replace(DAY,'2026-12-14')],['instagram/fila-editorial.json']]:
            with self.assertRaises(ValueError):scout.request(paths,DAY,self.root)

    def test_repeat_deterministic_and_no_publication(self):
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(2) as pool:
            a,b=pool.map(lambda x:self.scan(),[1,2])
        self.assertEqual(a,b)
        self.assertEqual(self.hist,fixtures.history())

    def test_scout_is_read_only_no_clock(self):
        yml=(Path(__file__).resolve().parents[1]/'.github/workflows/entressala-triagem-foto.yml').read_text()
        self.assertIn('contents: read',yml)
        self.assertIn('instagram/ponte/*/*-start.json',yml)
        self.assertEqual(yml.count('persist-credentials: false'),2)
        for token in ('schedule:', 'workflow_dispatch:', 'contents: write','git push','secrets.','render_social.py'):
            self.assertNotIn(token,yml)

    def test_missing_yesterday_cannot_block_today_and_cache_is_bound(self):
        from datetime import datetime
        class Clock(datetime):
            @classmethod
            def now(cls, tz=None):
                return cls(2026,12,15,10,0,tzinfo=tz)
        root=self.root/'instagram'
        root.mkdir()
        older=fixtures.post('OLD','2026-12-14')
        older.update(publish_local_date='2026-12-15',valid_through_local_date='2026-12-22')
        older['slides'][0]['file']='SmallAndUnrendered.jpg'
        current=copy.deepcopy(self.post)
        current.update(publish_local_date='2026-12-16',valid_through_local_date='2026-12-22')
        mf=root/'fila-editorial.json'
        mf.write_text(json.dumps(dict(brand="ENTRESSALA",channel="@entressala_",posts=[older,current])))
        class NextDay(Clock):
            @classmethod
            def now(cls,tz=None):return cls(2026,12,16,9,0,tzinfo=tz)
        hist=root/'image-history.json'
        with patch.object(render,'datetime',NextDay),patch.object(render,'ROOT',root),patch.object(render,'IMAGE_HISTORY_FILE',hist),patch.object(render,'ASSET_DIR',root/'assets'),patch.object(render,'fetch_photo',return_value=self.pic.copy()) as download:
            render.render(mf)
            row=json.loads((root/'fila-publicavel.json').read_text())['posts']
            self.assertEqual(len(row),1)
            self.assertFalse(row[0]['assetsReady'])
            self.assertEqual(row[0]['editorial_qa']['status'],'PENDING_REVIEW')
            render.render(mf)
            self.assertEqual(download.call_count,1)
            state=json.loads(hist.read_text())
            state['used_sources'][render.image_key(current['slides'][0])]['source_image_sha256']='0'*64
            hist.write_text(json.dumps(state))
            with self.assertRaisesRegex(ValueError,'COR21_CACHE_MISMATCH'):
                render.render(mf)

    def test_changed_file_cannot_save_queue(self):
        from datetime import datetime
        class Clock(datetime):
            @classmethod
            def now(cls,tz=None):return cls(2026,12,15,10,0,tzinfo=tz)
        mf=self.root/'fila-editorial.json'
        mf.write_text(json.dumps(dict(brand="ENTRESSALA",channel="@entressala_",posts=[self.post])))
        broken=pc.measure(self.other,ORIG)[0]
        with patch.object(render,'datetime',Clock),patch.object(render,'ROOT',self.root),patch.object(render,'ASSET_DIR',self.root/'assets'),patch.object(render,'IMAGE_HISTORY_FILE',self.root/'history.json'),patch.object(render,'fetch_photo',return_value=broken):
            with self.assertRaisesRegex(ValueError,'COR21_SOURCE_CHANGED'):render.render(mf)
        self.assertFalse((self.root/'fila-publicavel.json').exists())
        self.assertFalse((self.root/'history.json').exists())
