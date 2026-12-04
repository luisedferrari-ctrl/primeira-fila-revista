// Executes actual versioned Apps Script definitions with no host APIs.
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const ctx={};vm.createContext(ctx);
vm.runInContext(fs.readFileSync(__dirname+'/ENTRESSALA_Publicador_V3.gs','utf8'),ctx);
const base='https://primeira-fila-revista.pages.dev/edicoes/2026-12-03/';
const article={source_edition_id:'EC-2026-12-03',source_article_url:base+'materias/sinfonica-campinas/'};
const highlight={...article,source_item_kind:'highlight',source_item_id:'jota-quest',source_article_url:base+'#destaques'};
const checks=[
 [article,true], [highlight,true], [{...highlight,source_article_url:base+'#destaque-jota-quest'},true],
 [{...highlight,source_item_id:undefined},false],[{...highlight,source_article_url:base+'#agenda'},false],
 [{...highlight,source_article_url:'https://example.org/#destaques'},false],
 [{...highlight,source_edition_id:'EC-2026-11-26'},false],
 [{...highlight,source_article_url:base+'#destaque-other'},false],
 [{...article,source_article_url:base+'materias/../'},false],
 [{...article,source_item_id:'different'},false],
 [{...highlight,source_item_kind:'article'},false],
 [{...article,source_article_url:base},false],
];
for(const [p,expected] of checks) assert.strictEqual(ctx.eV3ValidarOrigemEditorial_(p),expected,JSON.stringify(p));
console.log(checks.length+' JavaScript checks OK; no Apps Script API, Buffer or Instagram invoked.');
