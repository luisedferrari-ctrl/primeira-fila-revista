"""COR23 targeted regressions, including the actual lost candidate and both real issues.
No publication or network. Real source tests use canonical-source from main.
"""
import copy, json, os, pathlib, shutil, tempfile, unittest
from datetime import datetime
from unittest.mock import patch
from pipeline_preflight import latest_edition, inspect_queue, SITE
from bridge_contract import inventory, require_ready, validate_final, git_blob
from candidate_preflight import check_draft
from editorial_origin import validate_origin_membership, inventory_key
import photo_check
import render_social as render
from test_image_policy import post

ROOT=pathlib.Path(__file__).resolve().parent
SOURCE=pathlib.Path(os.environ.get("ENTRESSALA_COR23_SOURCE","canonical-source"))
DAY="2026-12-20"
OLD="2026-12-19"

class HostTests(unittest.TestCase):
    def test_today_actual_candidate(self):
        final=json.loads((ROOT/"ponte"/OLD/"09-final.json").read_text())
        p=final["candidate_snapshot"]
        self.assertEqual(p["id"],"ENTRESSALA-IG-20261219-SESC-PARQUE-DOM-PEDRO-II")
        # Precisely the previous algorithm's false negative.
        self.assertEqual(p["slides"][0]["link_label"],"sescsp.org.br")
        self.assertTrue(p["service_items"][0]["official_url"].startswith("https://www.sescsp.org.br/"))
        self.assertTrue(render.validate(p))
        render.draw_news_first_card(__import__("PIL.Image",fromlist=["Image"]).new("RGB",(1920,1440)),p,p["slides"][0],1,1,render.get_font)
    def test_workflow_routes_draft_and_keeps_photo_slots(self):
        workflow=(ROOT.parent/".github/workflows/entressala-triagem-foto.yml").read_text()
        for trigger in ("instagram/ponte/*/*-start.json","instagram/triagem/*/*.json","instagram/preflight/*/*.json"):
            self.assertIn(trigger,workflow)
        self.assertIn("python instagram/candidate_preflight.py --draft",workflow)
        self.assertIn("python instagram/photo_scout.py",workflow)
        self.assertIn("contents: read",workflow)
        self.assertNotIn("contents: write",workflow)
    def test_real_slot_boundaries(self):
        from bridge_contract import timestamp
        for slot in ("09","10","11"):
            hour=int(slot)
            self.assertFalse(timestamp(f"{DAY}T{hour-1:02}:44:59-03:00",DAY,slot))
            self.assertTrue(timestamp(f"{DAY}T{hour-1:02}:45:00-03:00",DAY,slot))
            self.assertTrue(timestamp(f"{DAY}T{slot}:59:59-03:00",DAY,slot))
            self.assertFalse(timestamp(f"{DAY}T{hour+1:02}:00:00-03:00",DAY,slot))
    def test_equivalence_and_spoof(self):
        official=["https://www.sescsp.org.br/editorial/evento/"]
        for v in ("sescsp.org.br","WWW.SESCSP.ORG.BR","https://sescsp.org.br/a","SITE OFICIAL: sescsp.org.br"):
            with self.subTest(v=v):self.assertTrue(render.official_link_matches(v,official))
        for v in ("sescsp.org.br.fake.tld","fake-sescsp.org.br","other.sescsp.org.br","https://sescsp.org.br@else.org","https://else.org/sescsp.org.br","sescsp.org.br / else.org","http://sescsp.org.br",""):
            with self.subTest(v=v):self.assertFalse(render.official_link_matches(v,official))
        self.assertFalse(render.official_link_matches("sescsp.org.br",["https://loja.sescsp.org.br/"]))

@unittest.skipUnless((SOURCE/"edicoes/2026-12-17").is_dir() and (SOURCE/"edicoes/2026-12-19").is_dir(),"requires real December 17/19 published archive")
class ActualDualSourceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=pathlib.Path(self.tmp.name)/"instagram";self.root.mkdir()
        self.source=pathlib.Path(self.tmp.name)/"pinned"
        (self.source/"edicoes").mkdir(parents=True)
        for day in ("2026-12-17","2026-12-19"):
            (self.source/"edicoes"/day).symlink_to((SOURCE/"edicoes"/day).resolve(),target_is_directory=True)
        self.ed=latest_edition(self.source,DAY)
        self.items=inventory(self.source,self.ed)
        self.start=dict(version="entressala-bridge-v1", date=DAY, slot="09",origin="AGENDADA",at=DAY+"T09:00:00-03:00",attempt_id="TEST-ONLY-09",status="STARTED")
        self.receipts=self.root/"ponte"/DAY;self.receipts.mkdir(parents=True)
        (self.receipts/"09-start.json").write_text(json.dumps(self.start))
        # Historical receipt is immutable. Never import the live queue, feed
        # or photo ledger, even filtered by date (extras can share OLD).
        previous=json.loads((ROOT/"ponte"/OLD/"09-final.json").read_text())["candidate_snapshot"]
        base=dict(brand="ENTRESSALA",channel="@entressala_")
        fixtures={
            "fila-editorial.json":dict(base,posts=[previous]),
            "fila-publicavel.json":dict(base,posts=[]),
            "image-history.json":dict(version=1,effective_from="2026-11-19",used_sources={},visual_hashes={}),
        }
        for name,data in fixtures.items():
            (self.root/name).write_text(json.dumps(data))
        # Use the real published data + photo, with a simulated future execution.
        row=next(r for r in json.loads((SOURCE/"edicoes/2026-12-19/dados/edicao-2026-12-19.json").read_text())["features"] if r["id"]=="planeta")
        gate=next(r for r in json.loads((SOURCE/"edicoes/2026-12-19/editorial_gate.json").read_text())["units"] if r["id"]=="planeta")
        raw=(SOURCE/"edicoes/2026-12-19"/gate["source_file"]).read_bytes()
        self.im,metrics=photo_check.measure(raw,gate["source_url"])
        self.assertEqual(metrics["sha256"],gate["source_sha256"])
        p=post("ENTRESSALA-IG-20261220-TEST-ONLY",DAY)
        p.update(source_edition_id="EC-2026-12-19",source_item_kind="article",source_item_id="planeta",source_article_url=SITE+"/edicoes/2026-12-19/materias/planeta/",verified_at=DAY,valid_through_local_date="2027-01-30",factual_sources=[row["source"]],editorial_angle="Festival de grande porte no litoral gaúcho com serviço confirmado na edição")
        service=dict(kind="event", when=row["date"]+" · "+row["time"],where=row["venue"]+", "+row["city"],admission=row["service"],official_url=row["source"])
        p["service_items"]=[service]
        p["caption"]="TESTE ISOLADO — "+row["title"]+"\n"+"\n".join(service[k] for k in ("when","where","admission","official_url"))+"\nSiga @entressala_ para descobrir mais atrações."
        p["slides"]=[dict(title="Planeta Atlântida 2027 no litoral",eyebrow="MÚSICA",subtitle="Festival de verão",asset_type="web_photo",image_url=gate["source_url"],source_page_url=row["image"]["sourcePageUrl"],photographer=row["image"]["credit"],context="FOTO DE ARQUIVO",date_label="29 E 30 JAN 2027",city="XANGRI-LÁ",appeal_tier="cover",depicts=row["visualNote"],specific_to_subject=True,venue_label=row["venue"],ticket_label="Consulte ingressos no site",link_label="planetaatlantida.com.br",cta_label="Siga @entressala_ para mais",photo_check=dict(metrics,run_id="1234567"))]
        self.p=p;self.key="EC-2026-12-19:article:planeta"
        self.final=dict(self.start,status="READY",edition_id=p["source_edition_id"],edition_ids=[e["id"] for e in self.ed["editions"]],candidate_id=p["id"],candidate_snapshot=p,evaluations=[
            dict(key=k,decision="SELECTED" if k==self.key else "ALTERNATIVE",reason="Simulação de avaliação com inventário real.",sources=[v["source"] or SITE],editorial_priority="MAJOR_SHOW" if k==self.key else "OTHER",**({"priority_evidence":"Festival de música de grande porte no Litoral Norte."} if k==self.key else {})) for k,v in self.items.items()])
    def test_actual_pool_retains_both_and_photo_catalog(self):
        self.assertEqual({e["id"] for e in self.ed["editions"]},{"EC-2026-12-17","EC-2026-12-19"})
        self.assertEqual(len(self.items),28)
        self.assertIn("EC-2026-12-17:article:sesc-inauguracao",self.items)
        self.assertIn(self.key,self.items)
        self.assertTrue(all(v["eligible"] for v in self.items.values()))
        self.assertTrue({x["key"] for x in photo_check.catalog(self.source,self.ed)} >= {self.key,"EC-2026-12-17:article:sesc-inauguracao"})
        validate_origin_membership(self.p,self.ed)
        sp=json.loads((ROOT/"ponte"/OLD/"09-final.json").read_text())["candidate_snapshot"]
        validate_origin_membership(sp,self.ed)
        hist=pathlib.Path(self.tmp.name)/"historical"
        (hist/"edicoes").mkdir(parents=True)
        (hist/"edicoes"/"2026-12-17").symlink_to((SOURCE/"edicoes/2026-12-17").resolve(),target_is_directory=True)
        olded=latest_edition(hist,OLD)
        q=json.loads((self.root/"fila-editorial.json").read_text())
        self.assertEqual(inspect_queue(q,olded,OLD),sp["id"])
        self.assertEqual(require_ready(ROOT/"ponte",hist,olded,q,OLD)[0],sp["id"])
        with self.assertRaises(ValueError):validate_origin_membership(dict(sp,source_edition_id="EC-2026-12-18"),self.ed)
    def test_pre_ready_and_render_real_photo_no_send(self):
        before=(self.root/"fila-editorial.json").read_bytes()
        ident,digest=check_draft(self.root,self.source,self.final,DAY)
        self.assertEqual(digest,render.candidate_signature(self.p))
        self.assertEqual((self.root/"fila-editorial.json").read_bytes(),before)
        self.assertFalse((self.receipts/"09-final.json").exists())
        # Simulate atomic commit in temporary test directory.
        q=json.loads(before);q["posts"].append(self.p)
        (self.receipts/"09-final.json").write_text(json.dumps(self.final))
        self.assertEqual(inspect_queue(q,self.ed,DAY),ident)
        self.assertEqual(require_ready(self.receipts.parent,self.source,self.ed,q,DAY)[0],ident)
        testq=self.root/"isolated.json";testq.write_text(json.dumps(dict(q,posts=[self.p])))
        class Clock(datetime):
            @classmethod
            def now(cls,tz=None):return cls(2026,12,20,9,10,tzinfo=tz)
        with patch.object(render,"datetime",Clock),patch.object(render,"ROOT",self.root),patch.object(render,"ASSET_DIR",self.root/"assets"),patch.object(render,"IMAGE_HISTORY_FILE",self.root/"image-history.json"),patch.object(render,"fetch_photo",return_value=self.im.copy()):
            render.render(testq)
        feed=json.loads((self.root/"fila-publicavel.json").read_text())
        self.assertEqual(feed["posts"][0]["editorial_qa"]["status"],"PENDING_REVIEW")
        self.assertFalse(feed["posts"][0]["assetsReady"])
        self.assertTrue((self.root/"assets"/ident/"01.jpg").is_file())
    def test_final_cannot_predate_start(self):
        with self.assertRaisesRegex(ValueError,"final predates STARTED"):
            validate_final(dict(self.final,at=DAY+"T08:59:59-03:00"),self.start,DAY,"09",self.ed,self.items,self.p)
        self.assertEqual(validate_final(dict(self.final,at=DAY+"T10:01:00-03:00"),self.start,DAY,"09",self.ed,self.items,self.p),"READY")
    def test_afternoon_issue_does_not_replace_morning_pool(self):
        late=self.source/"edicoes"/DAY
        (late/"dados").mkdir(parents=True)
        # It would fail identity/content checks if it entered the morning pool.
        (late/"dados"/("edicao-"+DAY+".json")).write_text(json.dumps(dict(status="PUBLISHED",publishedVerifiedAt=DAY+"T14:00:00-03:00")))
        self.assertEqual(latest_edition(self.source,DAY),self.ed)
    def test_keys_cannot_collide_or_cross_editions(self):
        self.assertNotEqual(inventory_key(self.ed,"EC-2026-12-17","article","same"),inventory_key(self.ed,"EC-2026-12-19","article","same"))
        p=dict(self.p,source_edition_id="EC-2026-12-17")
        with self.assertRaises(ValueError):validate_origin_membership(p,self.ed)
    def test_extra_reservation_still_blocks_source_and_visual_reuse(self):
        path=self.root/"image-history.json"
        hist=json.loads(path.read_text())
        slide=self.p["slides"][0]
        extra=dict(id="ENTRESSALA-EXTRA-20261219-TEST",publish_local_date=OLD)
        hist["used_sources"][render.image_key(slide)]=dict(post_id=extra["id"],publish_local_date=OLD)
        render.register_visual_hash(self.im,slide,extra,1,hist)
        path.write_text(json.dumps(hist))
        with self.assertRaisesRegex(ValueError,"Previously used image"):
            check_draft(self.root,self.source,self.final,DAY)
        with self.assertRaisesRegex(ValueError,"near-identical photo"):
            render.register_visual_hash(self.im,dict(slide,image_url="https://example.org/other.jpg"),self.p,1,hist)
        self.assertEqual(json.loads(path.read_text()),hist)
    def test_competing_major_shows(self):
        draft=copy.deepcopy(self.final)
        rival=next(r for r in draft["evaluations"] if r["key"]=="EC-2026-12-17:article:roupa-nova")
        rival.update(editorial_priority="MAJOR_SHOW",priority_evidence="Simulação de show nacional em São Paulo com grande público.")
        self.assertEqual(check_draft(self.root,self.source,draft,DAY)[0],self.p["id"])
        next(r for r in draft["evaluations"] if r["key"]==self.key)["editorial_priority"]="OTHER"
        with self.assertRaisesRegex(ValueError,"major show alternative"):
            check_draft(self.root,self.source,draft,DAY)
    def test_bad_draft_never_ready(self):
        for mut in ("label","inventory","priority"):
            f=copy.deepcopy(self.final)
            if mut=="label":f["candidate_snapshot"]["slides"][0]["link_label"]="planetaatlantida.com.br.fake.org"
            elif mut=="inventory":f["evaluations"].pop()
            else:
                f["evaluations"][next(i for i,r in enumerate(f["evaluations"]) if r["key"]==self.key)]["editorial_priority"]="OTHER"
                a=next(r for r in f["evaluations"] if r["decision"]=="ALTERNATIVE")
                a.update(editorial_priority="MAJOR_SHOW",priority_evidence="Grande atração nacional com palco de grande porte.")
            with self.subTest(mut=mut),self.assertRaises(ValueError):check_draft(self.root,self.source,f,DAY)
    def test_same_id_technical_repair_and_alternative(self):
        first=copy.deepcopy(self.final)
        first["candidate_snapshot"]["slides"][0]["link_label"]="wrong.org"
        prior=self.receipts/"09-final.json";prior.write_text(json.dumps(first))
        q=json.loads((self.root/"fila-editorial.json").read_text());q["posts"].append(first["candidate_snapshot"]);(self.root/"fila-editorial.json").write_text(json.dumps(q))
        start10=dict(self.start,slot="10",attempt_id="TEST-ONLY-10",at=DAY+"T10:00:00-03:00")
        (self.receipts/"10-start.json").write_text(json.dumps(start10))
        repaired=dict(self.final,**start10)
        repaired.update(status="READY",supersedes=dict(code="VALIDATION_TECHNICAL",failed_run_id="1234567",final_blob=git_blob(prior),finding="Simulação de domínio incorreto no preflight."))
        self.assertEqual(check_draft(self.root,self.source,repaired,DAY)[0],self.p["id"])
        bad=copy.deepcopy(repaired);bad["candidate_snapshot"]["caption"]+=" extra"
        with self.assertRaisesRegex(ValueError,"changed editorial fields"):check_draft(self.root,self.source,bad,DAY)
        folder=self.root/"assets"/self.p["id"];folder.mkdir(parents=True)
        with self.assertRaisesRegex(ValueError,"EXISTING_RENDER"):check_draft(self.root,self.source,repaired,DAY)
        folder.rmdir()
        # A failed and unrendered subject may be replaced with a different ID,
        # not a duplicate and never by rewriting the immutable prior receipt.
        alt=copy.deepcopy(repaired)
        other=alt["candidate_snapshot"]
        other.update(id="ENTRESSALA-IG-20261220-TEST-ALT",source_edition_id="EC-2026-12-17",source_item_id="sesc-inauguracao",source_article_url=SITE+"/edicoes/2026-12-17/materias/sesc-inauguracao/")
        alt.update(edition_id=other["source_edition_id"],candidate_id=other["id"])
        alt["supersedes"]["code"]="UNRENDERED_ALTERNATIVE"
        for r in alt["evaluations"]:
            if r["key"]==self.key:r.update(decision="REJECTED",code="QUALITY",attempts=[dict(url=SITE,finding="Simulação isolada de problema técnico.")]*2)
            if r["key"]=="EC-2026-12-17:article:sesc-inauguracao":r.update(decision="SELECTED",editorial_priority="OTHER")
        self.assertEqual(check_draft(self.root,self.source,alt,DAY)[0],other["id"])
        self.assertEqual(json.loads(prior.read_text()),first)
