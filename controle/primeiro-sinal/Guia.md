# ENTRESSALA | Primeiro Sinal

*A tempo de escolher seu lugar.*

Primeiro Sinal é o nome dos alertas extraordinários por e-mail da ENTRESSALA. Como a primeira chamada de uma sala de espetáculos, chega enquanto ainda há tempo para agir.

## Marca

Cinco arcos desenham a boca de cena. A luz dourada no centro dá o sinal. Deixe ao redor do símbolo pelo menos o diâmetro da luz. Mantenha a proporção dos arcos e a luz centralizada. A assinatura principal usa o fundo verde. Para aplicações claras, escolha a versão em marfim.

As duas assinaturas em SVG têm letras convertidas em curvas. Os símbolos separados têm fundo transparente. A pasta Marca inclui as duas opções para cada uso.

| Cor | Código | Função |
|---|---|---|
| Verde profundo | #073E2D | Cabeçalho, nome da atração e rodapé |
| Dourado | #EFBD5C | Luz e palavra *Sinal* sobre verde |
| Marfim | #FFF9ED | Papel do aviso |
| Vermelho | #A52B1D | Prazo, botão e dia da apresentação |

## Leitura

1. **Assunto** — ENTRESSALA | Primeiro Sinal — [atração e prazo]. A prévia da caixa de entrada informa a restrição mais útil.
2. **Cabeçalho** — ENTRESSALA acima de Primeiro *Sinal*. No e-mail, a assinatura e os arcos são feitos com texto e bordas. A mensagem funciona com o download de imagens desligado.
3. **Chamada** — Editoria, cidade e data do aviso. A atração vem em destaque. A linha seguinte traz a ação e o prazo confirmado. Use “hoje” apenas quando a data de emissão estiver visível e corresponder ao fato.
4. **Decisão** — Explique em até duas frases o que mudou, para quem vale e por que importa. Um botão leva diretamente à página oficial. Se houver outras etapas, ordene por data e horário.
5. **Canhoto** — O pontilhado separa a data do evento da abertura de vendas. Reserve a faixa final para dia, mês, ano, local, cidade e horário do evento. Adapte o serviço ao caso real.

Para os títulos, use Georgia com alternativa Times New Roman. Use itálico em *Sinal* e no prazo. Para o serviço e o botão, use Arial ou Helvetica. A coluna tem até 600 px. No celular, o botão ocupa a largura disponível. O desenho dispensa fotos, fontes externas e recursos remotos.

## Modelo de e-mail

A pasta Email traz um exemplo de 14/12/2026 e três modelos em Mustache. O exemplo é uma demonstração visual. Os dados de venda correspondem à data da peça. [Fonte oficial da demonstração](https://www.eventim.com.br/event/alanis-morissette-nubank-parque-22505608/).

- Use a estrutura de `exemplo-dados.json` para combinar os modelos de assunto, texto e HTML. Esse arquivo contém apenas dados de demonstração.
- Preencha `assunto` com a parte variável. Use texto simples no assunto e na alternativa de texto, com a URL completa. Escape as variáveis no HTML e valide o endereço oficial HTTPS.
- O objeto `aberturas` é opcional. Omita o objeto inteiro quando não houver outras etapas. Cada item de `etapas` gera uma linha. Os campos `dia`, `mes_ano`, `local` e `servico` referem-se à apresentação.
- Antes de usar, confira se os dados estão atuais, se todas as variáveis foram substituídas e se as versões em texto e HTML comunicam a mesma oportunidade. Preserve os controles de urgência, ineditismo, privacidade e distribuição da ENTRESSALA.
