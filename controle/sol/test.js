const fs=require('fs'),assert=require('node:assert/strict'),sol=require('./sol')
const issue=require('./estreia.json'),prior=require('../../edicoes/2026-12-19/dados/edicao-2026-12-19.json')
const base={issue,prior,day:issue.date,clock:'09:00',confirmed:issue.date,reserved:false,sent:false}
const sample=sol(base)
assert.equal(sample.send,true)
assert.equal(sample.key,'SOL-2026-12-21')
assert.ok(sample.html.includes('id="verao"')||sample.html.includes('/2026-12-19/#verao'))
assert.equal((sample.html.match(/<img /g)||[]).length,3)
assert.ok(!sample.html.includes('20/12/2026'))
assert.ok(!sample.html.includes('@gmail.com'))
assert.equal(sol({...base,issue:{...issue,items:[issue.items[0]]}}).send,true)
for (const key of ['sent','reserved']) for(const value of [true,undefined,null]) assert.equal(sol({...base,[key]:value}).send,false)
for(const clock of ['08:59','10:00','21:00'])assert.equal(sol({...base,clock}).send,false)
for(const confirmed of ['2026-12-19',null])assert.equal(sol({...base,confirmed}).send,false)
for(const flag of [{status:'DRAFT'},{publicationVerification:null},{date:'2026-12-18'}])assert.equal(sol({...base,prior:{...prior,...flag}}).send,false)
const item=issue.items[0]
for(const patch of [{date:'2026-12-20'},{date:'2027-02-29'},{price:'a confirmar'},{price:''},{venue:''},{url:'javascript:bad'},{time:''},{origin:'http://bad'},{photo:'bad'}])assert.equal(sol({...base,issue:{...issue,items:[{...item,...patch}]}}).send,false)
for (const items of [[],[item,item],[item,{...issue.items[1],photo:item.photo,origin:item.origin,caption:item.caption}]])assert.equal(sol({...base,issue:{...issue,items}}).send,false)
let count=0
for(let d=Date.parse('2026-12-17');d<=Date.parse('2027-03-25');d+=86400000){
  const day=new Date(d).toISOString().slice(0,10)
  const eligible=new Date(d).getUTCDay()===1&&day>='2026-12-21'&&day<'2027-03-20'
  const r=sol({...base,day,confirmed:day,issue:{...issue,date:day,items:[{...item,date:day}]}})
  assert.equal(r.send,eligible,day)
  if(r.send)count++
}
assert.equal(count,13)
fs.writeFileSync('/tmp/sol-preview.html',sample.html)
console.log('SOL_OK',count,'segundas, zero envios, quinta intacta')
