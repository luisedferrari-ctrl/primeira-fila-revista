// Isolated integration harness. Real GS source, fake clock, in-memory stores, no network or mail.
'use strict';
const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict'),crypto=require('crypto');
const code=['ENTRESSALA_Publicador_V3','COR18','COR20'].map(n=>fs.readFileSync(__dirname+'/'+n+'.gs','utf8')).join('');
const hash=x=>crypto.createHash('sha256').update(x).digest('hex');
const channel='6afca93cece6dfde5ffd0832', zone='America/Sao_Paulo', root='luisedferrari-ctrl/primeira-fila-revista';
const publisher='entressalaV3RotinaDiaria', rescue='entressalaCor20Recuperar', final='entressalaCor20Conferir';
const day='2026-12-13', id='TEST-ONLY', url='https://www.instagram.com/p/TEST_ONLY/';
function make(d=day,policy) {
  const key='ENTRESSALA_COR20_'+d, slot='ENTRESSALA_V3_POST_'+id, reserved='ENTRESSALA_V3_DIA_'+d;
  const s={d,key,slot,reserved,store:{BUFFER_API_KEY:'not-a-secret',ENTRESSALA_V3_ENABLED:'true'},write:0,reads:0,
    logs:[],mail:[],faults:[],rows:[],jobs:[],stamp:d+'T19:06:33-03:00',lock:false,checks:0,delay:[],img:Buffer.from('JPEG'),md:Buffer.from('credits')};
  const suffix='/entressala-piloto-2026-11/instagram/assets/'+id+'/';
  const credits='https://github.com/'+root+'/blob'+suffix+'CREDITOS.md';
  const text='isolated'+(policy?'\n\nCréditos: ':'\n\nCréditos e licença: ')+credits;
  const q={version:'entressala-social-qa-v2.0',id,status:'APPROVED',issues:[],test_only:false,candidate_sha256:hash('A'),
    credits_sha256:hash(s.md),caption_sha256:hash(text),media_sha256:[hash(s.img)]};
  if (policy) q.photo_source_policy=policy;
  const review={decision:'APPROVED',reviewer_type:'assistant',reviewer:'ChatGPT QA fixture',checked_at:d+'T10:00:00-03:00',
    evidence_url:'https://example.org/test',findings:{},reviewed_candidate_sha256:q.candidate_sha256,
    reviewed_credits_sha256:q.credits_sha256,reviewed_media_sha256:[...q.media_sha256],reviewed_caption_sha256:q.caption_sha256};
  for(const k of ['facts_checked','rights_evidence_checked','subject_match_checked','visual_mobile_checked','caption_checked','dedupe_checked','editorial_appeal_checked','authenticity_checked']){
    review[k]=true;review.findings[k]='In-memory test only';}
  s.p={id,kind:'event',approved:true,assetsReady:true,eligibleForScheduling:true,editorial_qa:q,editorial_review:review,caption:'isolated',
    credits_document:credits,publish_local_date:d,verified_at:d,valid_through_local_date:d,factual_sources:['https://example.org/test'],
    source_edition_id:'EC-2026-12-10',source_article_url:'https://primeira-fila-revista.pages.dev/edicoes/2026-12-10/materias/teste/',
    date_city_visible:true,image_uniqueness_checked:true,newsfirst_option_b_checked:true,images:['https://raw.githubusercontent.com/'+root+suffix+'01.jpg']};
  s.feed={brand:'ENTRESSALA',channel:'@entressala_',posts:[s.p]};
  s.item=(extras={})=>({id:'BUF1',channelId:channel,text,status:'sent',createdAt:s.stamp,dueAt:s.stamp,sentAt:s.stamp,externalLink:url,...extras});
  function response(data,status=200,body=null){return {getResponseCode:()=>status,getHeaders:()=>({}),
    getContentText:()=>body||JSON.stringify({data})}}
  const ctx={Logger:{log:x=>s.logs.push(x)},Session:{getScriptTimeZone:()=>zone},
    Date:class extends Date{constructor(...args){super(...(args.length?args:[s.stamp]))}static now(){return Date.parse(s.stamp)}},
    Utilities:{sleep:ms=>s.delay.push(ms),DigestAlgorithm:{SHA_256:'sha256'},Charset:{UTF_8:'utf8'},
      computeDigest:(alg,v)=>Array.from(crypto.createHash(alg).update(typeof v==='string'?v:Buffer.from(v)).digest()),
      formatDate:(dt,tz,fmt)=>{assert.equal(tz,zone);const z=new Date(+dt-10800000).toISOString();
        return fmt==='HHmm'?z.slice(11,16).replace(':',''):z.slice(0,10)}},
    PropertiesService:{getScriptProperties:()=>({getProperty:k=>s.store[k],setProperty:(k,v)=>{if(s.drop===k)return;s.store[k]=v}})},
    LockService:{getScriptLock:()=>({waitLock(){if(s.lock)throw Error('BUSY');s.lock=true},releaseLock(){s.lock=false}})},
    MailApp:{sendEmail:(_,sub,msg)=>{if(s.mailDown)throw Error('mail');s.mail.push({sub,msg})}},
    ScriptApp:{getProjectTriggers:()=>s.jobs,EventType:{CLOCK:'clock'},newTrigger:name=>({
      timeBased(){return this},atHour(h){this.h=h;return this},nearMinute(m){this.m=m;return this},everyDays(d){assert.equal(d,1);return this},
      inTimezone(t){assert.equal(t,zone);return this},create(){assert(s.lock);s.jobs.push({getHandlerFunction:()=>name,
        getUniqueId:()=>name+'-uid',getEventType:()=>'clock',hour:this.h,minute:this.m})}})},
    UrlFetchApp:{fetch:(target,o)=>{
      if (o.method==='get') {
        if (target.includes('fila-publicavel')) {s.checks++;if(s.onFeed)s.onFeed();return response(null,200,JSON.stringify(s.feed))}
        const media=target.endsWith('jpg');
        return {getResponseCode:()=>200,getHeaders:()=>({'Content-Type':'image/jpeg'}),getContent:()=>Array.from(media?s.img:s.md)};
      }
      assert.equal(target,'https://api.buffer.com');assert.equal(o.followRedirects,false);
      const query=JSON.parse(o.payload).query;
      if(query.startsWith('mutation')){
        s.write++; assert(s.lock && s.store[s.reserved] && s.store[s.slot] && s.receipt().state==='ATTEMPT');
        assert(query.includes('shareNow')&&query.includes(JSON.stringify(text))&&query.includes(channel));
        if(s.concurrent)s.concurrent();
        if(s.reject)return response({createPost:{message:'rejected'}});
        if(s.writeFail)return response(null,s.writeFail);
        if(!s.lost)s.rows.push(s.item(s.initial));
        if(s.timeout)throw Error('timeout after write');
        return response({createPost:{post:{id:'BUF1',status:'sending',dueAt:s.stamp}}});
      }
      s.reads++;
      const fault=s.faults.shift();
      if(fault==='timeout')throw Error('timeout');
      if(fault==='gql')return response(null,200,'{"errors":[{"message":"not-a-secret"}]}');
      if(fault)return response(null,fault);
      if(query.includes('organizations'))return response({account:{organizations:[{id:'org'}]}});
      if(query.includes('channels('))return response({channels:[{id:channel,name:'entressala_',service:'instagram',timezone:zone,isQueuePaused:!!s.paused}]});
      if(query.includes('posts(')) {
        if(s.onList)s.onList();
        if(!query.includes('startDate:')) {
          const prev=s.item({text:'previous',id:'OLD',sentAt:'2026-11-10T22:00:00Z',dueAt:'2026-11-10T22:00:00Z'});
          const history=s.history||[prev];
          return response({posts:{edges:history.map(node=>({node})),pageInfo:{hasNextPage:false}}});
        }
        if(!query.includes('endDate:'))return response({posts:{edges:[],pageInfo:{hasNextPage:false}}});
        const more=!!s.paged&&!query.includes('after:');
        const edges=more?[]:s.rows.map(node=>({node}));
        return response({posts:{edges,pageInfo:s.partial?{}:{hasNextPage:more,endCursor:'cursor'}}});
      }
      assert(query.includes('post(input:'));
      if(s.lookupDown)return response(null,503);
      if(s.onId)s.onId();
      return response({post:s.rows[0]||s.history?.find(x=>query.includes(x.id))||null});
    }}};
  vm.createContext(ctx);vm.runInContext(code,ctx);s.ctx=ctx;s.receipt=()=>JSON.parse(s.store[key]||'null');
  s.run=(name=publisher)=>ctx[name]({triggerUid:name+'-uid'});s.audit=()=>Array.from(ctx.entressalaCor18Diagnostico().issues);
  ctx.entressalaCor20Instalar();s.logs=[];return s;
}
let passed=0;
function check(label,fn,date,policy) {
  const s=make(date,policy);fn(s);assert(!s.lock);assert(s.write<=1);
  assert(!JSON.stringify([s.logs,s.mail]).includes('not-a-secret'));
  console.log('PASS',label);passed++;
}

const ok=s=>{const v=s.run();assert.equal(v.state,'CONFIRMED');assert.equal(v.buffer,'BUF1');assert.equal(v.permalink,url);assert.equal(s.write,1);assert(v.mailed)};
const noWrite=(s,re)=>{assert.throws(()=>s.run(),re);assert.equal(s.write,0);assert(!s.store[s.reserved])};
for (const d of ['2026-12-13','2026-12-14','2026-12-19','2026-12-20','2026-12-25','2027-01-01'])
  check('daily '+d,ok,d);
check('receipt verified and watchdog observes without writes',s=>{ok(s);const b=JSON.stringify(s.store);assert.deepEqual(s.audit(),[]);assert.equal(b,JSON.stringify(s.store))});
check('coalesced duplicate invocations',s=>{ok(s);ok(s);s.run(rescue);s.run(final);assert.equal(s.mail.length,1)});
check('concurrent lock contention',s=>{s.concurrent=()=>assert.throws(()=>s.run(rescue),/BUSY/);ok(s);assert.equal(s.write,1)});
check('missing primary recovered, observed, and restored once',s=>{
  s.jobs.shift();assert(s.audit().includes('GATILHO_PUBLICADOR'));s.stamp=day+'T19:32:00-03:00';assert.equal(s.run(rescue).state,'CONFIRMED');assert.equal(s.jobs.length,4);
  s.ctx.entressalaCor20Instalar();s.ctx.entressalaCor20Instalar();assert.equal(s.jobs.length,4);assert.deepEqual(s.audit(),[])});
check('clock registration',s=>assert.deepEqual(s.jobs.map(t=>[t.hour,t.minute]),[[19,0],[19,32],[19,53],[20,45]]));
check('duplicate job refused',s=>{s.jobs.push(s.jobs[1]);assert.throws(s.ctx.entressalaCor20Instalar,/DUPLICADO/)});
check('delayed trigger in window',s=>{s.stamp=day+'T20:05:00-03:00';ok(s)});
check('too late, reconciliation only',s=>{s.stamp=day+'T20:11:00-03:00';noWrite(s,/SEM_REGISTRO/)});
check('manual invocation diagnostic only',s=>{assert.equal(s.ctx.entressalaV3RotinaDiaria().proof,'NO_MATCH');assert.equal(s.write,0)});
check('disabled publishing',s=>{s.store.ENTRESSALA_V3_ENABLED='false';assert.equal(s.run(rescue).state,'PAUSED');assert.equal(s.reads,0)});
check('invalid key',s=>{s.faults=[401];noWrite(s,/AUTENTICACAO/);assert.equal(s.reads,1);assert.equal(s.mail.length,1)});
check('revoked access',s=>{s.faults=[403];noWrite(s,/AUTENTICACAO/);assert.equal(s.reads,1)});
check('no configured key',s=>{delete s.store.BUFFER_API_KEY;noWrite(s,/CREDENCIAL/)});
check('temporary network',s=>{s.faults=['timeout',503];ok(s);assert.deepEqual(s.delay,[1000,2000])});
check('rate limit before sending',s=>{s.faults=[429];ok(s)});
check('outage, then safe automatic recovery',s=>{s.faults=[503,503,503];noWrite(s,/BUFFER_HTTP_503/);assert.equal(s.run(rescue).state,'CONFIRMED');assert.equal(s.write,1)});
check('partial GraphQL data',s=>{s.faults=['gql'];noWrite(s,/BUFFER_GRAPHQL/)});
check('paused channel',s=>{s.paused=true;noWrite(s,/PAUSADO/)});
check('incomplete listing',s=>{s.partial=true;noWrite(s,/INCOMPLETA/)});
check('match on second page',s=>{s.paged=true;s.rows.push(s.item());assert.equal(s.run().state,'CONFIRMED');assert.equal(s.write,0)});
check('timeout after successful mutation',s=>{s.timeout=true;ok(s);ok(s)});
check('unknown outcome stays fenced',s=>{s.timeout=s.lost=true;assert.throws(s.run,/INDETERMINADO/);assert.throws(()=>s.run(final),/INDETERMINADO/);assert.equal(s.write,1);assert.equal(s.mail.length,1)});
check('uncertain 503 on create never replayed',s=>{s.writeFail=503;assert.throws(s.run,/INDETERMINADO/);assert.throws(()=>s.run(rescue),/INDETERMINADO/);assert.equal(s.write,1)});
check('explicit refusal',s=>{s.reject=true;assert.throws(s.run,/RECUSADA/);assert.equal(s.write,1);assert.equal(s.mail.length,1)});
check('rejected existing post',s=>{s.rows=[s.item({status:'error',sentAt:null})];assert.throws(s.run,/REJECTED/);assert.equal(s.write,0);assert.equal(s.receipt().state,'REJECTED')});
check('scheduled is not delivery',s=>{s.rows=[s.item({status:'scheduled',sentAt:null})];assert.equal(s.run().state,'PENDING');assert.throws(()=>s.run(final),/PENDING/);assert.equal(s.write,0)});
check('sending transitions to sent',s=>{s.initial={status:'sending',sentAt:null};let n=0;s.onId=()=>{if(++n===2)s.rows=[s.item()]};ok(s);assert.equal(n,2)});
check('13 December stale receipt',s=>{s.store[s.slot]='ID BUF1 STATUS sending DUE x';s.store[s.reserved]='TENTATIVA '+s.stamp+' POST '+id;
  s.rows=[s.item()];s.stamp=day+'T22:30:00-03:00';assert(s.audit().includes('CONFIRMAR_BUFFER'));
  assert.equal(s.ctx.entressalaCor20Reconciliar().state,'CONFIRMED');assert.deepEqual(s.audit(),[]);assert.equal(s.write,0)});
check('no local receipt, no second create',s=>{s.rows=[s.item()];assert.equal(s.run().state,'CONFIRMED');assert.equal(s.write,0);assert(s.store[s.reserved]);assert.equal(s.receipt().origin,'PREEXISTENTE')});
check('absent approved candidate',s=>{s.feed.posts=[];noWrite(s,/SEM_FILA_PUBLICAVEL/)});
check('empty public feed never means exhausted inventory',s=>{s.feed.posts=[];assert.throws(()=>s.run(final),/SEM_FILA_PUBLICAVEL/);assert.equal(s.write,0);assert.equal(s.mail.length,1);assert.match(s.mail[0].msg,/SEM_FILA_PUBLICAVEL/);assert(!s.store[s.reserved])});
check('multiple candidates',s=>{s.feed.posts.push({...s.p});noWrite(s,/DUPLICIDADE/)});
check('QA pending',s=>{s.p.editorial_qa.status='PENDING_REVIEW';noWrite(s,/QA_BLOQUEADO/)});
check('stale review',s=>{s.p.editorial_review.checked_at='2026-12-05T13:00:00Z';noWrite(s,/QA_BLOQUEADO/)});
check('queue changed after remote read',s=>{s.onList=()=>{s.p.approved=false};noWrite(s,/CANDIDATO_OU_ROTINA_MUDOU/)});
check('unapproved media bytes',s=>{s.img=Buffer.from('different');noWrite(s,/QA_BLOQUEADO/)});
check('other Buffer publication',s=>{s.rows=[s.item({text:'other'})];noWrite(s,/CONFLITO/)});
check('altered caption with matching ID',s=>{s.rows=[s.item({text:id})];noWrite(s,/IDENTIDADE/)});
check('two Buffer records',s=>{s.rows=[s.item(),s.item({id:'BUF2'})];noWrite(s,/CONFLITO/)});
check('wrong day',s=>{s.rows=[s.item({sentAt:'2026-12-12T22:00:00Z'})];noWrite(s,/DATA_DIVERGENTE/)});
check('failed pre-commit storage',s=>{s.drop=s.key;noWrite(s,/NAO_PERSISTIDO/)});
check('confirmation outage then recovery',s=>{s.lookupDown=true;assert.throws(s.run,/503/);assert.equal(s.receipt().state,'ATTEMPT');s.lookupDown=false;assert.equal(s.run(rescue).state,'CONFIRMED');assert.equal(s.write,1)});
check('incorrect record returned by ID',s=>{s.onId=()=>{s.rows[0].id='BUF2'};assert.throws(s.run,/ID_NAO_LOCALIZADO/);assert.equal(s.receipt().state,'ATTEMPT')});
check('missing permalink',s=>{s.initial={externalLink:null};assert.equal(s.run().state,'UNVERIFIED');assert(s.audit().includes('BUFFER_UNVERIFIED'));assert.equal(s.mail.length,0)});
check('untrusted link',s=>{s.initial={externalLink:'https://instagram.com.evil.test/p/X/'};assert.equal(s.run().state,'UNVERIFIED')});
check('missing sentAt',s=>{s.initial={sentAt:null};assert.equal(s.run().state,'UNVERIFIED')});
check('independent audit fails closed on read outage',s=>{ok(s);s.faults=[503,503,503];assert(s.audit().includes('PROVA_REMOTA_INDISPONIVEL'))});
check('independent audit finds vanished post',s=>{ok(s);s.rows=[];assert(s.audit().includes('SEM_PROVA_BUFFER'))});
check('email failure repaired without another creation',s=>{s.mailDown=true;assert.throws(s.run,/EMAIL/);s.mailDown=false;ok(s);assert.equal(s.mail.length,1)});
check('wrong trigger identity blocks write',s=>{assert.throws(()=>s.ctx.entressalaV3RotinaDiaria({triggerUid:'other'}),/GATILHO_NAO_IDENTIFICADO/);assert.equal(s.write,0)});
check('invalid runtime configuration on re-read',s=>{s.onList=()=>{s.store.ENTRESSALA_V3_ENABLED='false'};noWrite(s,/ROTINA_MUDOU/)});
check('reservation held by another ID',s=>{s.store[s.reserved]='TENTATIVA x POST CONFLICT';assert.throws(s.run,/RESERVA_DIVERGENTE/);assert.equal(s.write,0)});
check('partial marker only after crash',s=>{s.store[s.slot]='TENTATIVA unknown';noWrite(s,/INDETERMINADO/)});
check('interrupted before legacy markers',s=>{s.store[s.key]=JSON.stringify(s.ctx.cor20Base_(s.p,'CLOCK'));noWrite(s,/INDETERMINADO/)});
check('Friday and edition failure stay independent',s=>{ok(s);assert(s.audit().includes('REVISTA_NAO_VERIFICADA'))},'2026-12-18');
check('date filter misses delivery, unfiltered channel finds it',s=>{s.history=[s.item()];assert.equal(s.run().state,'CONFIRMED');assert.equal(s.write,0)});
check('empty channel must not authorize creation',s=>{s.history=[];noWrite(s,/HISTORICO_INDISPONIVEL/)});
check('scheduled conflict excluded by date filter',s=>{s.history=[s.item({text:'other',sentAt:null,status:'scheduled'})];noWrite(s,/CONFLITO_DIA/)});
check('primary reinstalls missing recovery only',s=>{s.jobs.splice(1,1);ok(s);assert.equal(s.jobs.filter(j=>j.getHandlerFunction()===rescue).length,1)});
check('paused system does not reinstall',s=>{s.jobs.shift();s.store.ENTRESSALA_V3_ENABLED='false';s.run(rescue);assert.equal(s.jobs.length,3);assert.equal(s.write,0)});
check('clock repair failure does not cancel confirmed publication',s=>{s.jobs.splice(1,1);s.ctx.ScriptApp.newTrigger=()=>{throw Error('quota')};assert.throws(s.run,/VERIFICAR_GATILHOS/);assert.equal(s.receipt().state,'CONFIRMED');assert.equal(s.write,1)});
function publicPhoto(s) {
  delete s.p.editorial_review.rights_evidence_checked;
  delete s.p.editorial_review.findings.rights_evidence_checked;
}
check('public photo with seven checks and no license',s=>{publicPhoto(s);ok(s)},'2026-12-17','public');
check('photo still requires visual inspection',s=>{publicPhoto(s);delete s.p.editorial_review.visual_mobile_checked;noWrite(s,/QA_BLOQUEADO/)},'2026-12-17','public');
check('mixed media keep the eighth check',s=>{publicPhoto(s);noWrite(s,/QA_BLOQUEADO/)},'2026-12-17','mixed');
check('historic package keeps old contract',s=>{publicPhoto(s);noWrite(s,/QA_BLOQUEADO/)},'2026-12-16','public');
check('existing approved packet remains publishable',ok,'2026-12-17');
console.log('COR20_OK',passed);
