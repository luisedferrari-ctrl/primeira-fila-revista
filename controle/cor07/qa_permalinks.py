"""Browser QA over staged real edition bytes and additive pages, no publishing."""
import json,threading
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from playwright.sync_api import sync_playwright

root=Path('canonical-source').resolve(); edition=root/'edicoes/2026-12-03'
out=Path('cor07-results'); out.mkdir(exist_ok=True)
server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
base='http://127.0.0.1:'+str(server.server_port)+'/edicoes/2026-12-03/'
data=json.loads((edition/'dados/edicao-2026-12-03.json').read_text()); checks=[]
with sync_playwright() as p:
    browser=p.chromium.launch()
    for w,h in [(390,844),(1440,900)]:
        pg=browser.new_page(viewport={'width':w,'height':h})
        for row in data['highlights']:
            url=base+'materias/destaque-'+row['id']+'/'
            response=pg.goto(url,wait_until='load')
            assert response and response.status==200,url
            assert pg.locator('h1').inner_text()==row['title'],url
            assert row['deck'] in pg.locator('.deck').inner_text(),url
            assert row['service'] in pg.locator('.service').inner_text(),url
            assert pg.locator('a[href="'+row['source']+'"]').count()==1,url
            assert pg.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),url
            assert pg.locator('img').count()==0
            assert pg.evaluate("Array.from(document.styleSheets).some(s=>s.href&&s.href.endsWith('/estilo.css'))"),url
            assert pg.request.get(base).ok,url
            pg.screenshot(path=str(out/(str(w)+'-'+row['id']+'.png')),full_page=True)
            checks.append({'width':w,'id':row['id'],'http':200})
        pg.close()
    browser.close()
server.shutdown()
(out/'report.json').write_text(json.dumps(checks,ensure_ascii=False))
print('BROWSER_PERMALINKS_OK',len(checks),'views')
