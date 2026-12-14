import sys, pathlib, subprocess, os, json, datetime, zoneinfo, tempfile, unittest
import yaml
wf = yaml.safe_load(pathlib.Path('.github/workflows/entressala-imagens.yml').read_text())
steps = wf['jobs']['render']['steps']
script = next(s['run'] for s in steps if s.get('id')=='scope')
conditions = [s['name'].split()[0] for s in steps if s.get('if')=="steps.scope.outputs.qa_only != 'true'"]
assert conditions == ['Exigir','Renderizar','Gravar']
today=datetime.datetime.now(zoneinfo.ZoneInfo('America/Sao_Paulo')).date().isoformat()
pilot='entressala-piloto-2026-11'
def check(event='push', changed='code', day=False, wrong=False, branch=pilot, expected=False, blocked=False):
    with tempfile.TemporaryDirectory() as td:
        d=pathlib.Path(td)
        def git(*args):
            return subprocess.check_output(['git',*args],cwd=td,text=True).strip()
        git('init','-q')
        git('config','user.email','fixture@example.org')
        git('config','user.name','Isolated test')
        (d/'instagram').mkdir()
        mf=d/'instagram/fila-editorial.json'
        mf.write_text(json.dumps({'posts':[{'publish_local_date':today}] if day else []}))
        git('add','.')
        git('commit','-qm','before')
        before=git('rev-parse','HEAD')
        if changed in ['code','both']:
            (d/'instagram/render_social.py').write_text('# fixture')
            (d/'instagram/test_photo_recovery.py').write_text('# test')
            (d/'.github/workflows').mkdir(parents=True)
            (d/'.github/workflows/entressala-imagens.yml').write_text('# workflow fixture')
        if changed in ['queue','both']:
            mf.write_text(mf.read_text()+'\n')
        git('add','.')
        git('commit','-qm','after')
        out=d/'outputs'
        out.touch()
        env=dict(os.environ,BEFORE=before if not wrong else '0'*40,GITHUB_EVENT_NAME=event,
                 GITHUB_REF_NAME=branch,GITHUB_SHA=git('rev-parse','HEAD'),GITHUB_OUTPUT=str(out))
        if branch=='main':
            subprocess.run(['git','clone','-q','--local',td,str(d/'canonical-source')],check=True)
        result=subprocess.run(['bash','-e','-o','pipefail','-c',script],cwd=td,env=env,capture_output=True,text=True)
        if blocked:
            assert result.returncode != 0 and "MAIN_SYNC_BLOCKED" in result.stdout
        else:
            result.check_returncode()
        assert out.read_text()==('qa_only=true\n' if expected else '')
check(expected=True)
check(day=True)
check(changed='queue')
check(changed='both')
check(event='schedule')
check(event='workflow_dispatch')
check(wrong=True)
check(branch='main',blocked=True)  # mixed code and workflow, never a sync-only pass
print('PASS 8/8 maintenance scope cases')
