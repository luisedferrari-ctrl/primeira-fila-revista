# COR22.1 · Primeiro Sinal

O distribuidor usa este modelo somente nos avisos extraordinários por e-mail. As rotinas da manhã e da tarde produzem dados. A edição semanal, os posts regulares e os extraordinários do Instagram têm canais próprios.

O arquivo EC-AAAA-MM-DD-AHHMM.json contém id igual ao nome sem extensão, tipo "alerta" e primeiro_sinal conforme Email/exemplo-dados.json. O exemplo é histórico e serve somente para QA. Omitir emissao, calculada pelo distribuidor. Não incluir assunto, texto, html, url ou pdf na raiz. O canhoto indica a data do evento, com mês abreviado em português e ano. Quando aplicável, aberturas tem titulo_etapas e de uma a oito etapas ordenadas. A página oficial deve ser HTTPS. O manifesto vence ao fim do dia de Brasília ou antes, se valido_ate na raiz especificar o limite efetivo no mesmo dia com fuso -03:00. Não confundir abertura com encerramento.

## Instalação e testes

Gerar o módulo com `node controle/primeiro-sinal/build.js`. Conferir com a opção `--check`, executar test.js com Node e visual.py com Python e Playwright. A CI é somente leitura e não recebe endereços ou credenciais.

No Código.gs privado do distribuidor, incorporar o conteúdo exato de PrimeiroSinal.gs. Dentro do try de validação executar `dados=ecSinalMontar_(dados);` antes de validarManifesto_. Após o controle de duplicidade e antes das opções de envio executar `if (!ecSinalConferir_(io,f,nome,bruto,dados,resumo)) return;`. Preservar trava, reserva persistida, cota, registro, quarentena e arquivamento originais. Reabrir e comparar a versão salva. Rodar testarPrimeiroSinalSemEnviar e testarDistribuidorSemEnviar. Não rodar instalarUmaVez.

Para reversão, interromper o ingresso de novos avisos, conciliar a fila e os recibos, restaurar juntos os dois prompts e a versão privada anterior. Preservar os IDs já enviados e em estado incerto. Não reenfileirar os exemplos nem reprocessar envios.
