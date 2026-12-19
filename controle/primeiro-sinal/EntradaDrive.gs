/**
 * COR22.2 | Primeiro Sinal, entrada Google Docs no distribuidor privado.
 * Conservar PrimeiroSinal.gs e todos os controles, validações e estados.
 * No adaptador real usar ler: f => ecTextoManifesto_(f).
 * Em vigiarEntrega, usar JSON.parse(ecTextoManifesto_(file)) nos manifestos.
 * Manter a leitura original de anexos e do marcador de ativação.
 * A produtora cria um Docs em preparação privada, insere somente JSON
 * compacto, relê, valida o conteúdo e repete a deduplicação. Somente
 * então move e renomeia o mesmo ID para EC-AAAA-MM-DD-AHHMM.json
 * na entrada em um único update de metadados. Nunca cria cópia.
 * Se a resposta se perder, conciliar pelo ID nas pastas e no Gmail.
 * Exportar novamente a cada leitura preserva a comparação antes da reserva.
 * Erro de exportação mantém o arquivo pendente. Não registrar corpo
 * da resposta, opções HTTP ou autorização. O formato binário segue igual.
 * Reversão: suspender o ingresso nativo, reconciliar Docs pendentes
 * e restaurar juntos os dois prompts e o leitor anterior. Não limpar estados.
 */
// COR22.2. O documento só entra pronto, movido e renomeado para o mesmo ID.json.
function ecTextoManifesto_(f) {
  if (f.getMimeType() !== 'application/vnd.google-apps.document') return f.getBlob().getDataAsString('UTF-8');
  const id=f.getId();
  if(!/^[A-Za-z0-9_-]{10,200}$/.test(id)) throw Error('DOC_ID');
  const r=UrlFetchApp.fetch('https://www.googleapis.com/drive/v3/files/'+id+'/export?mimeType=text%2Fplain',{
    method:'get', followRedirects:false, muteHttpExceptions:true,
    headers:{Authorization:'Bearer '+ScriptApp.getOAuthToken()}
  });
  if(r.getResponseCode()!==200) throw Error('DOC_EXPORT_'+r.getResponseCode());
  const txt=r.getContentText('UTF-8').replace(/^\uFEFF/,'');
  if(!txt.trim()) throw Error('DOC_VAZIO');
  return txt;
}
