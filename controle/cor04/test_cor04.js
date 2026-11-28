// Tests using mocks; no Google services or Anthropic calls.
function c04FixtureTests_(){
  const date="2026-11-25",cfg={model:"fixture-model",version:"fixture-version",max_tokens:2600,max_uses:3};
  const p={data:date,lacunas:[{tema:"Musica",pergunta:"Pergunta 1",prioridade:"alta"},{tema:"Cinema",pergunta:"Pergunta 2",prioridade:"media"},{tema:"Esporte",pergunta:"Pergunta 3",prioridade:"media"}]};
  const row=id=>JSON.stringify({id,texto:"Resposta sintetica de teste.",fontes:["https://example.org/test"],concluida:true});
  const response=(s,stop="end_turn")=>({http:200,body:{stop_reason:stop,content:[{type:"server_tool_use"},{type:"text",text:s}],usage:{input_tokens:34551,output_tokens:2600,server_tool_use:{web_search_requests:3}}}});
  const all=["L01","L02","L03"].map(row).join("\n");
  const fixture=(input=p,answer=response(all),opt={})=>{
    const s={calls:0,saves:0,locked:false,reserved:!!opt.reserved,exists:!!opt.exists,audits:[]};
    const io={runId:()=>"fixture-run",now:()=>date+"T23:00:00Z",lock:()=>opt.busy?false:(s.locked=true),unlock:()=>s.locked=false,exists:()=>s.exists,read:()=>{if(opt.duplicateInput)throw Error("fixture");return input},configOk:()=>!opt.noKey,reserve:()=>s.reserved?false:(s.reserved=true),audit:(a,stage)=>{if(opt.auditFail&&stage==="RESERVADA")throw Error("audit-fail");s.audits.push({a,stage})},request:r=>{s.calls++;s.payload=r;if(opt.transport)throw Error("fixture");return answer},save:(d,r)=>{if(opt.saveFail)throw Error("fixture");s.saves++;s.report=r;s.exists=true}};
    return {s,io,run:(d=date)=>c04Run_(d,cfg,io)};
  };
  const checks=[];function test(n,f){try{checks.push({name:n,ok:!!f()})}catch(e){checks.push({name:n,ok:false})}}
  test("3 lacunas, 1 chamada, 3 buscas, relatorio completo",()=>{const x=fixture();const r=x.run();return r.status==="COMPLETA_ESTRUTURAL"&&x.s.report.perguntas.length===3&&x.s.payload.messages[0].content.includes("Pergunta 3")&&x.s.calls===1&&x.s.payload.max_tokens===2600&&x.s.payload.tools[0].max_uses===3});
  test("1 lacuna",()=>{const x=fixture({...p,lacunas:p.lacunas.slice(0,1)},response(row("L01")));return x.run().status==="COMPLETA_ESTRUTURAL"&&x.s.calls===1});
  test("0 lacunas, sem API",()=>{const x=fixture({...p,lacunas:[]});return x.run().status==="DISPENSADO"&&!x.s.calls&&!x.s.saves});
  test("sem pre-pauta",()=>{const x=fixture(null);return x.run().status==="SEM_PREPAUTA"&&!x.s.calls});
  test("4 lacunas, rejeitar sem omitir",()=>{const x=fixture({...p,lacunas:[...p.lacunas,p.lacunas[0]]});return x.run().status==="PREPAUTA_INVALIDA"&&!x.s.calls});
  test("pergunta vazia invalida",()=>{const x=fixture({...p,lacunas:[{tema:"x",pergunta:""}]});return x.run().status==="PREPAUTA_INVALIDA"&&!x.s.calls});
  test("data da entrada divergente",()=>{const x=fixture({...p,data:"2026-11-18"});return x.run().status==="PREPAUTA_INVALIDA"&&!x.s.calls});
  test("entrada duplicada",()=>{const x=fixture(p,response(all),{duplicateInput:true});return x.run().status==="PREPAUTA_ILEGIVEL_OU_DUPLICADA"&&!x.s.calls});
  test("fora de quarta",()=>{const x=fixture();return x.run("2026-11-28").status==="FORA_DA_QUARTA"&&!x.s.calls});
  test("max_tokens preserva as 3 lacunas",()=>{const x=fixture(p,response(row("L01")+"\n{\"id\":\"L02\",","max_tokens"));const r=x.run();return r.status==="PARCIAL"&&x.s.report.status==="max_tokens"&&x.s.report.pesquisas.length===3&&r.diagnostico.ids_ausentes.length===2});
  test("max_tokens mesmo com 3 linhas nao aprova",()=>{const x=fixture(p,response(all,"max_tokens"));return x.run().status==="PARCIAL"});
  test("sem texto, erro registrado",()=>{const x=fixture(p,response(""));return x.run().status==="ERRO"&&x.s.report.pesquisas.length===3&&x.s.saves===1});
  test("HTTP 429 sem repetir",()=>{const x=fixture(p,{http:429});return x.run().status==="ERRO"&&x.s.report.diagnostico.http_status===429&&x.s.calls===1});
  test("HTTP 500 sem corpo bruto",()=>{const x=fixture(p,{http:500,body:{private:"DO_NOT_LOG"}});const r=x.run();return r.status==="ERRO"&&!JSON.stringify(x.s.audits).includes("DO_NOT_LOG")});
  test("transporte incerto sem retry",()=>{const x=fixture(p,null,{transport:true});return x.run().status==="ERRO"&&x.s.calls===1&&x.s.report.status==="transport_error"});
  test("relatorio existente",()=>{const x=fixture(p,response(all),{exists:true});return x.run().status==="RELATORIO_JA_EXISTE"&&!x.s.calls});
  test("tentativa reservada",()=>{const x=fixture(p,response(all),{reserved:true});return x.run().status==="TENTATIVA_JA_RESERVADA"&&!x.s.calls});
  test("lock concorrente",()=>{const x=fixture(p,response(all),{busy:true});return x.run().status==="LOCK_BUSY"&&!x.s.calls});
  test("falha na gravacao bloqueia segunda chamada",()=>{const x=fixture(p,response(all),{saveFail:true});return x.run().status==="FALHA_GRAVACAO_RESERVADA"&&x.run().status==="TENTATIVA_JA_RESERVADA"&&x.s.calls===1&&!x.s.locked});
  test("falha na auditoria antes da API bloqueia chamada",()=>{const x=fixture(p,response(all),{auditFail:true});try{x.run()}catch(e){return x.s.calls===0&&x.s.reserved&&!x.s.locked}return false});
  test("ausencia chave sem chamada",()=>{const x=fixture(p,response(all),{noKey:true});return x.run().status==="CREDENCIAL_OU_CONFIG_AUSENTE"&&!x.s.calls});
  test("ID duplicado invalida lacuna",()=>{const x=fixture(p,response(all+"\n"+row("L02")));return x.run().status==="PARCIAL"&&!x.s.report.pesquisas[1].concluida});
  test("fonte ausente impede conclusao",()=>{const bad=JSON.stringify({id:"L01",texto:"sem fonte",fontes:[],concluida:true});const x=fixture(p,response([bad,row("L02"),row("L03")].join("\n")));return x.run().status==="PARCIAL"&&!x.s.report.pesquisas[0].concluida});
  test("recibos privados nao incluem perguntas, resposta ou credencial",()=>{const x=fixture();x.run();const a=JSON.stringify(x.s.audits);return x.s.audits.length===2&&x.s.audits[0].stage==="RESERVADA"&&!a.includes("Pergunta 3")&&!a.includes("Resposta sintetica")&&!a.includes("x-api-key")});
  return checks;
}
const checks=c04FixtureTests_(); console.log(JSON.stringify(checks,null,2)); if(checks.some(x=>!x.ok))throw Error('COR04 tests failed');
