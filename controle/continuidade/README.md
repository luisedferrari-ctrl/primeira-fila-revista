# Continuidade da revista semanal

Atualização de 14/12/2026. As alterações valem para a próxima pré-pauta de quarta e a edição de quinta a partir de 17/12. A publicação e a entrega assistidas de 10/12 permanecem encerradas. Os módulos neste diretório são complementos do código privado do Apps Script. O código integral e as configurações privadas ficam em cada projeto Google. Não instalar um complemento sozinho e não executar instaladores para testar.

## Pesquisa complementar

No projeto Pesquisa Claude, o contrato dos arquivos continua COR04-v2.1. A revisão COR04-v2.4 incorpora [claude.gs](claude.gs). O gatilho de quarta entre 20h e 21h usa a pré-pauta do mesmo dia às 17h, sempre em America/Sao_Paulo. A edição usa a quarta anterior à quinta agendada.

* Executar `c04CanonicalInput_(p,date)` na entrada de `c04Questions_`, antes da normalização e da validação dos limites prévios. Rejeitar datas divergentes, fontes inválidas e perguntas repetidas.
* Em `c04WriteOnce_`, confirmar unicidade, ID e conteúdo após gravar cada recibo e o relatório. Preservar reserva sob trava antes da chamada. Se houver reserva sem resultado verificável, reconciliar e nunca repetir automaticamente a cobrança.
* O relatório da chamada usa `c04Trace_(qs,resp,c04Report_(qs,resp,date,io.now()),state.run_id)`. Conferir evidências de busca ou citação, correspondência de cada URL, completude e falhas por pergunta. A revisão limita a uma chamada, no máximo três buscas e 2.600 tokens de saída. Quando faltam provas, manter pistas disponíveis para apuração direta. A revista prossegue com pesquisa própria. Zero perguntas exige dispensa no recibo final e zero chamadas.
* Somar `c04FixtureTests_()` e `c04ProofTests_()`. Usar apenas `testarCor04SemPesquisar` para os 57 casos, incluindo fontes sem rastro, duplicidade e gravação interrompida. A função de verificação do modelo consulta metadados. O orçamento e o serviço de pesquisa só são comprovados em chamada real justificada.

## Distribuição

O projeto privado de distribuição usa DISTRIBUIDOR-v1.2 com [distribuidor.gs](distribuidor.gs). Manter propriedades, exclusão mútua, acionadores, marcador e quatro destinatários do projeto. O novo contrato semanal vale desde EC-2026-12-17. Alertas têm identificação própria.

1. Em `validarManifesto_`, chamar `ecContrato_(m)` antes de comparar o nome. Usar um único manifesto edicao_web com o ID e a URL canônica da mesma edição, sem PDF. O HTML deve ser a prévia aprovada completa.
2. Passar os leitores `lerProva: ecLerProva_` e `ativo: () => ecMarcador_(DriveApp.getFolderById(EC.sistema))` à fila. Em `ecProcessarManifesto_`, antes da cota e reserva, exigir marcador ativo, metadados com prova, aprovações compatíveis e igualdade exata entre prévia e manifesto usando `ecConferirEdicao_`. Se a prova remota estiver inacessível, manter pendência para a próxima leitura. Se o HTML enfileirado divergir da prévia aprovada, isolar o manifesto. Revalidar nome, conteúdo, arquivo único, arquivo enviado e estado por `ecFilaEstavel_` antes da reserva.
3. O envio continua protegido pela reserva anterior à chamada. Depois de uma tentativa de resultado incerto, nunca limpar a propriedade nem repetir o envio às cegas. Conferir a pasta de enviadas, o ID e a mensagem efetiva para os quatro leitores. Abrir as pastas do Drive e conferir o Gmail mesmo quando a busca por nome não retorna resultados. Ler cada arquivo por ID. Parar diante de conflito ou leitura insuficiente.
4. Em `vigiarEntrega`, considerar até 23h e manifestos há mais de 30 minutos sem estado. Usar `ecAvisoSeguro_` em `avisarUmaVez_` para verificar cota antes de reservar a tentativa do aviso. Falha de alerta não autoriza reenvio da revista.
5. Somar `ecTestesDistribuidor_()` e `ecContratoTestes_()`. Usar `testarDistribuidorSemEnviar` para os 67 casos privados. Exigir zero mensagens, zero manifestos movidos e acionadores preservados.

## Preparação e publicação

A principal e a independente usam um único EC-D e retomam do último ponto comprovado, sob COR11. As revisões COR05, COR09.1, COR10, A01 e QA do e-mail continuam na preparação. Publicar apenas a pasta integral revisada da edição e a página inicial correspondente. Os dois arquivos de revisão, a prévia e os dados canônicos são parte da pasta revisada. Nunca copiar arquivos de automação, credenciais, trava ou checkpoint para o site.

* A primeira verificação na main confere a versão aprovada, sem os três campos operacionais e com qaPending vazio. Exigir sucesso do smoke BASE para o commit da publicação.
* Em uma segunda gravação alterar somente publishedVerifiedAt, publicationEvidence e publicationVerification. Referenciar a primeira execução por URL. O smoke VERIFIED resolve a execução real, relê os bytes originais pelo SHA ancestral, exige igualdade editorial integral e compara os bytes finais com o site. Não recalcular ou sobrescrever a revisão aprovada depois da promoção.
* Se houver interrupção após a publicação, confirmar o estado antes de retomar. Só criar o manifesto se ambas as verificações, o restante do QA, a trava e a deduplicação permitirem. A fila e os testes não constituem prova de distribuição.

## Reversão

Reverter somente os arquivos técnicos afetados em novo commit com guarda de versão. Nos projetos privados usar o histórico anterior à revisão de 13/12, COR04-v2.3 e DISTRIBUIDOR-v1.1, preservando propriedades e gatilhos. Antes de qualquer retomada reconciliar reservas, tentativas, fila e entregas. Se a prova da publicação ficar indisponível, preservar o bloqueio de envio e registrar o incidente. Não refazer edições entregues.
