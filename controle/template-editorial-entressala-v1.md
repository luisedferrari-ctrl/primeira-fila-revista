# ENTRESSALA — Template editorial obrigatório v1.0 (COR-10)
**Vigência:** novas edições a partir de 10/12/2026, incluindo especiais futuros. Somente revista e seu e-mail. Preservar C02–C05, A01, COR05/07/08/09/09.1, distribuição, destinatários, rotinas, horários e histórico. Não reabrir ou reenviar 05/12.

## Referência visual vinculante
O modelo de sete artes aprovado pelo usuário (capa, sumário, três matérias, radar e agenda) passa de inspiração a contrato. Capa: masthead grande serifado, vermelho/verde profundo, dourado, fotografia dominante e manchete em alto contraste. Interiores: blocos de cor saturados, áreas creme para texto, títulos serifados em itálico, faixas de serviço, composição assimétrica e mosaicos de escalas diferentes. A edição web é a tradução responsiva dessa arquitetura, e não sete páginas rasterizadas. Não reutilizar as fotografias sintéticas ou os textos ilustrativos do estudo. O original fotográfico permanece inteiro, sem texto, filtros ou recorte sobre a foto; a manchete e faixas de cor ficam em painéis separados. 
Identificadores SHA-256 das sete referências visuais originais, não publicáveis:
- Capa: 0559d04c32c75be2978c9151fdf0c17ce13d4158b5da98dd11f4a147f8ac4a37
- Sumário: 3aa7544084194f0ea64f993668b0dabba485899b69b82162b7c199fbb02500dc
- Matéria 1: aaa8e9dbfb9f7ec8f974387a00bc1170ef40f1daa9beb800a560021822dc06ea
- Matéria 2: 4f9147012401311d066ceef6d9891e3f8a3669d898ef6465c33db8dbf351bde4
- Matéria 3: f0d3e24049be6772a1c67d690b5bf7fb63d9e82f86cf404217712e217ba3acdf
- Radar: 717b00fd0602901fd68ef7304311c587ee427ce4542abf2b1355f09e52cf99db
- Agenda: 4ca777b0a62d49b757c3f2b1073cc97e0c1e3f0a4c6b5913b3de620768344bc9
Esses identificadores não provam autoria, licença ou verdade factual.

## Template único, não opcional
Fonte executável canônica: [revista_template.py](cor05/revista_template.py), versão entressala-editorial-template-v1. Implementa os componentes mast, hero, secondary calls, feature spotlight, split, banner, highlight mosaic, editorial ribbon, service, agenda filtrável, layouts de reportagem, mosaico de matérias relacionadas e e-mail. A folha de estilo, HTML e JS são gerados diretamente dos dados da edição. Proibido substituir o template por grade uniforme, CSS ad hoc, imagem de página ou render de IA. Qualquer evolução estrutural exige versionamento, novo teste e aprovação do usuário. A aplicação responsiva não é reprodução pixel a pixel da página impressa, nem permite degradar a identidade em um portal genérico.

## Contrato obrigatório
- Uma capa dominante com fotografia autenticada e duas chamadas secundárias. Quatro ou mais matérias principais (capa incluída) e pelo menos duas pautas distintas para mosaico de destaques. Pelo menos três composições distintas nos principais, além da capa; destaques com larguras e orientação de imagem variadas. Cabeçalhos vermelho/verde com filetes dourados, faixa editorial, painéis contrastantes, títulos grandes itálicos e serviço integrado. Conteúdo determina a quantidade total de pautas, nunca reduzir para cumprir densidade.
- 100% das matérias principais e ceil(90% dos destaques) com fotografia real pertinente e distinta; piso global anterior 80% e meta 13–15+ preservados. Obra autêntica excepcionalmente conforme COR09.1. Duas buscas documentadas por pauta, substituição, COR08 e hashes preservados; vedada IA, fotografia genérica, recorte ou overlay indevido. Mosaicos agrupam fotos de pautas diferentes, cada uma identificada. No interior, imagens de outras matérias são claramente rotuladas como relacionadas, não contadas como novas fotos. Agenda compacta permanece filtrável por busca, cidade e período. Permalinks de destaques COR07 preservados exatamente.
- E-mail em mesma identidade, tabela responsiva, link canônico, três imagens distintas no mínimo, quatro como meta; direitos para e-mail verificados separadamente e texto alternativo no manifesto. Preservar o distribuidor existente.
- Fonte dos dados: manifesto editorial e objetos de imagem já verificados em editorial_gate.json e visual_gate.json. cover_id define o hero; restante segue ordem editorial do manifesto features + news. Headline, deck, corpo, serviço, referências, IDs e permalinks do manifesto são a fonte de verdade; os campos de layout são derivados pelo renderizador, sem duplicar informações. Não inventar fonte, horário, licença nem artigo. Materiais de apoio e editorias compactas permanecem no manifesto.
- Arquivos gerados: index.html, estilo.css, agenda.js, páginas das matérias principais e email-preview.html. O gate compara bytes exatos com o resultado determinístico da versão canônica; marcar classes/flags não basta. Os arquivos de destaques continuam produzidos pelo gerador COR07. O arquivo visual_gate.json recebe template_version. Uma edição anterior ou pacote com review já emitido não deve ser modificado; gerar candidato sem review em staging.

## Procedimento e QA
1. Fixar o mesmo commit aprovado dos seis módulos controle/cor05: editorial_gate.py, revista_rights.py, editorial_origin.py, press_rights.py, revista_visual.py e revista_template.py. Criar manifesto completo, assets e contratos de direitos, permalinks COR07. Executar `python controle/cor05/revista_template.py --root edicoes/D --render` antes da revisão, em branch isolada.
2. COR05 --preview aplica COR09.1 e COR10 prospectivamente; para especial novo, aplicar os mesmos critérios explicitamente. Não prosseguir se houver divergência dos bytes. Não editar CSS/HTML gerado manualmente. 
3. Renderizar 390x844 e 1440x900, homepage da edição, áreas de matérias e mosaico, agenda, todas as matérias/permalinks e e-mail exato, com A01, links, fontes, imagens, filtros, ausência de overflow, contraste e proporção. Conferir primeira dobra, cores, hierarquia, fotos integrais, ritmo, títulos, legibilidade, densidade e correspondência com a referência de sete páginas. A aprovação estrutural não é aprovação estética.
4. Em visual_gate.review.findings.template_fidelity, o ChatGPT descreve a comparação específica com a referência (>=80 caracteres, citar capturas, diferenças, fidelidade e limitações); reprovado se composição uniforme, fraca ou divergente. O recibo COR09 vincula hashes do pacote, metadados e e-mail; depois recalcular e aprovar COR05. Não inventar recibo ou aceitar só flags. Não publicar sem revisão efetiva, gates e A01; smoke atual antes de enviar.
5. Homologação operacional só após a próxima edição semanal publicada e distribuída com prova C02; validação isolada do template não equivale à homologação.

## Veto
O gate COR10 recusa saída editada, componente omitido, arquivo substituído, versão errada ou ausência de comparação visual final. Nenhuma mudança em agendas, automações de Instagram, Apps Script, Buffer ou Metricool. Revisão histórica proibida.
