// COR18 - independent, read-only nightly check. No send, retry of writes or repair.
function cor18Issues_(day, props, triggers, feed) {
  const issues = [];
  if (props.getProperty(E_V3.ENABLED) !== 'true') issues.push('ROTINA_DESATIVADA');
  if (triggers.filter(t=>t.getHandlerFunction()===E_V3.HANDLER).length !== 1) issues.push('GATILHO_PUBLICADOR');
  if (triggers.filter(t=>t.getHandlerFunction()==='entressalaCor18Vigiar').length !== 1) issues.push('GATILHO_COR18');
  if (!props.getProperty('BUFFER_API_KEY')) issues.push('CONEXAO_NAO_CONFIGURADA');
  if (!feed || feed.brand !== 'ENTRESSALA' || feed.channel !== '@entressala_' || !Array.isArray(feed.posts))
    return issues.concat('FILA_INDISPONIVEL');
  const posts = feed.posts.filter(p=>p && p.publish_local_date===day && p.kind!=='lancamento' && p.id!==E_V3.SECOND);
  if (posts.length !== 1) return issues.concat(posts.length ? 'DUPLICIDADE' : 'SEM_FILA_PUBLICAVEL');
  const p = posts[0];
  if (!p.id || p.approved!==true || p.eligibleForScheduling!==true || p.assetsReady!==true ||
      !p.editorial_qa || p.editorial_qa.status!=='APPROVED') issues.push('QA_PENDENTE');
  const reservation = props.getProperty('ENTRESSALA_V3_DIA_'+day) || '';
  if (!reservation.endsWith(' POST '+p.id)) issues.push('RESERVA_AUSENTE_OU_DIVERGENTE');
  const receipt = props.getProperty(E_V3.KEY_PREFIX+p.id) || '';
  const match = /^ID ([a-zA-Z0-9_-]+) STATUS (\S+) DUE /.exec(receipt);
  if (!match || /^(undefined|null)$/i.test(match[1])) issues.push('ENVIO_INDETERMINADO');
  else if (/^(error|failed|rejected|cancelled|canceled)$/i.test(match[2])) issues.push('BUFFER_ERRO');
  else if (!/^(sent|published)$/i.test(match[2])) issues.push('CONFIRMAR_BUFFER');
  return issues;
}

function cor18Audit_() {
  const day = eV3Hoje_();
  const date = new Date(day+'T12:00:00Z');
  if (day<'2026-12-13' && [0,6].includes(date.getUTCDay())) return {day:day, skipped:true, issues:[]};
  let feed;
  try { feed = eV3Feed_(); } catch (_) { feed = null; }
  const issues = cor18Issues_(day, eV3Props_(), ScriptApp.getProjectTriggers(), feed);
  if (date.getUTCDay()===5) {
    const d = new Date(date.getTime()-86400000).toISOString().slice(0,10);
    try {
      const url = 'https://raw.githubusercontent.com/luisedferrari-ctrl/primeira-fila-revista/main/edicoes/'+d+'/dados/edicao-'+d+'.json';
      const r = UrlFetchApp.fetch(url,{method:'get',muteHttpExceptions:true});
      if (r.getResponseCode()!==200) throw Error();
      const ed = JSON.parse(r.getContentText('UTF-8'));
      if (ed.id!=='EC-'+d || ed.date!==d || ed.status!=='PUBLISHED' ||
          ed.publicUrl!=='https://primeira-fila-revista.pages.dev/edicoes/'+d+'/') issues.push('REVISTA_SEM_MARCO_PUBLICADO');
    } catch (_) { issues.push('REVISTA_NAO_VERIFICADA'); }
  }
  // COR20: observador independente, somente leituras do Buffer. Sem criação ou reparo.
  try { cor20Observar_(day,feed,issues); }
  catch (e) { issues.push('PROVA_REMOTA_INDISPONIVEL'); }
  return {day:day,issues:issues};
}

function entressalaCor18Vigiar() {
  const result = cor18Audit_();
  Logger.log('COR18 '+JSON.stringify(result));
  if (result.issues.length) throw new Error('COR18 '+result.day+' '+result.issues.join(',')+' - verificar o registro original e o link no Buffer. Não recriar.');
}

function entressalaCor18Diagnostico() {
  const r = cor18Audit_();
  Logger.log('COR18 LEITURA '+JSON.stringify(r));
  return r;
}

function entressalaCor18Instalar() {
  const lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    const count = ()=>ScriptApp.getProjectTriggers().filter(t=>t.getHandlerFunction()==='entressalaCor18Vigiar').length;
    if (!count()) ScriptApp.newTrigger('entressalaCor18Vigiar').timeBased().atHour(20).nearMinute(45).everyDays(1).inTimezone('America/Sao_Paulo').create();
    if (count()!==1) throw new Error('COR18 verificar gatilhos');
    Logger.log('COR18 INSTALADO 1');
  } finally { lock.releaseLock(); }
}
