const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
let day='2026-12-14', code=200, valid=true, online=true, locked=false;
const post={id:'TEST',publish_local_date:day,approved:true,eligibleForScheduling:true,assetsReady:true,editorial_qa:{status:'APPROVED'}};
const feed={brand:'ENTRESSALA',channel:'@entressala_',posts:[post]};
const triggers=['publisher'];
const props={enabled:'true',BUFFER_API_KEY:'fixture',ENTRESSALA_V3_DIA_20261214:'unused','ENTRESSALA_V3_DIA_2026-12-14':'TENTATIVA test POST TEST',p_TEST:'ID abc STATUS sent DUE none'};
const logs=[];
// Isolate legacy checks. The integrated observer runs in test_cor20.js.
const env={cor20Observar_:()=>{},E_V3:{ENABLED:'enabled',KEY_PREFIX:'p_',HANDLER:'publisher'},Logger:{log:x=>logs.push(x)},
  eV3Hoje_:()=>day,eV3Props_:()=>({getProperty:k=>props[k]}),eV3Feed_:()=>{if(!online)throw Error();return feed},
  ScriptApp:{getProjectTriggers:()=>triggers.map(n=>({getHandlerFunction:()=>n})),newTrigger:n=>({
    timeBased(){return this},atHour(h){assert.equal(h,20);return this},nearMinute(m){assert.equal(m,45);return this},
    everyDays(d){assert.equal(d,1);return this},inTimezone(t){assert.equal(t,'America/Sao_Paulo');return this},
    create(){assert.equal(locked,true);triggers.push(n)}})},
  LockService:{getScriptLock:()=>({waitLock(){if(locked)throw Error('busy');locked=true},releaseLock(){locked=false}})},
  UrlFetchApp:{fetch:(url,opt)=>{assert.equal(opt.method,'get');assert.ok(url.endsWith('2026-12-10.json'));return {getResponseCode:()=>code,getContentText:()=>JSON.stringify({id:'EC-2026-12-10',date:'2026-12-10',status:valid?'PUBLISHED':'DRAFT',publicUrl:'https://primeira-fila-revista.pages.dev/edicoes/2026-12-10/'})}}}};
vm.runInNewContext(fs.readFileSync('instagram/COR18.gs','utf8'),env);
let n=0;
function check(label,fn){fn();n++;console.log('PASS '+label)}
function issues(){return Array.from(env.entressalaCor18Diagnostico().issues)}
function expect(k){assert.ok(issues().includes(k),k)}
function change(obj,k,v,fn){let old=obj[k];obj[k]=v;try{fn()}finally{obj[k]=old}}
check('missing watchdog',()=>expect('GATILHO_COR18'));
check('lock contention',()=>{locked=true;assert.throws(env.entressalaCor18Instalar,/busy/);locked=false});
check('idempotent install',()=>{env.entressalaCor18Instalar();env.entressalaCor18Instalar();assert.equal(triggers.length,2)});
check('normal',()=>{assert.deepEqual(issues(),[]);env.entressalaCor18Vigiar()});
check('duplicate watchdog',()=>{triggers.push(triggers[1]);assert.throws(env.entressalaCor18Instalar,/gatilhos/);assert.equal(locked,false);triggers.pop()});
check('missing publisher',()=>change(triggers,0,'other',()=>expect('GATILHO_PUBLICADOR')));
check('disabled',()=>change(props,'enabled','false',()=>expect('ROTINA_DESATIVADA')));
check('missing configuration',()=>change(props,'BUFFER_API_KEY','',()=>expect('CONEXAO_NAO_CONFIGURADA')));
check('missing feed',()=>{online=false;assert.throws(env.entressalaCor18Vigiar,/FILA_INDISPONIVEL/);online=true});
check('wrong channel',()=>change(feed,'channel','other',()=>expect('FILA_INDISPONIVEL')));
check('absent',()=>change(feed,'posts',[],()=>expect('SEM_FILA_PUBLICAVEL')));
check('duplicate',()=>change(feed,'posts',[post,post],()=>expect('DUPLICIDADE')));
check('review pending',()=>change(post.editorial_qa,'status','PENDING_REVIEW',()=>expect('QA_PENDENTE')));
check('wrong reservation',()=>change(props,'ENTRESSALA_V3_DIA_'+day,'POST OTHER',()=>expect('RESERVA_AUSENTE_OU_DIVERGENTE')));
for(const [v,issue] of [['TENTATIVA','ENVIO_INDETERMINADO'],['ID abc STATUS error DUE x','BUFFER_ERRO'],['ID abc STATUS scheduled DUE x','CONFIRMAR_BUFFER']])check(issue,()=>change(props,'p_TEST',v,()=>expect(issue)));
day='2026-12-12';check('before transition',()=>assert.equal(env.cor18Audit_().skipped,true));
for(day of ['2026-12-13','2026-12-19','2026-12-20']){
  check(day+' missing post',()=>assert.deepEqual(issues(),['SEM_FILA_PUBLICAVEL']));
  check(day+' verified receipt',()=>change(post,'publish_local_date',day,()=>
    change(props,'ENTRESSALA_V3_DIA_'+day,'TENTATIVA test POST TEST',()=>assert.deepEqual(issues(),[]))));
}
day='2026-12-11';check('Friday marker confirmed',()=>assert.deepEqual(issues(),['SEM_FILA_PUBLICAVEL']));
check('draft',()=>{valid=false;expect('REVISTA_SEM_MARCO_PUBLICADO')});
check('Friday unavailable',()=>{code=503;expect('REVISTA_NAO_VERIFICADA')});
check('no secret in logs',()=>assert.ok(!logs.join('').includes('fixture')));
console.log('COR18_OK '+n);

// Exercise the real daily selection and reservation logic, with no external APIs.
const publisher={cor20Antes_:()=>null,Logger:{log:()=>{}}, LockService:{getScriptLock:()=>({waitLock(){},releaseLock(){}})}};
vm.runInNewContext(fs.readFileSync('instagram/ENTRESSALA_Publicador_V3.gs','utf8'),publisher);
const store=new Map([['ENTRESSALA_V3_ENABLED','true']]);
let calls=0, visits=0, warnings=0, queue=[];
publisher.eV3Props_=()=>({getProperty:k=>store.get(k),setProperty:(k,v)=>store.set(k,v)});
publisher.eV3Hoje_=()=>day;
publisher.eV3Feed_=()=>{visits++;return {posts:queue}};
publisher.eV3Aviso_=()=>{warnings++};
publisher.eV3Buffer_=query=>{
  assert.ok(query.includes('mode: shareNow'));
  assert.ok(store.has('ENTRESSALA_V3_DIA_'+day));
  return {id:'offline-'+(++calls),status:'sent'};
};
publisher.eV3ValidarPacote_=p=>{if(p.editorial_qa.status!=='APPROVED')throw Error('QA pending')};
day='2026-12-12';
publisher.eV3Ciclo_();
assert.equal(visits,0);
for (day of ['2026-12-13','2026-12-14','2026-12-15','2026-12-16','2026-12-17','2026-12-18','2026-12-19','2026-12-25']){
  const id='TEST-'+day;
  const p={...post,id,verified_at:day,publish_local_date:day,valid_through_local_date:day,
    factual_sources:['https://example.org/'],source_edition_id:'EC-2026-12-10',
    source_article_url:'https://primeira-fila-revista.pages.dev/edicoes/2026-12-10/materias/example/',
    date_city_visible:true,image_uniqueness_checked:true,newsfirst_option_b_checked:true,caption:'Test',
    images:['https://raw.githubusercontent.com/luisedferrari-ctrl/primeira-fila-revista/entressala-piloto-2026-11/instagram/assets/'+id+'/01.jpg'],
    credits_document:'https://github.com/luisedferrari-ctrl/primeira-fila-revista/blob/entressala-piloto-2026-11/instagram/assets/'+id+'/CREDITOS.md'};
  const before=calls;
  queue=[p,{...p,id:'DUP'}];
  publisher.eV3Ciclo_();
  queue=[{...p,publish_local_date:'2026-12-11'}];
  publisher.eV3Ciclo_();
  queue=[{...p,editorial_qa:{status:'PENDING_REVIEW'}}];
  assert.throws(publisher.eV3Ciclo_,/QA pending/);
  assert.equal(calls,before);
  assert.equal(store.has('ENTRESSALA_V3_DIA_'+day),false);
  queue=[p];
  publisher.eV3Ciclo_();
  publisher.eV3Ciclo_();
  assert.equal(calls,before+1);
}
assert.equal(warnings,24);
assert.equal(calls,8);
console.log('PUBLISHER_DAILY_OK 7 consecutive days plus holiday, no duplicate sends');
