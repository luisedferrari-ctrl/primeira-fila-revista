// Test exercises the installed queue processor with in-memory IO. No Drive, HTTP or email.
function testarPrimeiroSinalSemEnviar(){
  const sample={id:'EC-2032-12-15-A0900',tipo:'alerta',valido_ate:'2032-12-15T10:00:00-03:00',
    primeiro_sinal:{assunto:'Ensaio, reservas até as 10h',editoria:'Música',cidade:'São Paulo',atracao:'Ensaio & teste',
      chamada:'Reserve até as 10h',contexto:'A reserva para o ensaio é gratuita. Confira a classificação antes de reservar.',
      resumo:'As reservas fecham hoje às 10h.',cta:'Consultar reserva',url:'https://example.org/reserva?a=1&b=2',
      dia:'17',mes_ano:'DEZ 2032',local:'Teatro de ensaio',servico:'São Paulo · 20h'}};
  const tests=[];
  function check(name,fn){try{tests.push({name,ok:!!fn()});}catch(e){tests.push({name,ok:false});}}
  function trial(change,opts){
    const m=JSON.parse(JSON.stringify(sample)),o=opts||{};
    if(change)change(m);
    const raw=JSON.stringify(m),name=m.id+'.json',st={sent:0,quarantine:0,archive:0,state:o.state||'',reads:0};
    const io={arquivos:()=>{let more=true;return {hasNext:()=>more,next:()=>{more=false;return name;}};},
      nome:f=>f,id:()=>name,ler:()=>++st.reads>1&&o.drift?raw+' ':raw,
      estado:()=>st.state,gravar:(k,v)=>{if(!o.ignore)st.state=v;},
      cota:()=>o.noQuota?0:4,ativo:()=>!o.paused,mesmoNome:()=>o.dupe?2:1,jaArquivado:()=>!!o.archived,
      agora:()=>o.now||'2032-12-15T12:10:00Z',log:()=>{},erro:()=>{},quarentena:()=>st.quarantine++,
      arquivar:()=>st.archive++,enviar:v=>{st.sent++;st.msg=v;st.reserved=st.state.startsWith('EM_ENVIO|');if(o.timeout)throw Error('mock');}};
    st.run=()=>ecDistribuirFila_(io);
    st.run();return st;
  }
  check('modelo integral',()=>{const s=trial();return s.sent===1&&s.archive===1&&s.reserved&&s.state.startsWith('ENVIADO|')&&
    s.msg.subject==='ENTRESSALA | Primeiro Sinal — Ensaio, reservas até as 10h'&&s.msg.body.includes('Ensaio & teste')&&
    s.msg.htmlBody.includes('Ensaio &amp; teste')&&s.msg.htmlBody.includes('a=1&amp;b=2')&&s.msg.htmlBody.includes('15 dez 2032')&&
    !s.msg.htmlBody.includes('{{')&&!s.msg.attachments&&s.msg.to===EC.destinatarios;});
  check('etapas',()=>{const s=trial(m=>m.primeiro_sinal.aberturas={titulo_etapas:'Depois',etapas:[{data:'16 dez',hora:'10h',etapa:'Bilheteria'}]});return s.msg.body.includes('Bilheteria')&&s.msg.htmlBody.includes('Bilheteria');});
  check('cota e retomada',()=>{const o={noQuota:true},s=trial(null,o);if(s.state||s.sent)return false;o.noQuota=false;s.run();s.run();return s.sent===1;});
  check('tempo esgotado sem reenvio',()=>{const s=trial(null,{timeout:true});s.run();return s.sent===1&&s.state.startsWith('ERRO|');});
  check('arquivar depois do prazo sem repetir',()=>{const s=trial(null,{state:'ENVIADO|mock',now:'2032-12-16T03:10:00Z'});return !s.sent&&s.archive===1;});
  for(const k of ['dupe','archived','drift','paused','ignore']){
    check(k,()=>{const s=trial(null,{[k]:true});return !s.sent&&!s.state&&!s.archive;});
  }
  for(const time of ['2032-12-15T13:00:00Z','2032-12-16T03:01:00Z']){
    check('expirado '+time,()=>{const s=trial(null,{now:time});return !s.sent&&!s.state&&s.quarantine===1;});
  }
  const invalid=[m=>delete m.primeiro_sinal,m=>m.primeiro_sinal.url='http://example.org',
    m=>m.primeiro_sinal.assunto='teste\nBcc: teste',m=>m.primeiro_sinal.dia='32',
    m=>m.primeiro_sinal.aberturas={etapas:[]},m=>m.primeiro_sinal.cidade='{{cidade}}',
    m=>m.primeiro_sinal.mes_ano='NOV 2032',m=>m.pdf='x.pdf',m=>m.id='EC-2032-12-15'];
  invalid.forEach((fn,i)=>check('contrato '+i,()=>{const s=trial(fn);return !s.sent&&!s.state&&s.quarantine===1;}));
  const report={version:'COR22.1',tests:tests.length,fail:tests.filter(t=>!t.ok).map(t=>t.name),
    html_sha256:ecSha_(ecSinalMontar_(sample).html),real_sends:0};
  Logger.log(JSON.stringify(report));
  if(report.fail.length)throw Error('COR22_TEST_FAILED');
  return report;
}
