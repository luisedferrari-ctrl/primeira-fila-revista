"""Synthetic cases plus actual main source in isolated CI. No production writes."""
import copy, json, os, tempfile, unittest
from pathlib import Path
from bridge_contract import inventory, validate_final, validate_start, require_ready, VERSION
from pipeline_preflight import latest_edition, inspect_queue
from test_image_policy import post
import test_press_rights as press_test

DAY="2026-12-08"
SITE="https://primeira-fila-revista.pages.dev/edicoes/2026-12-05/"
class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.ed={"id":"EC-2026-12-05","date":"2026-12-05","url":SITE,"articles":["a"],"highlights":{"h":{"url":SITE+"materias/destaque-h/","factual_source":"https://example.org/official"}}}
        self.items={"article:a":{"source":"https://example.org/a","eligible":True},"highlight:h":{"source":"https://example.org/official","eligible":True}}
        self.start={"version":VERSION,"date":DAY,"slot":"09","origin":"AGENDADA","at":DAY+"T09:00:00-03:00","attempt_id":"fixture-09","status":"STARTED"}
        self.p=post("TEST-ONLY",DAY)
        self.p.update(source_edition_id=self.ed["id"],source_item_kind="highlight",source_item_id="h",source_article_url=SITE+"materias/destaque-h/",verified_at=DAY,valid_through_local_date=DAY)
        self.r=dict(self.start,status="READY",edition_id=self.ed["id"],candidate_id=self.p["id"],candidate_snapshot=copy.deepcopy(self.p),evaluations=[
            {"key":"article:a","decision":"REJECTED","code":"EXPIRED","reason":"Official schedule indicates earlier date.","sources":["https://example.org/a"]},
            {"key":"highlight:h","decision":"SELECTED","reason":"Current verified alternative, complete service.","sources":["https://example.org/official"]}])
        d=self.root/"edicoes/2026-12-05/dados";d.mkdir(parents=True)
        (d/"edicao-2026-12-05.json").write_text(json.dumps({"features":[{"id":"a","relativeUrl":"materias/a/","source":"https://example.org/a"}],"highlights":[{"id":"h","editorialStatus":"PUBLISHED","source":"https://example.org/official"}]}))
    def check(self,r=None,p=True):
        return validate_final(self.r if r is None else r,self.start,DAY,"09",self.ed,self.items,self.p if p else None)
    def queue(self):
        return {"brand":"ENTRESSALA","channel":"@entressala_","posts":[self.p]}
    def persist(self):
        d=self.root/"receipts"/DAY;d.mkdir(parents=True,exist_ok=True)
        for suffix,r in [("start",self.start),("final",self.r)]:
            (d/("09-"+suffix+".json")).write_text(json.dumps(r))
    def test_alternative_after_expired_primary_and_no_alert(self):
        self.assertEqual(self.check(),"READY")
        self.assertEqual(inspect_queue(self.queue(),self.ed,DAY),"TEST-ONLY")
    def test_weekend_preflight_requires_matching_ready(self):
        import pipeline_preflight
        from unittest.mock import patch
        from contextlib import redirect_stdout
        from io import StringIO
        for day in ('2026-12-13', '2026-12-19'):
            with self.subTest(day=day):
                directory = self.root/'ponte'/day
                directory.mkdir(parents=True)
                candidate = dict(self.p, publish_local_date=day, verified_at=day, valid_through_local_date=day)
                if day >= '2026-12-15':
                    for slide in candidate['slides']:
                        slide['photo_check'] = dict(width=1200,height=720,bytes=98000,sha256='b'*64,run_id='1000001')
                manifest = self.root/'fila-editorial.json'
                manifest.write_text(json.dumps(dict(self.queue(), posts=[candidate])))
                stamp = day+'T09:00:00-03:00'
                start = dict(self.start, date=day, at=stamp)
                final = dict(self.r, date=day, at=stamp, candidate_snapshot=candidate)
                (directory/'09-start.json').write_text(json.dumps(start))
                argv = ['pipeline_preflight.py', '--source-root', str(self.root), '--date', day, '--manifest', str(manifest)]
                with patch('sys.argv', argv), patch.object(pipeline_preflight, 'latest_edition', return_value=self.ed), redirect_stdout(StringIO()) as out:
                    with self.assertRaisesRegex(ValueError, 'no valid READY'):
                        pipeline_preflight.main()
                    (directory/'09-final.json').write_text(json.dumps(final))
                    pipeline_preflight.main()
                    self.assertIn('READY_TO_RENDER: TEST-ONLY', out.getvalue())
                    with self.assertRaisesRegex(ValueError, 'timestamp'):
                        validate_start(dict(start, at=day+'T02:00:00Z'), day, '09')

    def test_missing_all_items(self):
        self.r["evaluations"].pop(0)
        with self.assertRaisesRegex(ValueError,"complete published inventory"):self.check()
    def test_duplicate_inventory(self):
        self.r["evaluations"].append(self.r["evaluations"][0])
        with self.assertRaisesRegex(ValueError,"duplicate"):self.check()
    def test_correctly_blocked_editorial(self):
        self.r.update(status="BLOCKED_EDITORIAL",candidate_id=None,candidate_snapshot=None)
        self.r["evaluations"][1].update(decision="REJECTED",code="RIGHTS",reason="Two distinct checks found no supported rights.",attempts=[{"url":"https://example.org/official","finding":"No evidence of editorial dissemination."},{"url":"https://example.org/press","finding":"No applicable terms for this photo."}])
        self.assertEqual(self.check(p=False),"BLOCKED_EDITORIAL")
    def test_one_rights_attempt_not_enough(self):
        self.r["evaluations"][0].update(code="RIGHTS",attempts=[])
        with self.assertRaisesRegex(ValueError,"two documented"):self.check()
    def test_access_block_requires_reason_and_not_success(self):
        r=dict(self.start,status="BLOCKED_ACCESS",stage="QUEUE",reason="GitHub read returned HTTP 503 twice.",evaluations=[])
        self.assertEqual(self.check(r,p=False),"BLOCKED_ACCESS")
        r["reason"]=""
        with self.assertRaisesRegex(ValueError,"blocker"):self.check(r,p=False)
    def test_premature_termination_fails_gate(self):
        self.persist(); (self.root/"receipts"/DAY/"09-final.json").unlink()
        with self.assertRaisesRegex(ValueError,"no valid READY"):require_ready(self.root/"receipts",self.root,self.ed,self.queue(),DAY)
    def test_readback_and_idempotence(self):
        self.persist()
        q=json.loads(json.dumps(self.queue()))
        self.assertEqual(require_ready(self.root/"receipts",self.root,self.ed,q,DAY),("TEST-ONLY",["09"]))
        self.assertEqual(require_ready(self.root/"receipts",self.root,self.ed,q,DAY),("TEST-ONLY",["09"]))
        q["posts"][0]["editorial_review"]={"decision":"APPROVED"}
        self.assertEqual(require_ready(self.root/"receipts",self.root,self.ed,q,DAY)[0],"TEST-ONLY")
        q["posts"][0]["caption"]+=" changed"
        with self.assertRaisesRegex(ValueError,"snapshot"):require_ready(self.root/"receipts",self.root,self.ed,q,DAY)
    def test_duplicate_candidate_rejected(self):
        self.persist();q=self.queue();q["posts"].append(dict(self.p,id="OTHER"))
        with self.assertRaisesRegex(ValueError,"exactly one"):require_ready(self.root/"receipts",self.root,self.ed,q,DAY)
    def test_wrong_source_or_unknown_slot(self):
        self.p["source_edition_id"]="EC-2026-12-03"
        with self.assertRaisesRegex(ValueError,"latest published"):self.check()
        with self.assertRaises(ValueError):validate_start(self.start,DAY,"12")
    def test_press_photo_still_accepted_by_original_validator(self):
        p=press_test.PressPhotoTest().regular()
        p.update(source_edition_id=self.ed["id"],source_item_kind="highlight",source_item_id="h",source_article_url=SITE+"materias/destaque-h/",verified_at=DAY,valid_through_local_date=DAY,publish_local_date=DAY)
        self.p=p; self.r.update(candidate_id=p["id"],candidate_snapshot=copy.deepcopy(p))
        self.assertEqual(self.check(),"READY")
        self.assertEqual(inspect_queue(self.queue(),self.ed,DAY),p["id"])
        p["slides"][0]["press_rights"]["channels"]=["revista"]
        with self.assertRaisesRegex(ValueError,"editorial basis"):inspect_queue(self.queue(),self.ed,DAY)

    def test_blocked_access_then_next_slot_recovers(self):
        self.persist()
        d=self.root/"receipts"/DAY
        blocked=dict(self.start,status="BLOCKED_ACCESS",stage="QUEUE",reason="First temporary connector access failure.",evaluations=[])
        (d/"09-final.json").write_text(json.dumps(blocked))
        start10=dict(self.start,slot="10",attempt_id="fixture-10",at=DAY+"T10:00:00-03:00")
        final10=dict(self.r,slot="10",attempt_id="fixture-10",at=DAY+"T10:00:00-03:00")
        (d/"10-start.json").write_text(json.dumps(start10))
        (d/"10-final.json").write_text(json.dumps(final10))
        self.assertEqual(require_ready(self.root/"receipts",self.root,self.ed,self.queue(),DAY),("TEST-ONLY",["10"]))

    def test_blocked_editorial_cannot_leave_alternative_unexplored(self):
        self.r.update(status="BLOCKED_EDITORIAL",candidate_id=None,candidate_snapshot=None)
        self.r["evaluations"][1]["decision"]="ALTERNATIVE"
        with self.assertRaisesRegex(ValueError,"unexplored alternative"):self.check(p=False)

    def test_canonical_source_must_be_retained_in_evaluation(self):
        self.r["evaluations"][0]["sources"]=["https://example.org/unrelated"]
        with self.assertRaisesRegex(ValueError,"canonical factual source"):self.check()

    def revision(self, slots=('09','10')):
        from bridge_contract import git_blob
        day="2026-12-15"
        base=self.root/"receipts"/day
        base.mkdir(parents=True)
        self.p.update(publish_local_date=day,valid_through_local_date=day,verified_at=day)
        prev=None
        for slot in slots:
            start=dict(self.start,date=day,slot=slot,at=day+"T"+slot+":00:00-03:00",attempt_id="fixture-"+slot)
            (base/(slot+"-start.json")).write_text(json.dumps(start))
            slide=self.p["slides"][0]
            slide["file"]="fixture-"+slot+".jpg"
            slide["photo_check"]=dict(width=1200,height=720,bytes=68000,sha256=str(int(slot)-8)*64,run_id='1234567')
            final=dict(self.r,**start)
            final.update(status="READY",candidate_snapshot=self.p)
            if prev:
                final["supersedes"]=dict(code="PHOTO_TECHNICAL",failed_run_id="9876543",final_blob=git_blob(prev))
            prev=base/(slot+"-final.json")
            prev.write_text(json.dumps(final))
        return base,lambda:require_ready(self.root/"receipts",self.root,self.ed,self.queue(),day)
    def test_technical_revision_preserves_prior_receipt(self):
        base,check=self.revision()
        before=(base/"09-final.json").read_bytes()
        self.assertEqual(check(),("TEST-ONLY",["10"]))
        self.assertEqual((base/"09-final.json").read_bytes(),before)
        self.assertEqual(check(),("TEST-ONLY",["10"]))
    def test_unlinked_or_tampered_revision_rejected(self):
        base,check=self.revision()
        final=json.loads((base/"10-final.json").read_text())
        blob=final.pop('supersedes')
        (base/"10-final.json").write_text(json.dumps(final))
        with self.assertRaisesRegex(ValueError,"conflicting"):check()
        final['supersedes']=blob
        (base/"10-final.json").write_text(json.dumps(final))
        (base/"09-final.json").write_bytes((base/"09-final.json").read_bytes()+b' ')
        with self.assertRaisesRegex(ValueError,"correction evidence"):check()
    def test_technical_revision_refuses_second_id(self):
        base,check=self.revision()
        p=base/"10-final.json"
        f=json.loads(p.read_text())
        f['candidate_id']=f['candidate_snapshot']['id']=self.p['id']='ANOTHER-ID'
        p.write_text(json.dumps(f))
        with self.assertRaisesRegex(ValueError,"changed ID"):check()
    def test_technical_revision_refuses_existing_media_or_package(self):
        base,check=self.revision()
        folder=self.root/'assets'/self.p['id']
        folder.mkdir(parents=True)
        (folder/'_source_hash.txt').write_text('0'*64)
        with self.assertRaisesRegex(ValueError,'already rendered'):check()
        (folder/'_source_hash.txt').unlink()
        folder.rmdir()
        (self.root/'fila-publicavel.json').write_text(json.dumps(self.queue()))
        with self.assertRaisesRegex(ValueError,'publication package'):check()
    def test_two_recoveries_and_qa_replay(self):
        from render_social import candidate_signature
        base,check=self.revision(('09','10','11'))
        self.assertEqual(check(),("TEST-ONLY",["11"]))
        sig=candidate_signature(self.p)
        folder=self.root/'assets'/self.p['id']
        folder.mkdir(parents=True)
        (folder/'_source_hash.txt').write_text(sig)
        row=dict(self.p,editorial_qa=dict(candidate_sha256=sig))
        (self.root/'fila-publicavel.json').write_text(json.dumps(dict(posts=[row])))
        self.p["editorial_review"]={"decision":"APPROVED"}
        self.assertEqual(check(),("TEST-ONLY",["11"]))

class ActualSourceTests(unittest.TestCase):
    def test_public_special_and_regular_origin(self):
        root=Path("canonical-source")
        if os.environ.get("ENTRESSALA_BRIDGE_PINNED_QA")!="1" or not root.exists():self.skipTest("pinned historical source test runs only in isolated QA")
        special=latest_edition(root,DAY)
        self.assertEqual(special["id"],"EC-2026-12-05")
        inv=inventory(root,special)
        self.assertEqual(len(inv),15)
        self.assertTrue(all(v["eligible"] for v in inv.values()))
        regular=latest_edition(root,"2026-12-04")
        self.assertEqual(regular["id"],"EC-2026-12-03")
        self.assertEqual(len(inventory(root,regular)),13)
