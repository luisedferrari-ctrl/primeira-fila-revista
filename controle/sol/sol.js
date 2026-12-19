/* ENTRESSALA | Segunda ao Sol. Formatação pura. Sem rede ou envio. */
function sol(input) {
  const {day, issue, prior, confirmed, sent, reserved, clock} = input
  const stop = reason => ({send:false,reason})
  const iso = s => /^20\d\d-\d\d-\d\d$/.test(s) && isFinite(Date.parse(s)) && new Date(s).toISOString().slice(0,10)===s
  if(!iso(day)||day<'2026-12-21'||day>'2027-03-15'||new Date(day).getUTCDay()!==1)return stop('Fora da temporada ou da segunda')
  if(!/^09:[0-5]\d$/.test(clock))return stop('Fora da janela das 9h BRT')
  const key='SOL-'+day
  if(sent!==false||reserved!==false)return stop('Conciliar envio ou reserva')
  const src=issue?.base?.match(/^https:\/\/primeira-fila-revista\.pages\.dev\/edicoes\/(20\d\d-\d\d-\d\d)\/#verao$/)
  if(issue?.date!==day||!src||!iso(src[1])||src[1]>=day||prior?.date!==src[1]||prior?.status!=='PUBLISHED'||prior?.publicationVerification!=='VERIFIED_PRODUCTION_SMOKE'||prior.id!=='EC-'+src[1])return stop('Origem não confirmada')
  if(!Array.isArray(issue.items)||!issue.items.length||confirmed!==day)return stop('Revalidar hoje')
  const url=s=>typeof s==='string'&&/^https:\/\/[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\/[^\s"<>]*$/.test(s)
  const clean=s=>typeof s==='string'&&s.trim()&&!/\b(?:pendente|a confirmar|não informado|a divulgar|esgotado|cancelado)\b/i.test(s)
  const seen=new Set()
  const text=s=>s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;')
  const date=s=>s.split('-').reverse().join('/')
  const link=(u,v)=>'<a style="color:#005d61;font:700 14px Arial" href="'+text(u)+'">'+v+' ↗</a>'
  let body='',plain='ENTRESSALA. Verão\nSegunda ao Sol · '+date(day)+'\n'
  for(const a of issue.items){
    if(!iso(a.date)||a.date<day||a.end&&(!iso(a.end)||a.end<a.date)||!url(a.url)||!['title','label','venue','time','price','copy'].every(k=>clean(a[k]))||!/(grátis|gratuit[ao]|R\$\s*\d)/i.test(a.price))return stop('Serviço incompleto ou vencido')
    if(a.extra&&!url(a.extra)||a.photo&&(!url(a.photo)||!url(a.origin)||!clean(a.caption)))return stop('Origem inválida')
    if(seen.has(a.url)||seen.has(a.photo))return stop('Duplicidade')
    seen.add(a.url)
    if(a.photo)seen.add(a.photo)
    const when=date(a.date)+(a.end?' a '+date(a.end):'')+' · '+a.time
    const fig=a.photo?'<img src="'+text(a.photo)+'" width="600" style="display:block;width:100%;height:auto" alt="'+text(a.title)+'"><div style="padding:6px 20px 0;font:11px Arial"><a style="color:#395962" href="'+text(a.origin)+'">'+text(a.caption)+'</a></div>':''
    body+='<tr><td style="border-top:5px solid #16b5aa;background:#fffaf0">'+fig+'<div style="padding:20px 22px 24px"><strong style="font:700 12px Arial;letter-spacing:1px;color:#00645f">'+text(a.label)+'</strong><h2 style="font:italic bold 30px/1.08 Georgia;margin:9px 0;color:#073957">'+text(a.title)+'</h2><p style="font:17px/1.46 Georgia;margin:12px 0">'+text(a.copy)+'</p><div style="font:15px/1.48 Arial;border-left:4px solid #ec9642;padding:10px 12px;background:#f7edd7;margin-bottom:14px"><b>'+text(when)+'</b><br>'+text(a.venue)+'<br>'+text(a.price)+'</div>'+link(a.url,'Consultar na fonte')+(a.extra?' &nbsp; '+link(a.extra,'Programação'):'')+'</div></td></tr>'
    plain+='\n'+a.title+'\n'+when+' · '+a.venue+' · '+a.price+'\n'+a.copy+'\n'+a.url+'\n'+(a.extra?a.extra+'\n':'')
  }
  const subject='ENTRESSALA | Segunda ao Sol · '+date(day)
  const html='<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+subject+'</title></head><body style="margin:0;background:#e4efec;color:#12384b"><table role="presentation" width="100%" cellspacing="0" cellpadding="0"><tr><td align="center"><table width="100%" role="presentation" cellspacing="0" cellpadding="0" style="max-width:600px;text-align:left;overflow-wrap:anywhere"><tr><td style="background:#073957;padding:24px 22px;color:#fff8e9;border-top:6px solid #ffbb67"><b style="font:bold 20px Georgia">ENTRESSALA. Verão</b><h1 style="font:italic bold 42px/1 Georgia;margin:20px 0 8px;color:#ffce90">Segunda ao Sol</h1><span style="font:700 12px Arial">LITORAL NORTE GAÚCHO &nbsp; / &nbsp; '+date(day)+'</span><p style="font:17px/1.45 Georgia;margin-bottom:0">'+text(issue.intro||'')+'</p></td></tr>'+body+'<tr><td style="background:#00645f;padding:22px;color:white;font:14px/1.6 Arial"><a href="'+text(issue.base)+'" style="color:white;font-weight:bold">Ler o caderno de Verão e o guia gastronômico ↗</a><br>Na quinta, a revista completa. Confira disponibilidade e valores antes de sair.</td></tr></table></td></tr></table></body></html>'
  return {key,subject,html,plain:plain+'\n'+issue.base,send:true}
}
if(typeof module!=='undefined')module.exports=sol
