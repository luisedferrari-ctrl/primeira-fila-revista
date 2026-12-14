// DISTRIBUIDOR-v1.2 | entrega da revista digital, sem efeito sobre as filas históricas.
function ecSha_(data){
  const a=Utilities.DigestAlgorithm.SHA_256;
  const bytes=typeof data==='string'?Utilities.computeDigest(a,data,Utilities.Charset.UTF_8):Utilities.computeDigest(a,data);
  return bytes.map(b=>('0'+(b&255).toString(16)).slice(-2)).join('');
}
function ecUrlEdicao_(day){return 'https://primeira-fila-revista.pages.dev/edicoes/'+day+'/';}
function ecContrato_(m) {
  const day=m.id.slice(3,13);
  if(day<'2026-12-17')return;
  const d=new Date(day+'T12:00:00Z');
  if (!Number.isFinite(d.getTime()) || d.toISOString().slice(0,10)!==day) throw Error('DATA_INVALIDA');
  if (m.tipo==='alerta') {
    if (m.id==='EC-'+day) throw Error('ID_RESERVADO_PARA_EDICAO');
    return;
  }
  if (m.tipo!=='edicao_web'||m.id!=='EC-'+day||Object.prototype.hasOwnProperty.call(m,'pdf')||
      m.url!==ecUrlEdicao_(day))throw Error('EDICAO_FORA_DO_CONTRATO');
}
function ecLerProva_(url) {
  const r=UrlFetchApp.fetch(url,{method:'get',followRedirects:true,muteHttpExceptions:true});
  if (r.getResponseCode()!==200) throw Error('HTTP_PROVA_'+r.getResponseCode());
  return {body:r.getContentText('UTF-8'),hash:ecSha_(r.getContent())};
}
function ecConferirEdicao_(m,ler) {
  const day=m.id.slice(3,13);
  if (m.url!==ecUrlEdicao_(day) || m.id!=='EC-'+day) throw Error('URL_EDICAO');
  const meta=JSON.parse(ler(m.url+'dados/edicao-'+day+'.json').body);
  if (!meta || meta.id!==m.id || meta.date!==day || meta.publicUrl!==m.url ||
      meta.status!=='PUBLISHED' || meta.brand!=='ENTRESSALA' ||
      meta.publicationVerification!=='VERIFIED_PRODUCTION_SMOKE' ||
      !Number.isFinite(Date.parse(meta.publishedVerifiedAt)) || Date.parse(meta.publishedVerifiedAt)>Date.now()+60000 ||
      !/^https:\/\/github\.com\/luisedferrari-ctrl\/primeira-fila-revista\/actions\/runs\/[1-9]\d*$/.test(meta.publicationEvidence))
    throw Error('PROVA_PUBLICACAO_PENDENTE');
  const v=JSON.parse(ler(m.url+'visual_gate.json').body);
  const a=JSON.parse(ler(m.url+'editorial_gate.json').body);
  if (a.id!==m.id || a.channel!=='revista'||v.id!==m.id||v.template_version!=='entressala-editorial-template-v1'||
      v.review?.decision!=='APPROVED'||a.review?.decision!=='APPROVED'||
      !/^[0-9a-f]{40}$/.test(a.review.browser_commit)||v.review.browser_commit!==a.review.browser_commit ||
      !v.email_units || Array.isArray(v.email_units) || Object.keys(v.email_units).length<3 ||
      !/^[0-9a-f]{64}$/.test(v.review.email_sha256)) throw Error('QA_INDISPONIVEL');
  const preview=ler(m.url+'email-preview.html');
  if(preview.hash!==v.review.email_sha256 || ecSha_(preview.body)!==preview.hash)
    throw Error('PREVIA_PUBLICA_DIVERGENTE');
  return ecSha_(m.html)===preview.hash && m.html===preview.body;
}
// Nunca repetir uma tentativa de envio de leitores. A leitura final detecta mudança na fila.
function ecFilaEstavel_(io,f,nome,bruto){
  return io.mesmoNome(nome)===1 && !io.jaArquivado(nome) && io.nome(f)===nome &&
    io.ler(f)===bruto && !io.estado('EC-ENVIO:'+nome.slice(0,-5));
}
function ecMarcador_(pasta){
  const files=pasta.getFilesByName(EC.marcadorAtivo);
  if(!files.hasNext())return false;
  const f=files.next();
  return !files.hasNext() && JSON.parse(f.getBlob().getDataAsString('UTF-8')).ativo===true;
}
function ecAvisoSeguro_(p,id,op){
  if(p.getProperty(id)||op.quota()<1)return false;
  const attempt='TENTATIVA|'+op.now();
  p.setProperty(id,attempt);
  if(p.getProperty(id)!==attempt)return false;
  op.send();
  p.setProperty(id,'ENVIADO|'+op.now());
  return true;
}
function ecContratoTestes_(){
  const checks=[];
  function test(name,f){try{checks.push({name,ok:!!f()});}catch(_){checks.push({name,ok:false});}}
  function fails(f){try{f();return false;}catch(_){return true;}}
  const day='2026-12-17',url=ecUrlEdicao_(day),id='EC-'+day,html='Teste de igualdade de bytes. '+url;
  const m={id,url,html,tipo:'edicao_web'};
  const review={decision:'APPROVED',browser_commit:'b'.repeat(40),email_sha256:ecSha_(html)};
  function fixture(update={}){
    const meta={id,date:day,brand:'ENTRESSALA',status:'PUBLISHED',publicUrl:url,
      publishedVerifiedAt:'2026-01-01T16:00:00Z',publicationVerification:'VERIFIED_PRODUCTION_SMOKE',
      publicationEvidence:'https://github.com/luisedferrari-ctrl/primeira-fila-revista/actions/runs/123',...update.meta};
    const v={id,template_version:'entressala-editorial-template-v1',email_units:{a:1,b:1,c:1},review,...update.visual};
    const a={id,channel:'revista',review,...update.gate};
    const read=u=>{
      if(update.down)throw Error('OFFLINE');
      if(u===url+'email-preview.html')return {body:html,hash:ecSha_(update.stale?'outra':html)};
      if(u===url+'visual_gate.json')return {body:JSON.stringify(v)};
      if(u===url+'editorial_gate.json')return {body:JSON.stringify(a)};
      if(u===url+'dados/edicao-'+day+'.json')return {body:JSON.stringify(meta)};
      throw Error('DESTINO_INCORRETO');
    };
    if(update.readOnly)return read;
    return ecConferirEdicao_({...m,...update.mail},read);
  }
  test('origem e HTML exatos',()=>fixture());
  test('um byte do HTML diferente',()=>!fixture({mail:{html:html+' '}}));
  for (const [k,u] of Object.entries({outraData:{meta:{date:'2026-12-16'}},outroId:{meta:{id:'OUTRO'}},rascunho:{meta:{status:'DRAFT'}},
    semProva:{meta:{publicationEvidence:''}},semSmoke:{meta:{publicationVerification:''}},
    outraURL:{mail:{url:url+'x'}},substituicao:{stale:true},arteAusente:{visual:{email_units:{a:1,b:1}}},
    semRevisao:{gate:{review:null}},outraRevisao:{visual:{review:{...review,browser_commit:'c'.repeat(40)}}},rede:{down:true}}))
    test('bloquear '+k,()=>fails(()=>fixture(u)));
  test('URL trocada',()=>fails(()=>ecContrato_({...m,url:'https://example.org/'})));
  test('alerta ocupa ID semanal',()=>fails(()=>ecContrato_({...m,tipo:'alerta'})));
  test('alerta preservado',()=>!ecContrato_({...m,tipo:'alerta',id:id+'-A0900'}));
  test('sem PDF',()=>fails(()=>ecContrato_({...m,pdf:''})));
  test('data inexistente',()=>fails(()=>ecContrato_({...m,id:'EC-2027-02-30',url:ecUrlEdicao_('2027-02-30')})));
  const stable={nome:x=>x,mesmoNome:()=>1,jaArquivado:()=>false,ler:()=>html,estado:()=>''};
  const confirm=o=>ecFilaEstavel_({...stable,...o},id+'.json',id+'.json',html);
  test('fila intacta',()=>confirm({}));
  test('fila substituida',()=>!confirm({ler:()=>html+' '}));
  test('arquivo duplicado durante QA',()=>!confirm({mesmoNome:()=>2}));
  test('arquivamento concorrente',()=>!confirm({jaArquivado:()=>true}));
  test('reserva concorrente',()=>!confirm({estado:()=>'EM_ENVIO'}));
  let state='',calls=0;
  const p={getProperty:()=>state,setProperty:(_,v)=>{state=v;}};
  const op={quota:()=>1,send:()=>{calls++;},now:()=>'t'};
  test('sem cota nao marca alerta',()=>!ecAvisoSeguro_(p,'k',{...op,quota:()=>0})&&!state&&!calls);
  test('alerta unico apos recuperar cota',()=>ecAvisoSeguro_(p,'k',op)&&!ecAvisoSeguro_(p,'k',op)&&calls===1);
  function pipeline(opt={}) {
    const msg={...m,assunto:'ENTRESSALA | Teste isolado de entrega',texto:'x'.repeat(90)+url,html:html+'y'.repeat(90)};
    const read=fixture({readOnly:true});
    let sent=0,q=0,stored='',arch=0;
    const io={nome:()=>id+'.json',id:()=>'fixture',ler:()=>JSON.stringify(msg),mesmoNome:()=>1,jaArquivado:()=>false,
      pagina:()=>({http:200,html:'ENTRESSALA'}),lerProva:u=>{
        if(opt.down)throw Error('offline');
        const r=read(u);
        if(u.endsWith('email-preview.html'))return {body:msg.html,hash:ecSha_(msg.html)};
        if(u.endsWith('visual_gate.json')) {
          const v=JSON.parse(r.body);
          v.review.email_sha256=ecSha_(msg.html);
          return {body:JSON.stringify(v)};
        }
        return r;
      },
      estado:()=>stored,gravar:(k,v)=>{stored=v;},cota:()=>4,agora:()=>'TEST',
      enviar:o=>{if(!stored.startsWith('EM_ENVIO|')||o.htmlBody!==msg.html)throw Error('unexpected');sent++;},
      quarentena:()=>{q++;},erro:()=>{},log:()=>{},arquivar:()=>{arch++;}};
    if(opt.mismatch) io.ler=()=>JSON.stringify({...msg,html:msg.html+'x'});
    const result={tentativas:0,enviados:0,quarentenas:0,arquivados:0,bloqueados:0,pendentes:0,errosOperacionais:0};
    const invoke=()=>ecProcessarManifesto_({},id+'.json',io,result);
    invoke();
    if(!opt.mismatch){opt.down=false;invoke();}
    return {sent,q,arch,stored,result};
  }
  test('fluxo integrado reserva e uma entrega',()=>{const x=pipeline();return x.sent===1&&x.stored.startsWith('ENVIADO|')&&x.arch>=1;});
  test('fluxo integrado reteve HTML alterado',()=>{const x=pipeline({mismatch:true});return !x.sent&&!x.stored&&x.q===1;});
  test('fluxo integrado falha anterior a reserva e retoma',()=>{const x=pipeline({down:true});return x.sent===1&&x.result.pendentes===1;});
  return checks;
}
