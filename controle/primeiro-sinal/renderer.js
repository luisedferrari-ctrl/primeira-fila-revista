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
