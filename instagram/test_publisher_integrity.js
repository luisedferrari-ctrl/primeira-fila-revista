// COR14. Read historical fixtures without running any trigger, network or Buffer code.
'use strict';
const fs=require('fs'), path=require('path'), vm=require('vm'), crypto=require('crypto'), assert=require('assert').strict;
const load=p=>fs.readFileSync(path.join(__dirname,p));
const posts=JSON.parse(load('fila-publicavel.json')).posts;
const source=load('ENTRESSALA_Publicador_V3.gs').toString('utf8');
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const local=process.argv.includes('--synthetic-media');
function fixture(date) {
  const p=posts.find(x=>x.publish_local_date===date);
  assert(p && p.editorial_qa.status==='APPROVED' && p.images.length===1);
  const folder='assets/'+p.id+'/';
  const credits=load(folder+'CREDITOS.md');
  const image=local?Buffer.from('QA only '+date):load(folder+'01.jpg');
  assert.equal(hash(credits),p.editorial_qa.credits_sha256);
  if(local) p.editorial_qa.media_sha256[0]=p.editorial_review.reviewed_media_sha256[0]=hash(image);
  assert.equal(hash(image),p.editorial_qa.media_sha256[0]);
  return {p,image,credits};
}
let tests=0;
function attempt(f,label,update,pass,opts={}) {
  const p=JSON.parse(JSON.stringify(f.p)), orig=p.id, day=p.publish_local_date;
  const fixed=Date.parse(day+'T19:06:33-03:00');
  let state=new Map(),calls=0,locked=false,downloads=0;
  const ctx={Date:class extends Date {static now(){return fixed;}},
    Utilities:{sleep:()=>{},DigestAlgorithm:{SHA_256:'sha256'},Charset:{UTF_8:'utf8'},
      computeDigest:(alg,x,enc)=>Array.from(new Int8Array(crypto.createHash(alg).update(typeof x==='string'?x:Buffer.from(x),enc).digest()))},
    UrlFetchApp:{fetch(url,options){
      assert.equal(options.method,'get');
      assert(!options.headers?.Range);
      downloads++;
      const jpg=url.endsWith('.jpg');
      assert(url.endsWith('/'+orig+'/'+(jpg?'01.jpg':'CREDITOS.md')));
      return {getResponseCode:()=>opts.http||200,getHeaders:()=>({'Content-Type':jpg?(opts.mime||'image/jpeg'):'text/plain'}),
        getContent:()=>Array.from(new Int8Array(jpg?(opts.img||f.image):(opts.credits||f.credits)))};
    }},
    LockService:{getScriptLock:()=>({waitLock(){assert(!locked);locked=true;},releaseLock(){locked=false;}})},
    Logger:{log(){}}
  };
  ctx.cor20Antes_=()=>null; // Fake only the new remote preflight. See test_cor20.js.
  vm.createContext(ctx);
  vm.runInContext(source,ctx);
  ctx.eV3Hoje_=()=>day;
  ctx.eV3Props_=()=>({getProperty:k=>state.get(k),setProperty:(k,v)=>state.set(k,v)});
  ctx.eV3Buffer_=()=>{assert(locked);calls++;if(opts.timeout)throw Error('TIMEOUT');return {id:'TEST_ONLY',status:'sent'};};
  update(p);
  const send=()=>ctx.eV3CriarPost_(p,'shareNow',null,day);
  if (!pass) {
    assert.throws(send,/COR14:/,label); assert.equal(calls,0);assert.equal(state.size,0);
  } else {
    if(opts.timeout)assert.throws(send,/TIMEOUT/);else assert.equal(send().id,'TEST_ONLY');
    assert.equal(downloads,2);
    assert(send().skipped);assert.equal(calls,1);
  }
  assert(!locked); console.log('PASS',label);tests++;
}
for (const day of ['2026-12-02','2026-12-03'])attempt(fixture(day),day+' replay',()=>{},true);
const f=fixture('2026-12-03');
attempt(f,'ambiguous response blocks retry',()=>{},true,{timeout:true});
const bad=[
 ['caption edited',p=>p.caption+='!'],
 ['blocked despite ready',p=>p.editorial_qa.status='BLOCKED_REVIEW'],
 ['missing receipt',p=>delete p.editorial_qa],
 ['test only',p=>p.editorial_qa.test_only=true],
 ['foreign receipt',p=>p.editorial_qa.id+='X'],
 ['unresolved issue',p=>p.editorial_qa.issues.push({code:'TEST'})],
 ['no review',p=>delete p.editorial_review],
 ['unapproved',p=>p.editorial_review.decision='REJECTED'],
 ['rights unchecked',p=>p.editorial_review.rights_evidence_checked=false],
 ['no findings',p=>p.editorial_review.findings.facts_checked=''],
 ['stale',p=>p.editorial_review.checked_at='2026-11-28T12:00:00Z'],
 ['future',p=>p.editorial_review.checked_at='2026-12-04T12:00:00Z'],
 ['candidate mismatch',p=>p.editorial_review.reviewed_candidate_sha256='a'.repeat(64)],
 ['reviewed media mismatch',p=>p.editorial_review.reviewed_media_sha256[0]='0'.repeat(64)],
 ['extra slide',p=>p.images.push(p.images[0])],
 ['other folder',p=>p.images[0]=p.images[0].replace(p.id,'OTHER')],
 ['media changed',()=>{},{img:Buffer.from('changed')}],
 ['credits changed',()=>{},{credits:Buffer.from('changed')}],
 ['partial media',()=>{},{http:206}],
 ['network failure',()=>{},{http:503}],
 ['invalid file type',()=>{},{mime:'text/html'}]
];
bad.forEach(([s,mut,opts])=>attempt(f,s,mut,false,opts));
console.log('COR14_OK',tests,local?'synthetic media':'original JPEG and credits','no external calls');
