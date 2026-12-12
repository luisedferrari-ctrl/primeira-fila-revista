"""Offline synthetic cases for the reusable e-mail workflow. Requires PyYAML, Pillow and Playwright."""
import json, os, pathlib, subprocess, sys, tempfile, yaml
from PIL import Image
from hashlib import sha256
from pathlib import Path

repo = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(repo/'controle/cor05'))
from test_revista_template import TemplateTests
src = repo/'controle/cor05/entressala-email-qa.yml'
steps = yaml.safe_load(src.read_bytes())['jobs']['validate']['steps']
validate, browser, canonical = [s['run'] for s in steps if s.get('name')]
for part in (validate, browser, canonical):
    subprocess.run(['bash','-n'], input=part, text=True, check=True)
for part in (validate, browser):
    compile(part.split("<<'PY'\n")[1].split('\nPY')[0], str(src), 'exec')

def shell(script, root, env, ok):
    r = subprocess.run(['bash','-eo','pipefail','-c',script], cwd=root, env=env, text=True, capture_output=True)
    if ok != (r.returncode == 0):
        raise RuntimeError((r.stdout + r.stderr)[-1600:])

def check(case, day, count):
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        demo=TemplateTests()
        demo.setUp()
        try:
            demo.root=tmp/'edicoes'/day
            demo.meta.update(date=day,id='EC-'+day)
            demo.packet['id']=demo.visual['id']='EC-'+day
            if count==3:
                del demo.visual['email_units']['d']
            demo.write()
            (demo.root/'assets').mkdir()
            for i,unit in enumerate(demo.packet['units']):
                Image.new('RGB',(300,180),(15,60*i,55)).save(demo.root/unit['final_file'])
            if case=='mismatch':
                demo.packet['id']='EC-2099-01-01'
            (demo.root/'editorial_gate.json').write_text(json.dumps(demo.packet))
            env = dict(os.environ, GITHUB_ENV=str(tmp/'env'), GITHUB_REF_NAME='entressala-edicao-'+day)
            if case=='bad-branch':
                env['GITHUB_REF_NAME']='unrelated'
            reject = case in ('bad-branch','mismatch','invalid-date')
            shell(validate,tmp,env,not reject)
            if reject:
                assert not (tmp/'env').exists()
            else:
                assert (tmp/'env').read_text()=='EDITION_DATE='+day+'\n'
                env['EDITION_DATE']=day
                if case=='missing':
                    (demo.root/'assets/a.jpg').unlink()
                if case=='wrong-image':
                    html=demo.root/'email-preview.html'
                    html.write_text(html.read_text().replace('assets/b.jpg','assets/a.jpg'))
                if '--structural' not in sys.argv:
                    shell(browser,tmp,env,case=='ok')
                    data=json.loads((tmp/'email-qa/report.json').read_text())
                    assert data['verdict']==('PASS' if case=='ok' else 'BLOCKED')
                    assert data['edition']=='EC-'+day
                    assert data['email_sha256']==sha256((demo.root/'email-preview.html').read_bytes()).hexdigest()
                    assert [c['width'] for c in data['checks']]==[390,1440]
                    assert all(len(c['images'])==count for c in data['checks'])
                    for w in (390,1440):
                        assert (tmp/f'email-qa/email-{w}.png').stat().st_size>500
                    (tmp/'controle').symlink_to(repo/'controle', target_is_directory=True)
                    # Browser success cannot approve a synthetic packet without actual rights/review.
                    shell(canonical,tmp,env,False)
                else:
                    print('structural checks only, no browser')
            print('OK',case,day,count,flush=True)
        finally:
            demo.doCleanups()
for case,day,count in [('bad-branch','2099-03-19',4),('mismatch','2099-03-19',4),
                      ('invalid-date','2099-02-30',3),('ok','2099-03-19',4),
                      ('ok','2099-03-26',3),('missing','2099-03-26',3),('wrong-image','2099-03-19',4)]:
    check(case,day,count)
