const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
let day='2026-12-14', code=200, valid=true, online=true, locked=false;
const post={id:'TEST',publish_local_date:day,approved:true,eligibleForScheduling:true,assetsReady:true,editorial_qa:{status:'APPROVED'}};
const feed={brand:'ENTRESSALA',channel:'@entressala_',posts:[post]};
const triggers=['publisher'];
const props={enabled:'true',BUFFER_API_KEY:'fixture',ENTRESSALA_V3_DIA_20261214:'unused','ENTRESSALA_V3_DIA_2026-12-14':'TENTATIVA test POST TEST',p_TEST:'ID abc STATUS sent DUE none'};
const logs=[];
const env={E_V3:{ENABLED:'enabled',KEY_PREFIX:'p_',HANDLER:'publisher'},Logger:{log:x=>logs.push(x)},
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
check('absent',()=>change(feed,'posts',[],()=>expect('SEM_REGULAR')));
check('duplicate',()=>change(feed,'posts',[post,post],()=>expect('DUPLICIDADE')));
check('review pending',()=>change(post.editorial_qa,'status','PENDING_REVIEW',()=>expect('QA_PENDENTE')));
check('wrong reservation',()=>change(props,'ENTRESSALA_V3_DIA_'+day,'POST OTHER',()=>expect('RESERVA_AUSENTE_OU_DIVERGENTE')));
for(const [v,issue] of [['TENTATIVA','ENVIO_INDETERMINADO'],['ID abc STATUS error DUE x','BUFFER_ERRO'],['ID abc STATUS scheduled DUE x','CONFIRMAR_BUFFER']])check(issue,()=>change(props,'p_TEST',v,()=>expect(issue)));
day='2026-12-12';check('weekend',()=>assert.equal(env.cor18Audit_().skipped,true));
day='2026-12-11';check('Friday marker confirmed',()=>assert.deepEqual(issues(),['SEM_REGULAR']));
check('draft',()=>{valid=false;expect('REVISTA_SEM_MARCO_PUBLICADO')});
check('Friday unavailable',()=>{code=503;expect('REVISTA_NAO_VERIFICADA')});
check('no secret in logs',()=>assert.ok(!logs.join('').includes('fixture')));
console.log('COR18_OK '+n);
