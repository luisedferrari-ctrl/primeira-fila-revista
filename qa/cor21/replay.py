"""Read live public sources for the archived 14 Dec failure. Local QA only."""
import json,sys,os
from pathlib import Path
sys.path.insert(0,'instagram')
import photo_scout as scout
import photo_check as pc
import render_social as render

root=Path('canonical-source')
ed=scout.latest_edition(root,'2026-12-14')
inputs=list(scout.catalog(root,ed))
assert len(inputs)==15 and all('local' in i for i in inputs)
small=next(i for i in inputs if i['key']=='article:vila-papai-noel')
prior=json.loads(Path('before.json').read_text())
live=scout.load_image_history()
def scan(items, history):
    return scout.shortlist(items,scout.inventory(root,ed),history,os.environ["GITHUB_RUN_ID"])
result=scan([small],prior)[0]
print('COR21_REAL',result,flush=True)
assert result['method']=='linked_full_size'
m=result['photo_check']
assert (m['width'],m['height'])==(1200,720)
photo=pc.measure(scout.get(result['url']),result['url'])[0]
slide={'photo_check':m}
pc.verify(slide,photo)
p=json.loads(Path('instagram/fila-editorial.json').read_text())['posts'][-1]
assert result['url']==p['slides'][0]['image_url']
assert m['sha256']==json.loads(Path('instagram/assets',p['id'],'QA-PREVIEW.json').read_text())['source_sha256'][0]
assert not scan([dict(small,url=result['url'],local=scout.get(result['url']))],live)[0].get('photo_check')
alternate=next(i for i in inputs if i['key']=='highlight:presepios')
r=scan([alternate],live)[0]
assert 'photo_check' in r
alt={'source_edition_id':ed['id'],'source_item_id':'presepios','source_item_kind':'highlight','source_article_url':ed['highlights']['presepios']['url']}
assert pc.from_edition(root,alt,r,r['url']) is not None
print('COR21_OK real thumbnail, full original, hash, dedupe, unused alternative',r['key'],r['photo_check']['width'],r['photo_check']['height'])
# Whole production scout on the actual historical receipt in a temp checkout.
# Frozen historical clock exists only in this test process. No STARTED or FINAL is created.
from unittest.mock import patch
from datetime import datetime
class Archive(datetime):
    @classmethod
    def now(cls,tz=None):
        return cls(2026,12,14,9,0,tzinfo=tz)
with patch.object(scout,'datetime',Archive),patch.dict(os.environ,BEFORE='1bfd4ad047c9e7fbe52c42a2df16a51acc51f938',GIT_DIR=str(Path('../history/.git').resolve())),patch.object(scout,'load_image_history',return_value=prior):
    print('ISOLATED_HISTORY_READ_ONLY')
    scout.main()
