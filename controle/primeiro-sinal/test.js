const fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const read=p=>fs.readFileSync(__dirname+'/'+p,'utf8');
const ctx=vm.createContext({});
vm.runInContext(read('PrimeiroSinal.gs'),ctx);
const render=ctx.ecSinalMontar_, seed=JSON.parse(read('Email/exemplo-dados.json'));
const sample={id:'EC-2026-12-14-A0900',tipo:'alerta',primeiro_sinal:seed};
const minimal=structuredClone(sample);
delete minimal.primeiro_sinal.aberturas;
delete minimal.primeiro_sinal.emissao;
const mixed=structuredClone(minimal);
Object.assign(mixed.primeiro_sinal,{assunto:'Teatro e música',atracao:'Orquestra “São Paulo” & Coro',url:'https://example.org/?a=1&b=3',contexto:'Exemplo de teste <script> não é HTML. Acesso pela entrada principal.',local:'Auditório do Centro Cultural de São José dos Campos'});
const long=structuredClone(sample);
Object.assign(long.primeiro_sinal,{atracao:'Orquestra Municipal e Coral de São Paulo apresentam Beethoven',cidade:'São José dos Campos',editoria:'Música clássica',local:'Auditório do Conservatório de Música de Campinas',cta:'Conferir a programação completa e reservar ingressos'});
let count=0;
function check(x,label){assert(x,label);count++;}
const a=render(sample);
check(a.assunto==='ENTRESSALA | Primeiro Sinal — '+seed.assunto,'subject');
check(a.html===read('Email/exemplo.html').trim(),'golden html');
check(a.texto.replace(/\n+/g,'\n')===read('Email/exemplo-texto.txt').trim().replace(/\n+/g,'\n'),'text');
check(render(a).html===a.html,'repeat');
check(!('html' in sample),'immutable');
for(const tipo of ['edicao','edicao_web']){const x={tipo,id:'EC-2026-12-17',html:'web'};check(render(x)===x,'weekly');}
check(!render(minimal).html.includes('Próximas aberturas'),'optional');
check(render(mixed).html.includes('a=1&amp;b=3')&&!render(mixed).html.includes('<script>'),'escape');
check(!render({...sample,html:'<iframe>',texto:'tamper',assunto:'tamper'}).html.includes('<iframe>'),'overwrite');
for (const key of Object.keys(seed).filter(x=>!['aberturas','emissao'].includes(x))) {
  let m=structuredClone(sample);delete m.primeiro_sinal[key];assert.throws(()=>render(m),/COR22/);count++;
}
for(const url of ['mailto:a','http://example.org','javascript:void(0)','https://127.0.0.1/a','https://private.local/x','https://user@example.org/','https://public.org@private.org/x','https://example.org/\n','https://example.org/%0A','https://example.org/"','https://example.org/\\']){
  assert.throws(()=>render({...sample,primeiro_sinal:{...seed,url}}),/COR22/);count++;
}
for(const fields of [{dia:'31',mes_ano:'FEV 2028'},{mes_ano:'OUT 2026'},{emissao:'15 dez 2026'},{assunto:'a\r\nb'},{assunto:'A'.repeat(160)},{editoria:'{{alerta}}'},{aberturas:{titulo_etapas:'a',etapas:[]}}]){
  assert.throws(()=>render({...sample,primeiro_sinal:{...seed,...fields}}),/COR22/);count++;
}
check(render({...sample,primeiro_sinal:{...seed,dia:'29',mes_ano:'FEV 2028'}}).texto.includes('29 FEV 2028'),'leap year');
const cases=[sample,minimal,mixed,long];
for(const o of cases){
  const out=render(o);
  check(!/\{\{|<script|<img|<iframe/i.test(out.html),'safe template');
  check(out.texto.includes(o.primeiro_sinal.url)&&out.texto.includes(o.primeiro_sinal.chamada),'alternate');
}
if(process.argv[2])fs.writeFileSync(process.argv[2],JSON.stringify(cases.map(render)));
console.log('COR22_RENDER_OK',count,crypto.createHash('sha256').update(a.html).digest('hex'));

// Exercise the BRT boundaries in the installed module. The file lock and reservation
// are exercised separately by the Apps Script in-memory queue integration test.
const fixture=structuredClone(minimal);
fixture.primeiro_sinal.mes_ano='DEZ 2032';
let boundaries=0;
let stable=true;
ctx.ecFilaEstavel_=()=>stable;
ctx.ecQuarentena_=(file,name,io,summary,why)=>{summary.reason=why;};
ctx.ecSha_=s=>crypto.createHash('sha256').update(s).digest('hex');
function verifyWindow(m,t,expected,active=true){
  const summary={bloqueados:0};
  const io={agora:()=>new Date(t).toISOString(),ativo:()=>active,log:msg=>{summary.reason=msg;}};
  assert.equal(ctx.ecSinalConferir_(io,{},m.id+'.json',JSON.stringify(m),render(m),summary),expected);
  if(expected) assert.match(summary.reason,/^COR22_VALIDADO EC-.* SHA256 [0-9a-f]{64}$/);
  else if(active&&stable) assert.equal(summary.reason,'COR22_FORA_DO_PRAZO');
  else assert.equal(summary.bloqueados,1);
  boundaries++;
}
for(let i=0;i<365;i++){
  const t=Date.parse('2026-12-15T03:00:00Z')+i*86400000, day=new Date(t).toISOString().slice(0,10);
  const m={...fixture,id:'EC-'+day+'-A0900',valido_ate:day+'T10:00:00-03:00'};
  verifyWindow(m,t+36000000-1,true);
  verifyWindow(m,t+36000000,false);
  verifyWindow(m,t+35000000,false,false);
  stable=false;
  verifyWindow(m,t+35000000,false);
  stable=true;
  delete m.valido_ate;
  verifyWindow(m,t-1,false);
  verifyWindow(m,t+86400000-1,true);
  verifyWindow(m,t+86400000,false);
}
assert.equal(boundaries,2555);
fixture.primeiro_sinal.aberturas={titulo_etapas:'Calendário',etapas:Array.from({length:8},(_,i)=>
  ({data:'16 dez',hora:'1'+i+'h',etapa:'Esporte & Cultura · '+i}))};
const eight=render(fixture);
assert.equal(eight.html.match(/Esporte &amp; Cultura ·/g).length,8);
assert.equal(eight.texto.match(/Esporte & Cultura ·/g).length,8);
fixture.primeiro_sinal.aberturas.etapas.push(fixture.primeiro_sinal.aberturas.etapas[0]);
assert.throws(()=>render(fixture),/COR22_ETAPAS/);
console.log('COR22_BRT_OK',boundaries,'OPTIONAL_LIMIT_OK');
