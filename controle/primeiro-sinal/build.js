'use strict';
const fs=require('node:fs'), path=require('node:path');
const read=f=>fs.readFileSync(path.join(__dirname,f),'utf8');
const templates={subject:read('Email/assunto.txt.mustache'),text:read('Email/modelo.txt.mustache'),html:read('Email/modelo.html.mustache')};
const result=read('renderer.js')+'\nfunction ecSinalModelos_(){return '+JSON.stringify(templates)+';}\n\n'+read('diagnostico.js');
const out=path.join(__dirname,'PrimeiroSinal.gs');
if(process.argv.includes('--check')) require('node:assert/strict').equal(read('PrimeiroSinal.gs'),result);
else fs.writeFileSync(out,result);
