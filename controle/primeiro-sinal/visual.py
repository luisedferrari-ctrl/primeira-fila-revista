"""Local-only layout tests of the actual renderer output. No mailbox or outgoing request."""
import json, os, subprocess, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
dir_=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
    cases=Path(tmp)/'cases.json'
    subprocess.run(['node',str(dir_/'test.js'),str(cases)],check=True)
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None)
    page=browser.new_page()
    requests=[]
    page.on('request',lambda r:requests.append(r.url))
    page.route('**/*',lambda r:r.abort())
    count=0
    for i,m in enumerate(json.loads(cases.read_text())):
        for w in [320,360,375,390,414,600,620,640,768,1440]:
            page.set_viewport_size({'width':w,'height':844})
            page.set_content(m['html'])
            assert page.locator('h1').inner_text()==m['primeiro_sinal']['atracao']
            assert page.locator('a').count()==1 and page.locator('a').get_attribute('href')==m['primeiro_sinal']['url']
            assert page.locator('.arco').count()==5
            assert page.locator('a').bounding_box()['height']>=44
            assert page.locator('table table').first.bounding_box()['width']<=601
            assert page.evaluate('document.documentElement.scrollWidth')<=w,(i,w,'width')
            assert page.locator('.stub').bounding_box()['x']+page.locator('.stub').bounding_box()['width']<=w+1
            assert page.locator('.dia').inner_text()==m['primeiro_sinal']['dia']
            assert page.evaluate('''() => {const rect=k=>document.querySelector(k).getBoundingClientRect();
                return rect('.botao').bottom<=rect('.stub').top && rect('.nome').bottom<=rect('.aviso').top}''')
            if os.environ.get('SAVE_PREVIEW') and w in (320,390,1440):
                page.screenshot(path=f'test-{i}-{w}.png',full_page=True)
            count+=1
    assert not requests,requests
    print('VISUAL_OK',count,'remote requests',len(requests))
    browser.close()
