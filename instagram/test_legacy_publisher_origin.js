// Actual versioned V3, unmodified; no host APIs.
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const ctx={console};vm.createContext(ctx);vm.runInContext(fs.readFileSync(__dirname+'/ENTRESSALA_Publicador_V3.gs','utf8'),ctx);
ctx.eV3Hoje_=()=> '2026-12-07';
const base='https://primeira-fila-revista.pages.dev/edicoes/2026-12-03/';
const p={id:'TEST-ONLY',approved:true,eligibleForScheduling:true,assetsReady:true,verified_at:'2026-12-07',publish_local_date:'2026-12-07',valid_through_local_date:'2026-12-13',factual_sources:['https://example.org/official'],source_edition_id:'EC-2026-12-03',source_item_kind:'highlight',source_item_id:'jota-quest',source_article_url:base+'materias/destaque-jota-quest/',date_city_visible:true,image_uniqueness_checked:true,newsfirst_option_b_checked:true,caption:'TEST ONLY',images:['https://raw.githubusercontent.com/luisedferrari-ctrl/primeira-fila-revista/entressala-piloto-2026-11/instagram/assets/TEST/01.jpg']};
assert.doesNotThrow(()=>ctx.eV3VerificarMidias_(p));
assert.throws(()=>ctx.eV3VerificarMidias_({...p,source_article_url:base+'#destaques'}));
assert.throws(()=>ctx.eV3VerificarMidias_({...p,assetsReady:false}));
assert.throws(()=>ctx.eV3VerificarMidias_({...p,verified_at:'2026-12-03'}));
assert.throws(()=>ctx.eV3VerificarMidias_({...p,image_uniqueness_checked:false}));
assert.throws(()=>ctx.eV3VerificarMidias_({...p,images:['https://example.org/fake.jpg']}));
console.log('LEGACY_PUBLISHER_COMPATIBILITY_OK 6 checks; no external API');
