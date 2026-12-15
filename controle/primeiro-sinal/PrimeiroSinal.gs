// COR22 • Primeiro Sinal v1.0. Templates embedded at build time. No network or credentials.
function ecSinalAtivo_(m) {
  return !!m && m.tipo==='alerta' && (m.primeiro_sinal!==undefined ||
    typeof m.id==='string' && m.id.slice(3,13)>='2026-12-15');
}

function ecSinalData_(iso) {
  const t=new Date(iso+'T12:00:00Z');
  if (!Number.isFinite(+t)||t.toISOString().slice(0,10)!==iso) throw Error('COR22_DATA');
  return Number(iso.slice(-2))+' '+'jan fev mar abr mai jun jul ago set out nov dez'.split(' ')[t.getUTCMonth()]+' '+iso.slice(0,4);
}

function ecSinalMontar_(m) {
  if (!ecSinalAtivo_(m)) return m;
  if (!/^EC-\d{4}-\d\d-\d\d-A(?:[01]\d|2[0-3])[0-5]\d$/.test(m.id) ||
      m.pdf!==undefined || m.url!==undefined) throw Error('COR22_ID_OU_ANEXO');
  const day=m.id.slice(3,13);
  const d=m.primeiro_sinal;
  const isObj=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
  if (!isObj(d)) throw Error('COR22_DADOS_AUSENTES');
  const check=(obj,key,limit)=>{
    const value=obj[key];
    if(typeof value!=='string'||!value.trim()||value.length>limit||
       /[\x00-\x1f\x7f\u2028\u2029\u202a-\u202e]|\{\{|\}\}/.test(value)) throw Error('COR22_CAMPO_'+key);
    return value.trim();
  };
  const fields={assunto:142,resumo:240,editoria:40,cidade:80,atracao:140,chamada:150,contexto:900,
                cta:70,url:1800,dia:2,mes_ano:8,local:160,servico:240};
  const data={emissao:ecSinalData_(day)};
  for(const key of Object.keys(fields)) data[key]=check(d,key,fields[key]);
  if (d.emissao!=null && d.emissao!==data.emissao) throw Error('COR22_EMISSAO');
  if (/^ENTRESSALA\b|^Primeiro Sinal\b/i.test(data.assunto)) throw Error('COR22_PREFIXO');
  if(!/^https:\/\/(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,63}(?=\/|$|\?|#)/i.test(data.url)
      || /[\s<>"'\\]|%0[ad]/i.test(data.url) || /^https:\/\/[^/]+\.(?:local|internal|localhost)\b/i.test(data.url))
    throw Error('COR22_LINK');
  const months='JAN FEV MAR ABR MAI JUN JUL AGO SET OUT NOV DEZ'.split(' ');
  const month=months.indexOf(data.mes_ano.slice(0,3).toUpperCase())+1;
  if(!/^\d{1,2}$/.test(data.dia)||!month||!/^\w{3} 20\d\d$/.test(data.mes_ano)) throw Error('COR22_EVENTO');
  const event=data.mes_ano.slice(-4)+'-'+String(month).padStart(2,'0')+'-'+data.dia.padStart(2,'0');
  ecSinalData_(event);
  if(event<day) throw Error('COR22_EVENTO_VENCIDO');
  data.mes_ano=data.mes_ano.toUpperCase();
  if(d.aberturas!=null){
    const a=d.aberturas;
    if(!isObj(a)||!Array.isArray(a.etapas)||!a.etapas.length||a.etapas.length>8) throw Error('COR22_ETAPAS');
    data.titulo_etapas=check(a,'titulo_etapas',65);
    data.etapas=a.etapas.map(x=>{
      if(!isObj(x)) throw Error('COR22_ETAPA');
      return {data:check(x,'data',18),hora:check(x,'hora',16),etapa:check(x,'etapa',130)};
    });
  }
  const templates=ecSinalModelos_();
  function render(template, html){
    const escape=v=>html?v.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')
      .replace(/"/g,'&quot;').replace(/'/g,'&#39;'):v;
    const fill=(src,values)=>src.replace(/\{\{(\w+)\}\}/g,(_,key)=>{
      if(typeof values[key]!=='string') throw Error('COR22_VARIAVEL');
      return escape(values[key]);
    });
    const body=template.replace(/\{\{#aberturas\}\}([\s\S]*?)\{\{\/aberturas\}\}/g,(_,block)=>
      !data.etapas?'':block.replace(/\{\{#etapas\}\}([\s\S]*?)\{\{\/etapas\}\}/g,
      (tag,row)=>data.etapas.map(x=>fill(row,x)).join('')));
    const out=fill(body,data).trim();
    if (/\{\{/.test(out)) throw Error('COR22_MODELO');
    return html?out:out.replace(/\n{3,}/g,'\n\n');
  }
  const assunto=render(templates.subject,false),texto=render(templates.text,false),html=render(templates.html,true);
  if(assunto.length>180 || texto.length<80 || html.length>60000) throw Error('COR22_TAMANHO');
  return Object.assign({},m,{assunto,texto,html});
}

// Called after the original ID checks, before reservation. Completed deliveries still archive.
function ecSinalConferir_(io,f,nome,bruto,dados,resumo) {
  if (!ecSinalAtivo_(dados)) return true;
  if(!io.ativo() || !ecFilaEstavel_(io,f,nome,bruto)){
    resumo.bloqueados++;io.log('COR22_FILA_OU_MARCADOR '+dados.id);return false;
  }
  const day=dados.id.slice(3,13), now=Date.parse(io.agora());
  const start=Date.parse(day+'T00:00:00-03:00');
  const cutoff=dados.valido_ate;
  const limit=cutoff==null?start+86400000:Date.parse(cutoff);
  if(!Number.isFinite(now)||!Number.isFinite(limit)||now<start||now>=start+86400000||
      (cutoff!=null && (typeof cutoff!=='string'||!/^\d{4}-\d\d-\d\dT(?:[01]\d|2[0-3]):[0-5]\d(?::[0-5]\d)?-03:00$/.test(cutoff)||
      cutoff.slice(0,10)!==day))||now>=limit){
    ecQuarentena_(f,nome,io,resumo,'COR22_FORA_DO_PRAZO');return false;
  }
  io.log('COR22_VALIDADO '+dados.id+' SHA256 '+ecSha_(dados.html));
  return true;
}

function ecSinalModelos_(){return {"subject":"ENTRESSALA | Primeiro Sinal — {{assunto}}\n","text":"ENTRESSALA | Primeiro Sinal\n{{editoria}} · {{cidade}} · {{emissao}}\n\n{{atracao}}\n{{chamada}}\n\n{{contexto}}\n\n{{cta}}\n{{url}}\n{{#aberturas}}\n{{titulo_etapas}}\n{{#etapas}}\n{{data}} · {{hora}} — {{etapa}}\n{{/etapas}}\n{{/aberturas}}\n{{dia}} {{mes_ano}} · {{local}}\n{{servico}}\n\nENTRESSALA · Primeiro Sinal\n","html":"<!doctype html><html lang=\"pt-BR\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><meta name=\"x-apple-disable-message-reformatting\"><title>ENTRESSALA | Primeiro Sinal — {{assunto}}</title><style>body{margin:0;padding:0;-webkit-text-size-adjust:100%}table{border-spacing:0}a:focus-visible{outline:3px solid #cd871f;outline-offset:3px}@media only screen and (max-width:620px){.margem{padding:0!important}.cab{padding:25px 0 21px 6%!important}.tit{font-size:38px!important;letter-spacing:-1.8px!important}.marca{width:30%!important;padding:0 6% 0 0!important}.arco{padding:4px 4px 0!important}.luz{padding:26px 0 19px!important}.luz div{width:17px!important;height:17px!important}.lateral{padding-left:6%!important;padding-right:6%!important}.nome{font-size:39px!important;letter-spacing:-1.6px!important}.aviso{font-size:27px!important}.intro{padding-top:28px!important}.botao{display:block!important}.stub{padding-left:15px!important}.dia{font-size:42px!important}}@media only screen and (max-width:374px){.tit{font-size:33px!important;letter-spacing:-1.5px!important}.nome{font-size:34px!important}.aviso{font-size:24px!important}.arco{padding:3px 3px 0!important}.marca{width:30%!important}.stub{padding-left:11px!important}.metadados{letter-spacing:1px!important;font-size:10px!important}}</style></head><body bgcolor=\"#ede9df\" style=\"background:#ede9df;color:#073e2d;margin:0;padding:0\"><div style=\"display:none;max-height:0;overflow:hidden;opacity:0;mso-hide:all\">{{resumo}}</div><table role=\"presentation\" width=\"100%\" cellpadding=\"0\" cellspacing=\"0\" border=\"0\" bgcolor=\"#ede9df\"><tr><td align=\"center\" class=\"margem\" style=\"padding:32px 0\"><!--[if mso]><table width=\"600\" role=\"presentation\" align=\"center\"><tr><td><![endif]--><table role=\"presentation\" width=\"100%\" cellpadding=\"0\" cellspacing=\"0\" border=\"0\" bgcolor=\"#fff9ed\" style=\"max-width:600px;background:#fff9ed;text-align:left\"><tr><td><table role=\"presentation\" width=\"100%\" cellpadding=\"0\" cellspacing=\"0\" border=\"0\" bgcolor=\"#073e2d\" style=\"table-layout:fixed;background:#073e2d;border-bottom:3px solid #efbd5c\"><tr><td class=\"cab\" valign=\"bottom\" style=\"padding:32px 0 27px 6.66%;color:#fff4d8;font-family:Georgia,'Times New Roman',serif\"><div style=\"font-size:19px;line-height:24px;letter-spacing:-1.1px;font-weight:bold\">ENTRESSALA<span style=\"color:#efbd5c\">.</span></div><div class=\"tit\" style=\"font-size:56px;line-height:1.08;letter-spacing:-2.55px;padding-top:5px\">Primeiro <i style=\"color:#efbd5c\">Sinal</i></div></td><td class=\"marca\" width=\"29%\" valign=\"bottom\" aria-hidden=\"true\" style=\"width:29%;padding:0 6.66% 0 0\"><div class=\"arco\" style=\"border:1px solid #87764a;border-bottom:0;border-radius:160px 160px 0 0;padding:7px 6% 0\"><div class=\"arco\" style=\"border:1px solid #a48a50;border-bottom:0;border-radius:160px 160px 0 0;padding:7px 6% 0\"><div class=\"arco\" style=\"border:1px solid #c59c54;border-bottom:0;border-radius:160px 160px 0 0;padding:7px 6% 0\"><div class=\"arco\" style=\"border:1px solid #eab95d;border-bottom:0;border-radius:160px 160px 0 0;padding:7px 6% 0\"><div class=\"arco\" style=\"border:1px solid #f7cd7e;border-bottom:0;border-radius:160px 160px 0 0;padding:7px 6% 0\"><div class=\"luz\" style=\"padding:30px 0 24px;text-align:center;font-size:0;line-height:0\"><div style=\"display:inline-block;width:24px;height:24px;border-radius:50%;background:#efbd5c;font-size:1px;line-height:1px\">&nbsp;</div></div></div></div></div></div></div></td></tr></table></td></tr><tr><td class=\"lateral intro\" style=\"padding:36px 40px 0\"><table role=\"presentation\" width=\"100%\" cellpadding=\"0\" cellspacing=\"0\" border=\"0\"><tr><td class=\"metadados\" style=\"font:700 11px/16px Arial,Helvetica,sans-serif;letter-spacing:1.7px;text-transform:uppercase;color:#a52b1d\">{{editoria}} &nbsp;/&nbsp; {{cidade}}</td><td align=\"right\" class=\"metadados\" style=\"color:#56665d;font:700 11px/16px Arial,Helvetica,sans-serif;letter-spacing:1.7px;text-transform:uppercase\">{{emissao}}</td></tr></table><h1 class=\"nome\" style=\"overflow-wrap:anywhere;margin:19px 0 4px;font:normal 56px/1.06 Georgia,'Times New Roman',serif;letter-spacing:-2.35px;color:#073e2d\">{{atracao}}</h1><p class=\"aviso\" style=\"margin:0;color:#a52b1d;font:italic 33px/1.16 Georgia,'Times New Roman',serif;letter-spacing:-.85px\">{{chamada}}</p><p style=\"margin:18px 0 20px;color:#293f36;font:17px/1.48 Arial,Helvetica,sans-serif\">{{contexto}}</p><a class=\"botao\" style=\"display:inline-block;text-decoration:none;color:#fffaf2;background:#a52b1d;border:1px solid #a52b1d;border-radius:4px;font:bold 16px/22px Arial,Helvetica,sans-serif;padding:14px 22px;text-align:center\" href=\"{{url}}\">{{cta}} &nbsp; &rarr;</a></td></tr>{{#aberturas}}<tr><td class=\"lateral\" style=\"padding:28px 40px 0\"><div style=\"padding:0 0 11px;font:700 11px/16px Arial,Helvetica,sans-serif;letter-spacing:1.7px;text-transform:uppercase;color:#073e2d\">{{titulo_etapas}}</div><table role=\"presentation\" width=\"100%\" cellpadding=\"0\" cellspacing=\"0\" border=\"0\">{{#etapas}}<tr><td valign=\"top\" style=\"padding:12px 12px 12px 0;border-top:1px solid #dcd6c4;color:#073e2d;font:700 14px/21px Arial,Helvetica,sans-serif;white-space:nowrap\">{{data}}&nbsp; · &nbsp;{{hora}}</td><td style=\"padding:12px 0;border-top:1px solid #dcd6c4;color:#263f36;font:15px/21px Arial,Helvetica,sans-serif\">{{etapa}}</td></tr>{{/etapas}}</table></td></tr>{{/aberturas}}<tr><td style=\"padding:16px 0 0\"><div aria-hidden=\"true\" style=\"font:0/0 Arial;border-top:1px dashed #b09d76\">&nbsp;</div></td></tr><tr><td class=\"lateral\" bgcolor=\"#f8efd9\" style=\"padding:21px 40px 22px;background:#f8efd9\"><table role=\"presentation\" width=\"100%\" cellpadding=\"0\" cellspacing=\"0\" border=\"0\"><tr><td valign=\"middle\" align=\"center\" style=\"padding-right:18px;width:64px;color:#a52b1d\"><div class=\"dia\" style=\"font:normal 46px/.98 Georgia,'Times New Roman',serif;letter-spacing:-2px\">{{dia}}</div><div style=\"white-space:nowrap;font:bold 11px/18px Arial,Helvetica,sans-serif;letter-spacing:1px\">{{mes_ano}}</div></td><td class=\"stub\" style=\"padding:0 0 0 22px;border-left:1px solid #cabb94;color:#073e2d\"><div style=\"font:bold 21px/1.16 Georgia,'Times New Roman',serif;letter-spacing:-.5px\">{{local}}</div><div style=\"margin-top:4px;font:15px/1.4 Arial,Helvetica,sans-serif\">{{servico}}</div></td></tr></table></td></tr><tr><td class=\"lateral\" style=\"background:#073e2d;color:#fff4d8;padding:13px 40px\"><table role=\"presentation\" width=\"100%\" cellpadding=\"0\" cellspacing=\"0\" border=\"0\"><tr><td style=\"font:bold 15px/20px Georgia,'Times New Roman',serif;letter-spacing:-.6px;color:#fff4d8\">ENTRESSALA<span style=\"color:#efbd5c\">.</span></td><td align=\"right\" style=\"font:italic 16px/20px Georgia,'Times New Roman',serif;color:#efbd5c\">Primeiro Sinal</td></tr></table></td></tr></table><!--[if mso]></td></tr></table><![endif]--></td></tr></table></body></html>\n"};}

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
