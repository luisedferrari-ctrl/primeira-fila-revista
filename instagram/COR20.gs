// ENTRESSALA COR20. All times on the wire are UTC. Calendar boundaries use Sao Paulo.
const COR20 = {
  version:'3.3-COR20.3', key:'ENTRESSALA_COR20_',
  fields:'id channelId text status dueAt createdAt sentAt externalLink',
  jobs:[['entressalaCor20Recuperar',19,32],['entressalaCor20Conferir',19,53]]
};
function cor20Id_(v) { return typeof v==='string' && /^[A-Za-z0-9_-]{1,100}$/.test(v) && !/^(null|undefined)$/i.test(v); }
function cor20Date_(iso) {
  return iso && Number.isFinite(Date.parse(iso)) ? Utilities.formatDate(new Date(iso),E_V3.TZ,'yyyy-MM-dd') : '';
}
function cor20Now_() { return new Date().toISOString(); }
function cor20Minute_() { return Number(Utilities.formatDate(new Date(),E_V3.TZ,'HHmm')); }
function cor20Hash_(s) {
  return Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256,s,Utilities.Charset.UTF_8)
    .map(x=>('0'+(x&255).toString(16)).slice(-2)).join('');
}
function cor20Lock_(f) {
  const lock=LockService.getScriptLock();
  lock.waitLock(30000);
  try { return f(); } finally { lock.releaseLock(); }
}
// GET semantics over GraphQL POST. A mutation is never retried, even on HTTP 5xx.
function cor20Graph_(query,write) {
  if (!(write===true ? /^mutation EntressalaCreate / : /^query \{/).test(query)) throw Error('OPERACAO_INVALIDA');
  if (!eV3Props_().getProperty('BUFFER_API_KEY')) throw Error('BUFFER_CREDENCIAL_AUSENTE');
  for(let i=0;i<3;i++) {
    let r;
    try {
      r=UrlFetchApp.fetch(E_V3.BUFFER,{method:'post',contentType:'application/json',
        followRedirects:false,muteHttpExceptions:true,headers:{Authorization:'Bearer '+eV3Token_()},
        payload:JSON.stringify({query:query})});
    } catch (_) {
      if (write) throw Error('ENVIO_INDETERMINADO');
      if (i===2) throw Error('BUFFER_REDE');
      Utilities.sleep(1000*(i+1)); continue;
    }
    const code=r.getResponseCode();
    if (code===401 || code===403) throw Error('BUFFER_AUTENTICACAO');
    if (code!==200) {
      const h=r.getHeaders(), wait=h['Retry-After']||h['retry-after'];
      const ms=wait==null ? 1000*(i+1) : /^\d+$/.test(wait) ? Number(wait)*1000 : Date.parse(wait)-Date.now();
      if (!write && i<2 && [408,429,500,502,503,504].includes(code) && ms>=0 && ms<=4000) {
        Utilities.sleep(Math.max(ms,1000)); continue;
      }
      throw Error((write?'ENVIO_INDETERMINADO_':'BUFFER_HTTP_')+code);
    }
    let j;
    try { j=JSON.parse(r.getContentText('UTF-8')); } catch (_) { throw Error('BUFFER_RESPOSTA_INVALIDA'); }
    if (!j || !j.data || (j.errors && j.errors.length)) throw Error(write?'ENVIO_INDETERMINADO':'BUFFER_GRAPHQL');
    return j.data;
  }
  throw Error('BUFFER_REDE');
}
function cor20Canal_() {
  const orgs=cor20Graph_('query {account{organizations{id}}}').account.organizations;
  for(const org of orgs) {
    const input='organizationId:'+JSON.stringify(org.id);
    const channel=cor20Graph_('query {channels(input:{'+input+'}){id name service timezone isQueuePaused}}')
      .channels.find(c=>c.id===E_V3.CHANNEL);
    if (!channel) continue;
    if (channel.name!=='entressala_' || channel.service!=='instagram' || channel.timezone!==E_V3.TZ)
      throw Error('BUFFER_CANAL_DIVERGENTE');
    return {input:input,paused:channel.isQueuePaused!==false};
  }
  throw Error('BUFFER_SEM_CANAL');
}
function cor20Rows_(day) {
  const c=cor20Canal_();
  // A startDate alone returned zero for a known sent post on 13 Dec. Always set both.
  // Cross-check against the channel with no date filter. This channel has prior deliveries.
  const midnight=Date.parse(day+'T00:00:00-03:00');
  const start=new Date(midnight-3*86400000).toISOString(), end=new Date(midnight+4*86400000).toISOString();
  const base=',filter:{channelIds:['+JSON.stringify(E_V3.CHANNEL)+']';
  const filter=base+',startDate:'+JSON.stringify(start)+',endDate:'+JSON.stringify(end)+'}';
  const channel=cor20Graph_('query {posts(input:{'+c.input+base+'}},first:50){edges{node{'+
    COR20.fields+'}}pageInfo{hasNextPage endCursor}}}').posts;
  if (!channel || !Array.isArray(channel.edges) || !channel.edges.length ||
      typeof channel.pageInfo?.hasNextPage!=='boolean') throw Error('BUFFER_HISTORICO_INDISPONIVEL');
  const rows=[],seen=new Set();
  let after='';
  for (let n=0;n<5;n++) {
    const r=cor20Graph_('query {posts(input:{'+c.input+filter+'},first:50'+after+'){edges{node{'+
      COR20.fields+'}}pageInfo{hasNextPage endCursor}}}').posts;
    if(!r || !Array.isArray(r.edges) || !r.pageInfo) throw Error('BUFFER_LISTA_INCOMPLETA');
    r.edges.forEach(e=>{
      const x=e.node;
      if (!x || !cor20Id_(x.id) || x.channelId!==E_V3.CHANNEL || typeof x.text!=='string' ||
          !x.status || !cor20Date_(x.createdAt) || seen.has(x.id)) throw Error('BUFFER_LISTA_INVALIDA');
      seen.add(x.id); rows.push(x);
    });
    if (r.pageInfo.hasNextPage===false) {
      for (const edge of channel.edges) {
        const x=edge.node;
        if (!x || !cor20Id_(x.id) || x.channelId!==E_V3.CHANNEL || typeof x.text!=='string' ||
            !x.status || !cor20Date_(x.createdAt)) throw Error('BUFFER_LISTA_INVALIDA');
        if (!seen.has(x.id)) { rows.push(x); seen.add(x.id); }
      }
      return {rows:rows,paused:c.paused};
    }
    if (r.pageInfo.hasNextPage!==true || !r.pageInfo.endCursor) break;
    after=',after:'+JSON.stringify(r.pageInfo.endCursor);
  }
  throw Error('BUFFER_LISTA_INCOMPLETA');
}
function cor20Caption_(p) {
  const text=eV3LegendaComCreditos_(p);
  if (!cor20Id_(p.id) || !p.editorial_qa || p.editorial_qa.caption_sha256!==cor20Hash_(text))
    throw Error('LEGENDA_DIVERGENTE');
  return text;
}
function cor20Match_(p) {
  const day=p.publish_local_date, caption=cor20Caption_(p), list=cor20Rows_(day);
  const same=list.rows.filter(x=>x.text===caption || x.text.includes(p.id));
  const other=list.rows.some(x=>!same.includes(x) &&
    [x.sentAt,x.dueAt,(!x.dueAt && !x.sentAt)?x.createdAt:null].some(t=>cor20Date_(t)===day));
  if (same.length>1 || other) throw Error('BUFFER_CONFLITO_DIA');
  if (!same.length && list.paused) throw Error('BUFFER_PAUSADO');
  return same[0]||null;
}
function cor20ById_(id) {
  if (!cor20Id_(id)) throw Error('BUFFER_ID_INVALIDO');
  const x=cor20Graph_('query {post(input:{id:'+JSON.stringify(id)+'}){'+COR20.fields+'}}').post;
  if (!x || x.id!==id) throw Error('BUFFER_ID_NAO_LOCALIZADO');
  return x;
}
function cor20Proof_(x,p) {
  const d=p.publish_local_date;
  if (!x || x.channelId!==E_V3.CHANNEL || !cor20Id_(x.id) || x.text!==cor20Caption_(p) || !x.status)
    throw Error('BUFFER_IDENTIDADE_DIVERGENTE');
  if (cor20Date_(x.dueAt||x.createdAt)!==d || (x.sentAt && cor20Date_(x.sentAt)!==d)) throw Error('BUFFER_DATA_DIVERGENTE');
  if (/^(error|failed|rejected|canceled|cancelled)$/i.test(x.status)) return 'REJECTED';
  if (x.status!=='sent') return 'PENDING';
  return x.sentAt && /^https:\/\/(?:www\.)?instagram\.com\/(?:entressala_\/)?(?:p|reel)\/[A-Za-z0-9_-]+\/?(?:\?[^#\s]*)?$/.test(x.externalLink||'')
    ? 'CONFIRMED' : 'UNVERIFIED';
}

function cor20Local_(p,pr) {
  const day=p.publish_local_date, key=COR20.key+day;
  const reserved=pr.getProperty('ENTRESSALA_V3_DIA_'+day)||'';
  const slot=pr.getProperty(E_V3.KEY_PREFIX+p.id)||'';
  const v=JSON.parse(pr.getProperty(key)||'null');
  const m=/^ID ([A-Za-z0-9_-]+) STATUS /.exec(slot);
  if ((reserved && !reserved.endsWith(' POST '+p.id)) ||
      (v && (v.day!==day || v.candidate!==p.id || v.caption!==p.editorial_qa.caption_sha256 ||
      (v.buffer && m && v.buffer!==m[1])))) throw Error('RESERVA_DIVERGENTE');
  return {reserved:reserved,slot:slot,v:v,id:(m && m[1])||(v && v.buffer)||null};
}
function cor20Save_(v,pr) {
  const key=COR20.key+v.day, data=JSON.stringify(v);
  pr.setProperty(key,data);
  if (pr.getProperty(key)!==data) throw Error('RECIBO_NAO_PERSISTIDO');
  Logger.log('COR20 '+data);
}
function cor20Base_(p,origin) {
  return {version:COR20.version,day:p.publish_local_date,candidate:p.id,
    caption:p.editorial_qa.caption_sha256,origin:origin,channel:E_V3.CHANNEL};
}
let cor20Origin_='SEM_ORIGEM';
function cor20Window_(day) {
  const m=cor20Minute_();
  return eV3Hoje_()===day && day>='2026-12-13' && m>=1845 && m<=2009;
}
// Inside the V3 script lock and after COR14/COR15. An existing post is adopted, never cloned.
function cor20Antes_(p,day,pr) {
  if (day!==p.publish_local_date || !cor20Window_(day) || !cor20Origin_.startsWith('CLOCK/'))
    throw Error('FORA_DA_JANELA');
  if (cor20Local_(p,pr).v) throw Error('RESERVA_COR20');
  const x=cor20Match_(p);
  if (x) return cor20Apply_(p,x,pr);
  const queue=cor20Candidate_(eV3Feed_(true),day);
  if (JSON.stringify(queue)!==JSON.stringify(p) || pr.getProperty(E_V3.ENABLED)!=='true' ||
      !cor20Window_(day)) throw Error('CANDIDATO_OU_ROTINA_MUDOU');
  const v=cor20Base_(p,cor20Origin_);
  v.state='ATTEMPT'; v.attempt=cor20Now_();
  cor20Save_(v,pr);
  return null;
}
function cor20Apply_(p,x,pr) {
  const day=p.publish_local_date, local=cor20Local_(p,pr), state=cor20Proof_(x,p);
  if (local.id && local.id!==x.id) throw Error('BUFFER_ID_DIVERGENTE');
  const v=local.v||cor20Base_(p,'PREEXISTENTE');
  if (v.state==='CONFIRMED' && (state!=='CONFIRMED' || x.externalLink.split('?')[0]!==v.permalink))
    throw Error('PROVA_DIVERGENTE');
  if (!v.attempt && local.reserved.startsWith('TENTATIVA ')) v.attempt=local.reserved.split(' ')[1];
  Object.assign(v,{state:state,buffer:x.id,status:x.status,due:x.dueAt||null,created:x.createdAt,
    sent:x.sentAt||null,checked:cor20Now_(),permalink:state==='CONFIRMED'?x.externalLink.split('?')[0]:null});
  if (!local.reserved) pr.setProperty('ENTRESSALA_V3_DIA_'+day,'RECONCILIADO '+v.checked+' POST '+p.id);
  pr.setProperty(E_V3.KEY_PREFIX+p.id,'ID '+x.id+' STATUS '+(state==='UNVERIFIED'?'unverified':x.status)+' DUE '+(x.dueAt||'sem-horario'));
  cor20Save_(v,pr);
  // Same private operational mailbox as V3. Make proof available to the existing Chat monitor.
  if (state==='CONFIRMED' && !v.mailed) {
    try {
      MailApp.sendEmail(E_V3.ALERT_EMAIL,'ENTRESSALA COR20 '+day+' CONFIRMED',
        'Recibo operacional do Instagram @entressala_. Horários em UTC.\n'+JSON.stringify(v)+'\n'+v.permalink);
    } catch (_) { throw Error('RECIBO_EMAIL_FALHOU'); }
    v.mailed=cor20Now_();
    cor20Save_(v,pr);
  }
  return v;
}
function cor20Candidate_(feed,d) {
  if (!feed || feed.brand!=='ENTRESSALA' || feed.channel!=='@entressala_' || !Array.isArray(feed.posts)) throw Error('FILA_INVALIDA');
  const a=feed.posts.filter(p=>p && p.kind!=='lancamento' && p.id!==E_V3.SECOND && p.publish_local_date===d);
  if (a.length!==1) throw Error(a.length?'DUPLICIDADE':'SEM_FILA_PUBLICAVEL');
  if (!cor20Id_(a[0].id)) throw Error('PAUTA_INVALIDA');
  return a[0];
}
function cor20Reconcile_(p) {
  return cor20Lock_(()=>{
    const pr=eV3Props_(), l=cor20Local_(p,pr);
    const x=l.id?cor20ById_(l.id):cor20Match_(p);
    if (!x) throw Error(l.v||l.slot||l.reserved?'ENVIO_INDETERMINADO':'SEM_REGISTRO');
    return cor20Apply_(p,x,pr);
  });
}
function cor20Schedule_(event,handler) {
  return !!(event && event.triggerUid && ScriptApp.getProjectTriggers().some(t=>
    t.getHandlerFunction()===handler && t.getEventType()===ScriptApp.EventType.CLOCK &&
    String(t.getUniqueId())===String(event.triggerUid)));
}
function cor20Issue_(err) {
  const s=String(err && err.message || '');
  if (/^[A-Z][A-Z_0-9]{2,70}$/.test(s)) return s;
  if (/^COR14:|Post não autorizado|Prazo factual|Verificação dos eventos|créditos|revisão/.test(s)) return 'QA_BLOQUEADO';
  if (/^COR15:|Manifesto|fila/.test(s)) return 'FILA_INDISPONIVEL';
  return 'VERIFICAR_EXECUCAO';
}
function cor20Fail_(day,p,err,last) {
  const code=cor20Issue_(err),id=p?p.id:'indisponível';
  let buffer='';
  try { if (p) buffer=cor20Local_(p,eV3Props_()).id||''; } catch (_) {}
  const info='COR20 '+day+' '+id+' '+code+' Buffer '+(buffer||'sem ID confirmado');
  Logger.log(info);
  if (last || /VERIFICAR_GATILHOS|AUTENTICACAO|CREDENCIAL|CONFLITO|REJECTED|RECUSADA|DIVERGENTE|PAUSADO|QA_BLOQUEADO|SEM_CANAL/.test(code)) {
    const advice=/GATILHO/.test(code)?'Verificar os quatro acionadores e o fuso do projeto. Reparar somente o acionador ausente.':
      /CREDENCIAL|AUTENTICACAO|CANAL|PAUSADO/.test(code)?'Conferir conexão e permissões do canal.':
      /PAUTA|FILA|QA_|CANDIDATO/.test(code)?'Conferir fila, QA e arquivos do candidato.':
      /EMAIL/.test(code)?'Verificar permissão e cota do MailApp.':
      'Conferir Enviados, Fila, falhas do registro original e o link do Instagram.';
    eV3Aviso_(day,info+'\n'+advice+' Não recriar. Usar entressalaCor20Reconciliar após verificar.\nhttps://publish.buffer.com/channels/'+E_V3.CHANNEL+'/schedule?tab=sent');
  }
  throw Error(info);
}
function cor20Run_(e,handler) {
  const d=eV3Hoje_(), pr=eV3Props_(), last=handler===COR20.jobs[1][0];
  if (pr.getProperty(E_V3.ENABLED)!=='true') return {state:'PAUSED'};
  if (!e || !e.triggerUid) return entressalaCor20Diagnostico();
  if (!cor20Schedule_(e,handler)) return cor20Fail_(d,null,Error('GATILHO_NAO_IDENTIFICADO'),true);
  cor20Origin_='CLOCK/'+handler;
  let p, degraded=false;
  try {
    // A live authenticated tick can repair missing siblings. Never unpause or delete a trigger.
    try {
      const jobs=cor20Triggers_();
      if (jobs.some(t=>t.n>1)) throw Error('GATILHO_DUPLICADO');
      if (jobs.some(t=>!t.n) && pr.getProperty(E_V3.ENABLED)==='true') entressalaCor20Instalar();
    } catch (_) { degraded=true; Logger.log('COR20 VERIFICAR_GATILHOS'); }
    p=cor20Candidate_(eV3Feed_(),d);
    const l=cor20Local_(p,pr);
    if (!l.v && !l.reserved && !l.slot && cor20Window_(d)) {
      if (p.approved!==true || p.eligibleForScheduling!==true || p.assetsReady!==true ||
          p.editorial_qa?.status!=='APPROVED') throw Error('QA_BLOQUEADO');
      try { eV3Ciclo_(d,p); }
      catch (err) {
        const updated=cor20Local_(p,pr);
        if (!updated.slot && !updated.reserved) throw err;
        // Ambiguous create. Read now, then at the next clock tick. Never replay the mutation.
        Logger.log('COR20 '+cor20Issue_(err));
        if (/AUTENTICACAO|MUTACAO_RECUSADA/.test(cor20Issue_(err))) throw err;
      }
    }
    let v=cor20Reconcile_(p);
    for (const ms of [3000,6000]) {
      if (v.state!=='PENDING' && v.state!=='UNVERIFIED') break;
      Utilities.sleep(ms);
      v=cor20Reconcile_(p);
    }
    if (v.state==='REJECTED' || (last && v.state!=='CONFIRMED')) throw Error(v.state);
    if (degraded || (last && cor20Triggers_().some(j=>j.n!==1))) throw Error('VERIFICAR_GATILHOS');
    return v;
  } catch (err) { return cor20Fail_(d,p,err,last); }
  finally { cor20Origin_='SEM_ORIGEM'; }
}
function entressalaCor20Recuperar(e) { return cor20Run_(e,COR20.jobs[0][0]); }
function entressalaCor20Conferir(e) { return cor20Run_(e,COR20.jobs[1][0]); }
// Pure recovery of an existing record, also outside publication hours. Never calls createPost.
function entressalaCor20Reconciliar() { return cor20Reconcile_(cor20Candidate_(eV3Feed_(),eV3Hoje_())); }

function cor20Jobs_() {
  return [[E_V3.HANDLER,19,0],...COR20.jobs,['entressalaCor18Vigiar',20,45]];
}
function cor20Triggers_() {
  const triggers=ScriptApp.getProjectTriggers();
  return cor20Jobs_().map(([name,h,m])=>({name:name,h:h,m:m,
    n:triggers.filter(t=>t.getHandlerFunction()===name && t.getEventType()===ScriptApp.EventType.CLOCK).length}));
}
function cor20Observar_(day,feed,issues) {
  if (cor20Triggers_().some(t=>t.n!==1)) issues.push('GATILHOS_COR20');
  if (!feed || !Array.isArray(feed.posts)) return;
  const p=cor20Candidate_(feed,day),local=cor20Local_(p,eV3Props_());
  // Query the channel independently, including conflicting records, even if V3 says sent.
  let x;
  try { x=cor20Match_(p); }
  catch (err) { issues.push('PROVA_REMOTA_INDISPONIVEL',cor20Issue_(err)); return; }
  if (!x) { issues.push('SEM_PROVA_BUFFER'); return; }
  const proof=cor20Proof_(x,p), v=local.v;
  Logger.log('COR20 OBSERVADOR '+JSON.stringify({day:day,candidate:p.id,buffer:x.id,state:proof,
    sent:x.sentAt,permalink:proof==='CONFIRMED'?x.externalLink.split('?')[0]:null}));
  if (proof!=='CONFIRMED') issues.push('BUFFER_'+proof);
  else if (local.id!==x.id || !v || v.buffer!==x.id || v.state!==proof || v.permalink!==x.externalLink.split('?')[0] ||
      v.sent!==x.sentAt) issues.push('PUBLICADO_RECIBO_DIVERGENTE');
  else if (!v.mailed) issues.push('RECIBO_EMAIL_AUSENTE');
}
function entressalaCor20Diagnostico() {
  const d=eV3Hoje_(),pr=eV3Props_(),p=cor20Candidate_(eV3Feed_(),d);
  const l=cor20Local_(p,pr), x=cor20Match_(p);
  const r={version:COR20.version,day:d,zone:Session.getScriptTimeZone(),enabled:pr.getProperty(E_V3.ENABLED)==='true',
    configured:!!pr.getProperty('BUFFER_API_KEY'),reserved:!!l.reserved,localId:l.id,localState:l.v?.state||null,
    id:p.id,remote:x?x.id:null,proof:x?cor20Proof_(x,p):'NO_MATCH',sent:x?.sentAt||null,
    link:x?.status==='sent'?x.externalLink:null};
  Logger.log('COR20 '+JSON.stringify(r));
  Logger.log('COR20 CLOCK '+JSON.stringify(cor20Triggers_()));
  return r;
}
function entressalaCor20Instalar() {
  return cor20Lock_(()=>{
    eV3Token_();
    if (Session.getScriptTimeZone()!==E_V3.TZ) throw Error('FUSO_INCORRETO');
    const a=cor20Triggers_();
    if (a.some(t=>t.n>1)) throw Error('GATILHO_DUPLICADO');
    a.filter(t=>!t.n).forEach(t=>ScriptApp.newTrigger(t.name).timeBased().atHour(t.h)
        .nearMinute(t.m).everyDays(1).inTimezone(E_V3.TZ).create());
    const actual=cor20Triggers_();
    Logger.log('COR20 CLOCK '+JSON.stringify(actual));
    if (actual.some(t=>t.n!==1)) throw Error('VERIFICAR_GATILHOS');
    return actual;
  });
}
