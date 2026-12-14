"""COR16 regression. Frozen historical input, private temporary Git remote, no network."""
import contextlib
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import requests
import yaml
from PIL import Image

CODE, SOURCE, ARCHIVE = [Path(s).resolve() for s in sys.argv[1:4]]
sys.path.insert(0, str(CODE / "instagram"))
import pipeline_preflight as preflight
import render_fallback as fallback
import render_social as renderer

DAY = "2026-12-13"
BRANCH = fallback.BRANCH
QUEUE = Path("instagram/fila-editorial.json")
OUTPUT = Path("instagram/fila-publicavel.json")
SIGNAL = Path(fallback.PREFIX) / (DAY + ".json")
RECEIPTS = Path("instagram/ponte") / DAY
SHA = "a509089c2c05433c1b2170d449ebdd71460fad6e4f4d6d0c76b318e4020ea8f4"
WORKFLOW = CODE / ".github/workflows/entressala-imagens.yml"
STEPS = yaml.safe_load(WORKFLOW.read_text())["jobs"]["render"]["steps"]
SAVE, = [s["run"] for s in STEPS if "git push origin HEAD:" in s.get("run","")]


def git(*args):
    return subprocess.check_output(["git", *args], text=True, stderr=subprocess.STDOUT).strip()


class Triggers(unittest.TestCase):
    def test_event_contract(self):
        spec=yaml.safe_load(WORKFLOW.read_text())
        # PyYAML 1.1 loads the key "on" as boolean true.
        events=spec.get("on",spec.get(True))
        self.assertEqual(set(events),{"push","workflow_dispatch"})
        self.assertEqual(set(events["push"]["branches"]),{BRANCH,"main"})
        for path in ["instagram/fila-editorial.json","instagram/contingencia/*.json"]:
            self.assertIn(path,events["push"]["paths"])
        self.assertEqual(spec["concurrency"]["cancel-in-progress"],False)
        self.assertFalse(any("continue-on-error" in step for step in STEPS))

    def test_main_sync_only(self):
        scope,=[s["run"] for s in STEPS if s.get("id")=="scope"]
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"output"
            env={"GITHUB_EVENT_NAME":"push","GITHUB_REF_NAME":"main",
                 "GITHUB_OUTPUT":str(out),"PATH":os.environ["PATH"]}
            checkout=Path(tmp)/"canonical-source"
            checkout.mkdir()
            def local(*args):
                return subprocess.check_output(["git",*args],cwd=checkout,text=True,stderr=subprocess.STDOUT).strip()
            local("init","-b","main")
            local("config","user.name","Isolated QA")
            local("config","user.email","qa@example.invalid")
            local("commit","--allow-empty","-m","ISOLATED_TEST baseline")
            env["BEFORE"]=local("rev-parse","HEAD")
            wf=checkout/".github/workflows/entressala-imagens.yml"
            wf.parent.mkdir(parents=True)
            shutil.copyfile(WORKFLOW,wf)
            local("add",".")
            local("commit","-m","ISOLATED_TEST sync")
            env["GITHUB_SHA"]=local("rev-parse","HEAD")
            def run():
                return subprocess.run(["bash","-eo","pipefail","-c",scope],cwd=tmp,env=env,capture_output=True,text=True)
            self.assertEqual(run().returncode,0)
            self.assertEqual(out.read_text().strip(),"qa_only=true")
            out.unlink()
            current=env["GITHUB_SHA"]
            env["GITHUB_SHA"]="a"*40
            self.assertNotEqual(run().returncode,0)
            self.assertFalse(out.exists())
            env["BEFORE"]=current
            wf.write_text("changed")
            (checkout/"other").write_text("mixed")
            local("add",".")
            local("commit","-m","ISOLATED_TEST mixed")
            env["GITHUB_SHA"]=local("rev-parse","HEAD")
            self.assertNotEqual(run().returncode,0)
            self.assertFalse(out.exists())
        for proc in ("python instagram/pipeline_preflight.py","python instagram/render_social.py","git push origin HEAD:"):
            step,=[s for s in STEPS if proc in s.get("run","")]
            self.assertEqual(step["if"],"steps.scope.outputs.qa_only != 'true'")


class Recovery(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        work = root / "worker"
        work.mkdir()
        self.enterContext(contextlib.chdir(work))
        self.enterContext(patch.dict(os.environ, dict(
            PATH=os.environ["PATH"], HOME=str(root), GIT_ALLOW_PROTOCOL="file",
            GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0"), clear=True))
        self.remote = str(root / "isolated.git")
        git("init", "--bare", "--initial-branch="+BRANCH, self.remote)
        git("init","--initial-branch="+BRANCH)
        git("config","user.name","Isolated QA")
        git("config","user.email","qa@example.invalid")
        git("remote","add","origin",self.remote)
        shutil.copytree(CODE/RECEIPTS,RECEIPTS)
        self.data = json.loads((SOURCE/QUEUE).read_bytes())
        self.data["posts"] = [p for p in self.data["posts"] if p["publish_local_date"]==DAY]
        self.post, = self.data["posts"]
        self.assertNotIn("editorial_review",self.post)
        QUEUE.write_text(json.dumps(self.data,ensure_ascii=False))
        self.photo = (ARCHIVE/"edicoes/2026-12-10/assets/natal-jundiai.jpg").read_bytes()
        self.assertEqual(hashlib.sha256(self.photo).hexdigest(),SHA)
        self.now = datetime.fromisoformat(DAY+"T12:27:03-03:00")
        self.folder = Path("instagram/assets") / self.post["id"]
        for field, value in dict(ROOT=QUEUE.parent, ASSET_DIR=self.folder.parent,
                                 IMAGE_HISTORY_FILE=QUEUE.parent/"image-history.json",
                                 SOURCE=QUEUE, PUBLISH_FILE=OUTPUT).items():
            self.enterContext(patch.object(renderer,field,value))
        shutil.copyfile(SOURCE/"instagram/image-history.json",renderer.IMAGE_HISTORY_FILE)
        self.head=self.commit("ISOLATED_TEST initial READY")

    def commit(self,label):
        git("add","--all")
        git("commit","-m",label)
        git("push","origin","HEAD:"+BRANCH)
        return git("rev-parse","HEAD")

    def precheck(self):
        log=io.StringIO()
        args=["preflight","--manifest",str(QUEUE),"--source-root",str(ARCHIVE),"--date",DAY]
        with contextlib.redirect_stdout(log),patch.object(sys,"argv",args):
            preflight.main()
        self.assertIn("BRIDGE_READY_VERIFIED: "+self.post["id"],log.getvalue())
        self.assertIn("READY_TO_RENDER: "+self.post["id"],log.getvalue())

    def signal(self,expected=None):
        SIGNAL.parent.mkdir(parents=True,exist_ok=True)
        data=dict(date=DAY,candidate_id=self.post["id"],queue_sha=expected or
                  git("rev-parse","HEAD:"+str(QUEUE)),slot="12:27")
        with SIGNAL.open("x") as file:
            json.dump(data,file)
        return self.commit("COR16 render "+DAY)

    def test_ordinary_and_recovery_push_reach_preflight(self):
        scope,=[s["run"] for s in STEPS if s.get("id")=="scope"]
        path=Path("../scope-result")
        def check(old):
            path.write_text("")
            env=dict(os.environ,GITHUB_EVENT_NAME="push",GITHUB_REF_NAME=BRANCH,
                     GITHUB_SHA=git("rev-parse","HEAD"),BEFORE=old,GITHUB_OUTPUT=str(path))
            subprocess.run(["bash","-eo","pipefail","-c",scope],check=True,env=env)
            self.assertEqual(path.read_text(),"")
        base=self.head
        QUEUE.write_bytes(QUEUE.read_bytes()+b"\n")
        self.head=self.commit("ISOLATED_TEST queue")
        check(base)
        self.validate_signal(self.signal())
        check(self.head)

    def validate_signal(self,tip):
        env=dict(GITHUB_SHA=tip,BEFORE=self.head,COR16_MARKED="true",GITHUB_REF_NAME=BRANCH)
        with patch.dict(os.environ,env),patch.object(fallback,"datetime") as clock:
            clock.now.return_value=self.now
            fallback.main()

    def render(self,down=False):
        response=requests.Response()
        response.status_code=200
        response.url=renderer.image_source_url(self.post["slides"][0])
        response.headers["Content-Type"]="image/jpeg"
        response._content=self.photo
        response._content_consumed=True
        def get(url,**kwargs):
            self.assertEqual(url,response.url)
            if down:
                raise requests.Timeout("ISOLATED_TEST")
            return response
        with patch.object(renderer,"datetime",wraps=datetime) as clock, \
             patch.object(renderer.requests,"get",side_effect=get) as fetch, \
             patch.object(renderer,"PHOTO_CACHE",{}),patch.object(renderer,"time") as ticks, \
             patch.object(renderer,"PHOTO_RETRIES_LEFT",4),patch.object(renderer,"PHOTO_RETRY_SECONDS_LEFT",180), \
             patch.object(renderer,"NEXT_FETCH_EARLIEST",0):
            clock.now.return_value=self.now
            ticks.monotonic.return_value=0
            if down:
                with self.assertRaisesRegex(RuntimeError,"COR15 photo retries exhausted"):
                    renderer.render(QUEUE)
                self.assertEqual(fetch.call_count,4)
                self.assertFalse(OUTPUT.exists())
            else:
                renderer.render(QUEUE)
            return fetch.call_count

    def write(self):
        self.assertEqual(git("remote","get-url","--push","origin"), self.remote)
        return subprocess.run(["bash","-eo","pipefail","-c",SAVE],text=True,capture_output=True)

    def test_recovery_after_exhaustion_and_idempotent_replay(self):
        self.precheck()
        self.render(down=True)
        self.assertEqual(git("status","--porcelain"),"")
        tip=self.signal()
        self.validate_signal(tip)
        self.precheck()
        self.assertEqual(self.render(),1)
        item,=json.loads(OUTPUT.read_bytes())["posts"]
        self.assertEqual(item["id"],self.post["id"])
        self.assertFalse(item["assetsReady"])
        self.assertEqual(item["editorial_qa"]["status"],"PENDING_REVIEW")
        with Image.open(self.folder/"01.jpg") as im:
            self.assertEqual((im.format,im.size),("JPEG",(1080,1350)))
        preview=json.loads((self.folder/"QA-PREVIEW.json").read_bytes())
        self.assertEqual(preview["source_sha256"],[SHA])
        self.assertEqual(preview["media_sha256"],[hashlib.sha256((self.folder/"01.jpg").read_bytes()).hexdigest()])
        self.assertEqual(preview["credits_sha256"],hashlib.sha256((self.folder/"CREDITOS.md").read_bytes()).hexdigest())
        out=self.write()
        self.assertEqual(out.returncode,0,out.stderr)
        delivered=git("rev-parse","HEAD")
        self.assertNotEqual(delivered,tip)
        self.assertEqual(delivered,git("--git-dir="+self.remote,"rev-parse","HEAD"))
        with self.assertRaises(FileExistsError):
            self.signal()
        self.assertEqual(self.render(),0)
        self.assertEqual(self.write().returncode,0)
        self.assertEqual(delivered,git("--git-dir="+self.remote,"rev-parse","HEAD"))
        self.assertEqual(git("rev-list","--count","HEAD"),"3")
        self.assertEqual(git("status","--porcelain"),"")
        print("ISOLATED_RECOVERY_OK signal=1 output=1 media=1 state=PENDING_REVIEW external_writes=0")

    def test_orphan_signal_cannot_bypass_final(self):
        final=RECEIPTS/"09-final.json"
        final.unlink()
        self.head=self.commit("ISOLATED_TEST missing receipt")
        self.validate_signal(self.signal())
        with self.assertRaisesRegex(ValueError,"no valid READY"):
            self.precheck()
        self.assertFalse(OUTPUT.exists())

    def test_mismatched_queue_version_blocks(self):
        with self.assertRaisesRegex(ValueError,"stale"):
            self.validate_signal(self.signal("a"*40))
        self.assertFalse(OUTPUT.exists())

    def test_concurrent_edit_prevents_write(self):
        tip=self.signal()
        self.validate_signal(tip)
        self.precheck()
        self.render()
        other=git("commit-tree",git("rev-parse","HEAD^{tree}"),"-p",tip,"-m","ISOLATED_TEST other tip")
        git("push","origin",other+":refs/heads/"+BRANCH)
        result=self.write()
        self.assertNotEqual(result.returncode,0)
        self.assertIn("A pauta mudou",result.stdout)
        self.assertEqual(other,git("--git-dir="+self.remote,"rev-parse","HEAD"))
        with self.assertRaisesRegex(ValueError,"superseded"):
            self.validate_signal(tip)


if __name__=="__main__":
    unittest.main(argv=[sys.argv[0]],verbosity=2)
