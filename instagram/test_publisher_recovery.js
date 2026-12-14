// COR15 offline, fixed historical fixtures. No live URLs are called.
'use strict';
const {strict:assert}=require('assert'), fs=require('fs'), path=require('path'), crypto=require('crypto'), vm=require('vm');
const read=f=>fs.readFileSync(path.join(__dirname,f));
const code=read('ENTRESSALA_Publicador_V3.gs').toString();
const day='2026-12-03', at=Date.parse(day+'T19:06:33-03:00');
const sample=JSON.parse(read('fila-publicavel.json')).posts.find(p=>p.publish_local_date===day);
const folder='assets/'+sample.id+'/';
const md=read(folder+'CREDITOS.md');
const demo=process.argv.includes('--demo');
const im=demo?Buffer.from('fixture-only'):read(folder+'01.jpg');
if(demo) sample.editorial_qa.media_sha256[0]=sample.editorial_review.reviewed_media_sha256[0]=crypto.createHash('sha256').update(im).digest('hex');
let count=0;
function test(name, opts={}, expected=1){
  const props=new Map(), delays=[], hits={queue:0,image:0,credits:0};
  let locked=false, postCount=0, alerts=0;
  const ctx={Date:class extends Date{static now(){return at;}},
    Utilities:{DigestAlgorithm:{SHA_256:'sha256'}, Charset:{UTF_8:'utf8'},
      computeDigest:(a,x,e)=>Array.from(new Int8Array(crypto.createHash(a).update(typeof x==='string'?x:Buffer.from(x),e).digest())),
      sleep:ms=>{assert(!locked);delays.push(ms)}},Logger:{log:()=>{}},
    LockService:{getScriptLock:()=>({waitLock(){assert(!locked);locked=true},releaseLock(){locked=false}})},
    UrlFetchApp:{fetch(url,params){
      assert(url.startsWith('https://raw.githubusercontent.com/'));assert.equal(params.method,'get');
      const k=url.includes('fila-publicavel.json')?'queue':url.endsWith('.jpg')?'image':'credits';
      const index=hits[k]++;const status=(opts[k]||[])[index]??200;
      if(typeof status==='string')throw Error(status);
      const pkg=JSON.parse(JSON.stringify({brand:'ENTRESSALA',channel:'@entressala_',posts:[sample]}));
      if(k==='queue'&&index>0&&opts.change)opts.change(pkg);
      if(k==='queue'&&opts.initial)opts.initial(pkg);
      return {getResponseCode:()=>status,getHeaders:()=>({'Content-Type':k==='image'?'image/jpeg':'text/plain','Retry-After':opts.hint}),
        getContent:()=>Array.from(new Int8Array(k==='image'?im:md)),getContentText:()=>JSON.stringify(pkg)};
    }}};
  ctx.cor20Antes_=()=>null; // Fake only the new remote preflight. See test_cor20.js.
  vm.createContext(ctx);vm.runInContext(code,ctx);
  const enabled=vm.runInContext('E_V3.ENABLED',ctx);props.set(enabled,'true');
  ctx.eV3Hoje_=()=>opts.rollover&&hits.queue>1?'2026-12-04':day;
  ctx.eV3Props_=()=>({getProperty:k=>props.get(k),setProperty:(k,v)=>props.set(k,v)});
  ctx.eV3Aviso_=()=>{alerts++};
  ctx.eV3Buffer_=()=>{assert(locked);postCount++;if(opts.ambiguous)throw Error('timeout');return {id:'FAKE',status:'sent'}};
  if (opts.url) {
    assert.throws(()=>ctx.eV3GetSeguro_(opts.url),/origem/);
  } else {
    const action=()=>ctx.eV3Ciclo_();
    if(opts.ambiguous){assert.throws(action,/timeout/);action();}
    else if(opts.none||opts.busy||opts.reserved){
      if(opts.reserved)props.set('ENTRESSALA_V3_DIA_'+day,'RESERVED');
      if(opts.busy)ctx.LockService.getScriptLock=()=>({waitLock(){throw Error('lock busy')}});
      if(opts.busy)assert.throws(action,/lock busy/);else action();
    } else if(!expected){assert.throws(action);assert.equal(alerts,1)}
    else {action();if(opts.replay)action()}
  }
  assert.equal(locked,false);assert.equal(postCount,expected,name);
  if(!expected&&!opts.reserved)assert.equal(props.size,1,name+' must not consume a slot');
  assert.deepEqual(delays,opts.delays||[],name);if(opts.reads!=null)assert.equal(hits.queue,opts.reads,name);
  count++;console.log('PASS',name);
}
test('normal',{reads:1});
test('503 then recovered',{queue:[503],delays:[2000],reads:3});
test('network timeout then recovery',{queue:['Timed out'],delays:[2000],reads:3});
test('JPEG and credits intermittent',{image:[502,504],credits:[408],delays:[2000,5000,2000],reads:2});
test('429 exact delay',{queue:[429],hint:'7',delays:[7000]});
test('429 HTTP date',{queue:[429],hint:new Date(at+6000).toUTCString(),delays:[6000]});
test('429 long wait respected',{queue:[429],hint:'80',reads:1},0);
test('global retry limit',{queue:[500,503],image:[502,503],credits:[503],delays:[2000,5000,2000,5000]},0);
test('read timeout limit',{queue:['timeout','timeout','timeout'],delays:[2000,5000],reads:3},0);
test('authorization error',{queue:['Permission denied: timeout'],reads:1},0);
for(const status of [401,403,404,422])test('no retry '+status,{queue:[status],reads:1},0);
test('blocked after recovery',{image:[503],delays:[2000],change:x=>x.posts[0].editorial_qa.status='BLOCKED_REVIEW'},0);
test('caption changed',{credits:[503],delays:[2000],change:x=>x.posts[0].caption+='!'},0);
test('slot duplicated',{image:[503],delays:[2000],change:x=>x.posts.push(x.posts[0])},0);
test('cancelled',{image:[503],delays:[2000],change:x=>x.posts=[]},0);
test('day changed',{image:[503],delays:[2000],rollover:true},0);
test('recheck failed',{queue:[200,403],image:[503],delays:[2000]},0);
test('empty queue',{none:true,initial:x=>x.posts=[]},0);
test('lock contested',{busy:true,image:[503],delays:[2000]},0);
test('already reserved',{reserved:true,credits:[503],delays:[2000]},0);
test('repeat after recovery',{replay:true,image:[503],delays:[2000]});
test('Buffer timeout never retried',{ambiguous:true,image:[503],delays:[2000]});
test('reject arbitrary GET target',{url:'https://api.buffer.com'},0);
console.log('COR15_OK',count,demo?'demo':'historical files','no external calls');
