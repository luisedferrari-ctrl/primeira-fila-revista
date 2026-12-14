// Pesquisa Claude | complemento COR04-v2.4, sem novas chamadas.
function c04CanonicalInput_(p,d) {
  if (!p || p.origem!=='ChatGPT' || p.data!==d || typeof p.pauta_resumo!=='string' ||
      !p.pauta_resumo.trim() || p.pauta_resumo.length>1800 || !Array.isArray(p.links_verificados) ||
      p.links_verificados.some(u=>!c04Source_(u)) || !Array.isArray(p.lacunas) ||
      p.lacunas.some(x=>!x || !['alta','media'].includes(x.prioridade) ||
        typeof x.pergunta!=='string' || !x.pergunta.trim() || !x.tema || typeof x.tema!=='string') ||
      new Set(p.lacunas.map(x=>x.pergunta.trim().toLowerCase().replace(/\s+/g,' '))).size!==p.lacunas.length)
    throw Error('PREPAUTA_INVALIDA');
  return p;
}
function c04Source_(u) {
  return typeof u==='string' && u.length<=2048 &&
    /^https:\/\/(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}(?::443)?(?:[/?#][^\s<>]*)?$/i.test(u)
    && !u.includes('@');
}
function c04Trace_(qs,resp,report,uid) {
  const body=resp && resp.http===200 && resp.body;
  const blocks=Array.isArray(body?.content)?body.content:[];
  const d=report.diagnostico;
  const calls=body?.usage?.server_tool_use?.web_search_requests;
  const sources=new Set();
  const clean=u=>u.split('#')[0].replace(/\/$/,'');
  blocks.forEach(b=>{
    if (b?.type==='web_search_tool_result' && Array.isArray(b.content)) {
      b.content.forEach(r=>{if (r?.type==='web_search_result' && c04Source_(r.url)) sources.add(clean(r.url));});
    }
    if (b?.type==='text' && Array.isArray(b.citations)) {
      b.citations.forEach(c=>{if(c?.type==='web_search_result_location' && c04Source_(c.url)) sources.add(clean(c.url));});
    }
  });
  report.run_id=uid;
  d.ids_sem_rastro=[];
  d.buscas_comprovadas=Number.isInteger(calls) && calls>0 && calls<=3 && sources.size>0;
  for (const item of report.pesquisas) {
    if (item.concluida && (!d.buscas_comprovadas ||
        !item.fontes.every(u=>c04Source_(u) && sources.has(clean(u))))) {
      item.concluida=false;
      d.ids_sem_rastro.push(item.id);
    }
  }
  d.lacunas_concluidas=report.pesquisas.filter(x=>x.concluida).length;
  if (report.completude==='COMPLETA_ESTRUTURAL' &&
      (!d.buscas_comprovadas || d.erros_busca || d.ids_sem_rastro.length || d.lacunas_concluidas!==qs.length)) {
    report.completude='PARCIAL';
    d.motivo=d.erros_busca?'ERRO_FERRAMENTA':!d.buscas_comprovadas?'BUSCA_NAO_COMPROVADA':'FONTE_SEM_RASTRO';
  }
  return report;
}
function c04WriteOnce_(folder,name,record) {
  if(folder.getFilesByName(name).hasNext()) throw Error('ARQUIVO_DUPLICADO');
  const json=JSON.stringify(record,null,2);
  const file=folder.createFile(Utilities.newBlob(json,'application/json',name));
  const entries=folder.getFilesByName(name);
  if (!entries.hasNext() || entries.next().getId()!==file.getId() || entries.hasNext() ||
      file.getBlob().getDataAsString('UTF-8')!==json) throw Error('RELEITURA_DIVERGENTE');
}
function c04ProofTests_() {
  const checks=[];
  function test(name,fn){try{checks.push({name,ok:!!fn()});}catch(_){checks.push({name,ok:false});}}
  const d='2026-12-16', base={origem:'ChatGPT',data:d,pauta_resumo:'Somente teste privado',links_verificados:[],lacunas:[]};
  const l={tema:'Teatro',pergunta:'Qual o horário?',prioridade:'alta'};
  const valid=p=>{try{return !!c04CanonicalInput_(p,d);}catch(_){return false;}};
  test('pre-pauta sem lacunas',()=>valid(base));
  test('pre-pauta com lacuna',()=>valid({...base,lacunas:[l]}));
  test('origem errada',()=>!valid({...base,origem:'outra'}));
  test('perguntas repetidas',()=>!valid({...base,lacunas:[l,l]}));
  test('resumo acima do limite',()=>!valid({...base,pauta_resumo:'x'.repeat(1801)}));
  test('links malformados',()=>!valid({...base,links_verificados:['http://example.org']}));
  const source='https://example.org/a';
  function proof(link=source,n=1,error=false) {
    const qs=[{id:'L01',...l}];
    const content=[{type:'web_search_tool_result',content:[{type:'web_search_result',url:source}]},
      {type:'text',text:JSON.stringify({id:'L01',fontes:[link],texto:'Teste',concluida:true})}];
    if(error)content.push({type:'web_search_tool_result',content:{type:'web_search_tool_result_error'}});
    const resp={http:200,body:{content,stop_reason:'end_turn',usage:{server_tool_use:{web_search_requests:n}}}};
    return c04Trace_(qs,resp,c04Report_(qs,resp,d,'TEST'),'TEST-ID');
  }
  test('fonte presente',()=>proof().completude==='COMPLETA_ESTRUTURAL');
  test('referencia ao run',()=>proof().run_id==='TEST-ID');
  test('sem chamada registrada',()=>proof(source,0).completude==='PARCIAL');
  test('mais de tres buscas',()=>proof(source,4).completude==='PARCIAL');
  test('erro parcial da ferramenta',()=>proof(source,1,true).completude==='PARCIAL');
  test('link sem evidencia',()=>proof('https://example.org/b').diagnostico.ids_sem_rastro[0]==='L01');
  test('nao apagar pista util',()=>proof('https://example.org/b').pesquisas[0].texto==='Teste');
  test('link com fragmento',()=>proof(source+'#agenda').completude==='COMPLETA_ESTRUTURAL');
  for(const mode of ['ok','changed','duplicated','existing']){
    test('gravacao '+mode,()=>{
      let s='',exists=mode==='existing';
      const f={getId:()=>'fixture',getBlob:()=>({getDataAsString:()=>mode==='changed'?'{}':s})};
      const folder={getFilesByName:()=>{let n=exists?(mode==='duplicated'?2:1):0;return {hasNext:()=>n>0,next:()=>{n--;return f;}};},
        createFile:b=>{exists=true;s=b.getDataAsString();return f;}};
      try { c04WriteOnce_(folder,'fixture.json',{ok:true}); return mode==='ok'; } catch(_){return mode!=='ok';}
    });
  }
  return checks;
}
