# COR09 — direção de arte da revista
Vigência: 10/12/2026. Apenas revista/e-mail. Não alterar social, programação ou distribuidores. A política canônica é soberana.
 
## Composição
Referência CSS: revista.css, sobre o CSS-base; adaptar classes sem mudar IDs, filtros ou permalinks. Capa com foto dominante e manchete e duas chamadas; grade de 12 colunas e ritmos 6/4/3; sem margens/padding gigantes, fotos integrais, créditos discretos legíveis, notas de serviço compactas. No celular: imagem, manchete, chamadas, cards em uma coluna e agenda filtrável. Não usar arte sintética nem placeholder publicado.
 
## Gate e artefatos
Copiar revista_visual.py junto a editorial_gate.py, revista_rights.py, editorial_origin.py, press_rights.py do mesmo commit. No index, marcar cada card de features, news e highlights com data-entressala-unit="ID" único, inclusive section da capa. A imagem daquele card deve ser a imagem final local, alt e crédito literal visível. Não duplicar a capa em outros cards marcados. Destaques mantêm classe highlight e permalink COR07 intactos; imagem no card inicial, sem alterar contrato byte-exato da nota compacta. Cartaz não conta. Em visual_gate.json:
 
- version: entressala-cor09-v1; id: EC-D.
- highlights: um objeto por ID, campos kind, sources (inclui fonte factual da edição), checked_at, subject_specific, depicts, context, source_url, source_key, source_file, final_file, source_sha256, final_sha256, rights, archive e archive_reason quando aplicável; mesmo contrato de direitos COR05/COR08. Tipografia excepcional: reason + duas attempts. Para as units de features/news do editorial_gate.json, archive_reason também passa a ser obrigatório quando archive=true. Não inventar direitos, origem nem tentativas.
- email_units: objeto ID -> descrição específica da base de direitos no e-mail (30+ caracteres; prova real revisada), inclui capa e >=2 chamadas distintas com imagens já aprovadas para a revista. email-preview.html é o HTML EXATO a enviar, com data-entressala-email-unit em cada célula de card, um img src HTTPS apontando ao asset público da edição, alt, crédito e link; link para edição obrigatório. Usar inline styles/tabelas, fallback textual, sem anexos e sem disparar testes. Texto alternativo precisa acompanhar o registro de envio.
- review: somente após QA visual real, decision APPROVED, reviewer_type assistant, reviewer ChatGPT, checked_at ISO, browser_run_url, browser_commit, mobile_screenshot_url, desktop_screenshot_url, email_screenshot_url (links verificáveis dos artefatos exatos), findings (cover, density_rhythm, hierarchy, image_quality, mobile, desktop, email, email_rights; observações específicas), package_sha256, metadata_sha256, email_sha256. Não gerar recibo sintético para aprovação. Review COR09 antes de review COR05; o digest COR09 exclui os dois arquivos de recibo e inclui metadados sem review. O digest COR05 inclui visual_gate.json final. Qualquer alteração de bytes invalida QA.
 
## Procedimento semanal
1. Pesquisar e comprovar fotos antes da seleção/arte; definir denominador completo, não empobrecer conteúdo. Produzir HTML, CSS e e-mail e contratos sem review.
2. Executar COR05 --preview. Para consultar os digests COR09 diretamente, executar:
```
PYTHONPATH=controle/cor05 python -c 'import json,sys; from pathlib import Path; from revista_visual import check_visual; from editorial_gate import valid_editorial_rights,legacy_rights_ok; r=Path(sys.argv[1]); p=json.loads((r/"editorial_gate.json").read_text()); m=json.loads((r/p["edition_manifest"]).read_text()); print(json.dumps(check_visual(r,m,p,False,valid_editorial_rights,legacy_rights_ok),indent=2))' edicoes/D
```
3. Renderizar HTML final em navegador real 390x844 e 1440x900, screenshots de primeira dobra, todas as seções e páginas individuais; e-mail em 390/desktop (interceptar URLs públicas de fotos para mapear os bytes locais antes de publicar). Conferir naturalWidth, área visível dos cards, ausência de overflow, links, filtros, fontes, contraste, densidade visual, créditos e ausência de cortes indevidos. Conferir imagem por imagem e direitos também de e-mail. Julgamento estético pelo ChatGPT efetivo, não flags.
4. Se falha, refazer. Se aprovado, registrar review COR09, recalcular COR05 e emitir review COR05, executar COR05 final. Publicar somente após gates e A01; smoke atual antes do e-mail exato aprovado. Sem reenvio/histórico. 
5. Homologação operacional apenas com edição semanal efetivamente entregue e prova de C02 preservada. PASS_STRUCTURE_ONLY não certifica estética, licenças ou distribuição.
