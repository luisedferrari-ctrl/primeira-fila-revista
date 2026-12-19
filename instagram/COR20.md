# COR20 | Entrega regular do Instagram

A versão 3.3-COR20.2 foi instalada e relida em 13/12/2026 BRT. O escopo é o projeto Publicador Instagram. A publicação real de domingo precedeu a instalação. A primeira criação agendada com a nova versão continua em homologação.

## Incidente de 13 de dezembro

O [Natal Encantado de Jundiaí](https://www.instagram.com/p/Dg56bkklnsG/) saiu em @entressala_ às 19h06 BRT. O cartão publicado de 1080 × 1350 confere visualmente com a [arte aprovada](assets/ENTRESSALA-IG-20261213-NATAL-JUNDIAI/01.jpg). O identificador do candidato aparece também no endereço dos créditos. A intervenção recuperou o recibo do registro existente, sem recriar a publicação.

| Horário BRT | Registro |
| --- | --- |
| 09h00 | [Ponte agendada com FINAL READY](ponte/2026-12-13/09-final.json) para a edição EC-2026-12-10. |
| 09h02 e 10h05 | [Render por push](https://github.com/luisedferrari-ctrl/primeira-fila-revista/actions/runs/49107118929) e [revalidação](https://github.com/luisedferrari-ctrl/primeira-fila-revista/actions/runs/49113130694). A contingência COR16 foi dispensada após verificação. |
| 19h06min33s | Acionador diário iniciou a V3. A resposta de criação ficou gravada como `sending`. |
| 19h06min41s | O Instagram registrou a publicação. O Buffer marcou `sent` às 19h06min45s e retornou o mesmo permalink. |
| 20h48min34s | O vigia lançou `CONFIRMAR_BUFFER` porque avaliava apenas a resposta inicial persistida. O monitor também não dispunha de recibo final. |
| 23h05 | Reconciliação assistida por ID e conferência da legenda completa. Emissão do primeiro recibo privado pela COR20.1. |
| 23h07 | Um disparo único de leitura reconheceu o relógio e confirmou o registro sem publicar. O gatilho temporário foi removido. |
| 23h09 a 23h10 | A COR20.2 encontrou o mesmo registro pelo histórico, a COR18 retornou zero pendências e a repetição da reconciliação preservou um recibo único. |

O teste real da COR20.1 mostrou que o filtro com somente data inicial retornava zero mesmo com publicação comprovada. A versão .2 usa início e fim, cruza com o histórico sem filtro de datas e bloqueia a criação se a leitura do histórico desse canal já ativo estiver vazia ou inválida.

## Operação e recuperação

Os horários são aproximados em America/Sao_Paulo, todos os dias do ano. O editor agrupa os acionadores por hora.

| Função | Alvo | Responsabilidade |
| --- | --- | --- |
| `entressalaV3RotinaDiaria` | 19h00 | Verificar habilitação, origem do disparo, data, unicidade, QA, fotografias, créditos e histórico antes de reservar e criar. |
| `entressalaCor20Recuperar` | 19h32 | Recuperar uma falha anterior à reserva ou reconciliar o mesmo registro. |
| `entressalaCor20Conferir` | 19h53 | Última oportunidade de recuperação e alerta de exceção. |
| `entressalaCor18Vigiar` | 20h45 | Conferir o canal em leitura independente, checar recibos, gatilhos, QA e o marco semanal de sexta-feira. |

A criação depende de acionador autenticado, janela de 18h45 a 20h09, candidato da data, habilitação, fila relida e nenhum conflito no Buffer. A COR14 verifica os bytes aprovados e a COR15 limita as releituras de rede. Os relógios de produção ativos podem reinstalar um irmão ausente enquanto a rotina estiver habilitada. O vigia permanece observador.

A trava de script serializa a operação. As reservas do candidato e do dia e o registro COR20 precedem a mutação. Timeout de criação, rejeição, tentativa interrompida ou resultado ambíguo preservam o bloqueio. Para o ID conhecido, consultar o próprio post. Sem ID, procurar correspondência por legenda completa no canal e dia certos. Nunca limpar a reserva para repetir uma tentativa.

O estado `CONFIRMED` exige ID, canal, legenda com SHA-256 aprovado, data local, estado remoto `sent`, horário de entrega e URL individual do Instagram. O recibo do Buffer é evidência de entrega segundo o provedor. O monitor confronta o link e a arte pública quando acessíveis. `PENDING`, `UNVERIFIED`, `REJECTED` e `ATTEMPT` não concluem a entrega. Uma falha de aviso ou da API tampouco autoriza reenvio.

- Consultar `entressalaCor20Diagnostico` e `entressalaCor18Diagnostico` sem alterar o canal.
- Se a conexão expirar, restabelecer o canal original. Se houver rejeição, revisar o erro no registro original. Para conciliar um registro existente no próprio dia, usar `entressalaCor20Reconciliar`. Essa função não cria um post.
- Os registros ficam em propriedades do projeto e nos logs. O comprovante privado segue uma vez para a caixa operacional já configurada. Não divulgar chaves, cabeçalhos de autenticação ou respostas brutas.
- Se todos os relógios de produção desaparecerem, o monitor externo permanece independente. Corrigir o acesso e executar `entressalaCor20Instalar` para completar os ausentes. O instalador não reativa uma rotina pausada.

## Versão instalada e regressão

[QA final](https://github.com/luisedferrari-ctrl/primeira-fila-revista/commit/fae3b58bfb761cc2f531cf7f3accb9eb642e8fee) e [piloto final](https://github.com/luisedferrari-ctrl/primeira-fila-revista/commit/c38d9636cef2a87f7d4b7e3f433c88dacfc71a5c) produziram o mesmo pacote. Para verificar a versão de PublicadorV3.gs, concatenar os três arquivos a partir da raiz, com quebras LF, sem separadores extras.

```sh
cat instagram/ENTRESSALA_Publicador_V3.gs instagram/COR18.gs instagram/COR20.gs | sha256sum
```

SHA-256 instalado e relido por igualdade integral com as fontes do piloto

```
bcff6662f6992430aeb8da0c396332c81fb8bf4ad916290d959ea3f49cd788be
```

As 158 verificações de regressão distintas passaram, sem reprovação ou omissão na bateria final. Foram 24 de integridade COR14 e 26 de recuperação COR15 com arquivos históricos, 6 de origem, 28 do vigia, 8 datas de publicação e 66 cenários integrados. As chamadas de escrita de teste foram simuladas em memória. A conferência do pacote de Jundiaí com a hora histórica foi adicional.

- [Integridade e recuperação](https://github.com/luisedferrari-ctrl/primeira-fila-revista/actions/runs/49195809239)
- [Vigia e operação diária](https://github.com/luisedferrari-ctrl/primeira-fila-revista/actions/runs/49195809203)
- [COR20.2 no ambiente isolado](https://github.com/luisedferrari-ctrl/primeira-fila-revista/actions/runs/49196376878)
- [COR20.2 no piloto](https://github.com/luisedferrari-ctrl/primeira-fila-revista/actions/runs/49196422316)

## Reversão

Pausar a rotina V3 antes de reverter. Preservar integralmente propriedades, IDs e recibos. Remover apenas os dois acionadores de recuperação introduzidos pela COR20 caso o código de destino não os contenha. Usar o histórico do projeto anterior à implantação ou os módulos V3 e COR18 do [piloto anterior](https://github.com/luisedferrari-ctrl/primeira-fila-revista/commit/aa97c3a64ff48c19ca012934ee0054c89fdb79d4), que têm diferenças em relação à instalação anterior. Validar o dia no Buffer e as reservas antes de reativar. A versão anterior deixa a confirmação final dependente de conferência externa. Não reexecutar lançamentos históricos.
