"""Monta a edicao EC-2026-12-26 a partir da apuracao. Sem rede. Roda na raiz da branch da edicao."""
import hashlib, json, shutil
from pathlib import Path
from PIL import Image
R=Path(__file__).resolve().parents[2]; D="2026-12-26"; E=R/"edicoes"/D
META=json.loads((R/"claude/fotos/meta.json").read_text(encoding="utf-8"))
A19="edicoes/2026-12-19/assets/"
PT="https://passaporte.torres.rs.gov.br/"
CRS="https://corridasderuars.com.br/eventos/"
SESCC="https://www.correiodoimbe.com.br/noticia/primeira-etapa-do-circuito-sesc-de-corridas-2027-na-praia-de-atlantida-sul-recebe-inscricoes"
PAL="https://litoralmania.com.br/maior-churrasco-mundo-paleta-atlantida-2027"
# acervo da propria revista, ja publicado em 19/12. arquivo, credito, pagina de origem
ACERVO={
"torres":("torres.webp","Reprodução / Passaporte Torres",PT+"eventos/reveillon-de-torres-2026-2027"),
"capao":("capao.png","Reprodução / Correio do Povo","https://www.correiodopovo.com.br/arteagenda/turma-do-pagode-apresenta-turne-mixturadin-na-kto-arena-"),
"tramandai":("tramandai.webp","Prefeitura de Tramandaí","https://tramandai.rs.gov.br/evento/285"),
"guarita":("guarita.webp","Reprodução / Passaporte Torres",PT+"locais/parque-da-guarita"),
"ttt":("ttt.jpg","Reprodução / Trail Running Brasil","https://www.trailrunningbrasil.com.br/2026/12/ttt-2027-esgota-inscricoes-antecipadamente-e-vai-reuni"),
"planeta":("planeta.webp","Nani ArtClub / Divulgação","https://atl.clicrbs.com.br/musica/shows-e-eventos/noticia/2026/10/planeta-atlantida-anuncia-datas-pa"),
"paleta":("paleta.jpg","Divulgação / Paleta Atlântida","https://paletaatlantida.com.br/xangri-la-2027"),
"baloes":("baloes.webp","Reprodução / Passaporte Torres",PT+"eventos/festival-internacional-de-balonismo-2027?idioma=pt-BR"),
"mazah":("mazah.webp","Reprodução / Litoral na Rede","https://litoralnarede.com.br/veja-a-programacao-do-show-da-virada-2027-de-arroio-do-sal/"),
"dubdogz":("dubdogz.jpg","Reprodução / Atlântida","https://atlantidasc.com.br/dubdogz-conheca-a-historia-do-duo-de-musica-eletronica-mineiro/"),
"placebo":("placebo.webp","Divulgação / Atlântida","https://atl.clicrbs.com.br/musica/shows-e-eventos/noticia/2026/09/placebo-em-porto-alegre-datas-ingr"),
"pescador":("mampituba.webp","Reprodução / Passaporte Torres",PT+"parceiros/restaurante-cantinho-do-pescador?idioma=pt-BR"),
}
# os enderecos completos vem do pacote publicado
for _g in ("editorial_gate","visual_gate"):
    _d=json.loads((R/f"edicoes/2026-12-19/{_g}.json").read_text(encoding="utf-8"))
    for _u in _d.get("units",[])+_d.get("highlights",[]):
        for _k,_v in list(ACERVO.items()):
            if _u["final_file"]=="assets/"+_v[0]: ACERVO[_k]=(_v[0],_v[1],_u.get("source_page_url") or _v[2],_u.get("source_url") or _v[2])
if E.exists(): shutil.rmtree(E)
(E/"assets").mkdir(parents=True); (E/"dados").mkdir()

POP="https://portalpopline.com.br/agenda-shows-internacionais-brasil/"
BIL="https://billboard.com.br/agenda-shows-internacionais-brasil-2027/"
LAT="https://events.lat/pt/blog/sao-paulo-janeiro-2027-shows-eventos"
INF="https://infoteatro.com.br/"
MUS="https://entretetizei.com.br/musicais-que-chegam-em-2027/"
RS="https://www.rsnoticias.top/2026/12/reveillon-2027-no-rs-festas-gratuitas.html"
LM="https://litoralmania.com.br/reveillon-2027-litoral-gaucho-programacao"
SESC="https://dapraianews.com.br/noticia/10112/verao-2027--sesc-anuncia-programacao-de-esporte--lazer-e-cultura-nas-praias-gauchas"
COP="https://www.futebolinterior.com.br/fpf-divulga-tabela-copinha-2027/"
PRI="https://www.futebolinterior.com.br/primavera-conhece-tabela-do-paulistao/"
CAMP="https://portalhortolandia.com.br/noticias/campinas/campanha-reune-39-espetaculos-em-campinas-em-janeiro-de-2027-250732/"
MASP="https://www.masp.org.br/visite"
PINA="https://pinacoteca.org.br/?pagid=exposicoes"
PREF="https://prefeitura.sp.gov.br/w/r%C3%A9veillon-da-paulista-ter%C3%A1-14-horas-de-shows-e-16-minutos-de-queima-de-fogos-silenciosos"
SILV="https://www.acidadedesaopaulo.com.br/eventos/sao-silvestre-2026-percurso-horarios-bloqueios-ruas/"
TOPA="https://www.topaziocinemas.com.br/polo-shopping"
IND="https://www.indaiatubafacil.com.br/agenda/"
TAR="https://www.correiodamanha.com.br/nacional/sao-paulo/campinas/regiao-de-campinas/2026/12/344811-indaiatuba-amplia-a-tarifa-zero-e-renova-a-frota-de-onibus.html"
CUR="https://campinas.sp.gov.br/noticia/156018"
CINE="https://www.partiucinema.com.br/noticias/2026/estreias-dezembro-janeiro-cinemas-2026-2027"
ADO="https://www.adorocinema.com/filmes/agenda/mes/"
ARA="https://araujoviannaoficial.com.br/"
BLUE="https://bluenotesp.com/shows/"
IPI="https://museudoipiranga.org.br/en/visit/"
def extra(chave,alt,legenda,rec=(0,0,1,1),lado=1000):
    """Foto de apoio do acervo, copiada para a edicao."""
    a=ACERVO[chave]; im=Image.open(R/A19/a[0]).convert("RGB"); W,H=im.size
    im=im.crop((int(rec[0]*W),int(rec[1]*H),int(rec[2]*W),int(rec[3]*H))); im.thumbnail((lado,lado),Image.LANCZOS)
    nome="apoio-"+chave+".jpg"; im.save(E/"assets"/nome,"JPEG",quality=82,optimize=True,progressive=True)
    return dict(file="assets/"+nome,alt=alt,legenda=legenda,credito=a[1],pagina=a[2])
def p(*a): return list(a)

# id: (foto, recorte em fracoes x0 y0 x1 y1, descricao, legenda)
FOTOS={
"paulista":("paulista-reveillon",(.12,0,.92,1),"Fogos sobre o palco e o público do Réveillon na Avenida Paulista, entre prédios","Réveillon na Paulista. Arquivo de edição anterior."),
"primavera":("primavera-b",(0,0,1,.80),"Arquibancada vermelha do Estádio Ítalo Mário Limongi durante uma partida, com prédios ao fundo","Estádio Ítalo Mário Limongi num jogo da Série A3. Arquivo de 2018."),
"campanha":("castro",(0,.02,1,.93),"Fachada amarela e cinza do Teatro Municipal Castro Mendes, em Campinas","Teatro Castro Mendes, na Vila Industrial. Arquivo de 2016."),
"estadio":("nubank-a",(0,0,1,.80),"Nubank Parque iluminado à noite com público chegando","Nubank Parque em noite de jogo. Arquivo de setembro de 2026."),
"masp":("paulista-c",(0,0,1,1),"Vista aérea do MASP, com os pórticos vermelhos sobre a Avenida Paulista","O MASP visto do alto. Arquivo de novembro de 2025."),
"torres":("@torres",(0,0,1,1),"Fogos de artifício sobre a orla de Torres à noite","Virada na orla de Torres. Arquivo de edição anterior."),
"capao":("@capao",(.18,.12,.92,1),"Turma do Pagode no palco, com plateia em primeiro plano","Turma do Pagode ao vivo. Arquivo de outro show."),
"tramandai":("@tramandai",(.2,0,1,1),"Fogos de artifício vistos do alto sobre a beira-mar de Tramandaí","Virada em Tramandaí. Arquivo de edição anterior."),
"harmonia":("poa-b",(.2,0,.88,1),"Raios de sol entre nuvens sobre o Guaíba, em Porto Alegre","Fim de tarde no Guaíba. Imagem de arquivo."),
"guarita":("@guarita",(0,0,1,1),"Vista aérea do Parque da Guarita, com paredões de rocha e mar verde","Parque da Guarita, em Torres. Imagem de arquivo."),
"corridas":("@ttt",(0,0,1,1),"Corredor na areia molhada à beira-mar, contra a luz da manhã","Travessia Torres Tramandaí. Arquivo de edição anterior."),
"paleta":("@paleta",(0,0,1,1),"Tendas e público à beira-mar no Paleta Atlântida","Paleta Atlântida. Arquivo de edição anterior."),
"planeta":("@planeta",(0,0,1,1),"Vista aérea noturna do palco e da plateia do Planeta Atlântida, com fogos","Planeta Atlântida. Arquivo de edição anterior."),
"sao-silvestre":("paulista-a",(0,.08,1,1),"Avenida Paulista aberta para pedestres e ciclistas num dia de sol","Paulista aberta para pedestres. Arquivo de 2016."),
"parque-indaiatuba":("lago-ind",(0,.1,1,.92),"Lago do Parque Ecológico de Indaiatuba com gramado e prédios ao fundo","Lago do Parque Ecológico. Arquivo de 2012."),
"pinacoteca":("pina-b",(0,0,1,1),"Fachada de tijolos da Pinacoteca de São Paulo com lago e chafariz","Pina Luz vista do Jardim da Luz. Arquivo de 2016."),
"museu-do-ipiranga":("ipiranga-c",(0,0,1,1),"Fachada do Museu do Ipiranga entre ciprestes e flores","Museu do Ipiranga. Arquivo de 2015."),
}

features=[
dict(id="paulista",title="Réveillon na Paulista",category="Capa",headline="Um dia inteiro na Paulista",
 deck="No dia 31 a avenida acorda com a São Silvestre e só descansa depois de Baby do Brasil, já em 2027. Tudo de graça e quase sem intervalo.",
 date="31/12/2026",time="Das 7h25 à madrugada",city="São Paulo",venue="Avenida Paulista, palco na altura do nº 2.355",
 service="Grátis. A avenida fecha para carros das 20h do dia 30 às 6h do dia 1º.",source=PREF,sourceLabel="Prefeitura de São Paulo",
 references=p("https://www.melhoresdestinos.com.br/reveillon-paulista-2027.html","https://billboard.com.br/reveillon-na-paulista-2027-atracoes/",SILV),
 body=p("Poucas festas cabem num só endereço como esta. Às 7h25 do dia 31, os cadeirantes abrem a São Silvestre. À 1h40 do dia 1º, Baby do Brasil sobe ao palco para encerrar a noite. Entre uma coisa e outra passam mais de dezoito horas, e quem for esperto escolhe o seu pedaço.",
 "A manhã é da corrida, com Dubdogz tocando desde as 7h. À tarde o palco vai do louvor ao sertanejo e ao calypso. Flavio Vitor entra às 13h, Frei Gilson às 14h30, Padre Marcelo Rossi às 15h45, Lauana Prado às 17h20 e Joelma às 18h40.",
 "A noite tem três blocos bem diferentes. Jão canta às 20h, Alcione às 22h, e às 23h20 Péricles divide o palco com Márcio Art, Salgadinho e Netinho de Paula. À meia-noite são 16 minutos de fogos silenciosos.",
 "Para uma programação mais calma, a nossa sugestão é ver a corrida cedo e voltar para casa antes do almoço. Para a virada, chegue a tempo de Alcione e já fique. O palco está perto da Consolação, o que ajuda quem vem de metrô, mas o horário especial das linhas não apareceu nas páginas que consultamos. No dia 1º, os ônibus municipais circulam de graça.")),
dict(id="primavera",title="Primavera x Palmeiras",category="Futebol em Indaiatuba",headline="Cem anos e o campeão em casa",
 deck="O Primavera chega ao centenário na primeira divisão paulista e recebe o Palmeiras, atual campeão, num sábado à noite em Indaiatuba.",
 date="16/01/2027",time="20h30",city="Indaiatuba",venue="Estádio Ítalo Mário Limongi",
 service="A estreia em casa é antes, dia 10, às 17h, contra o Botafogo de Ribeirão Preto. A venda de ingressos ainda não aparecia nas páginas consultadas.",source=PRI,sourceLabel="Futebol Interior",
 references=p("https://www.band.com.br/esportes/futebol/campeonato-paulista/paulistao-2027-veja-tabela-datas-e-horarios-dos-jogos","https://en.wikipedia.org/wiki/Esporte_Clube_Primavera","https://botafogofutebolsa.com.br/fpf-desmembra-tabela-da-primeira-fase-do-campeonato-paulista"),
 body=p("O Esporte Clube Primavera foi fundado em 27 de janeiro de 1927. Faz cem anos, portanto, no mesmo mês em que o Palmeiras vem jogar em Indaiatuba pelo Paulistão. É o tipo de coincidência que uma cidade guarda.",
 "A temporada em casa começa no domingo, 10 de janeiro, às 17h, com o Botafogo de Ribeirão Preto. Seis dias depois vem o jogo grande. Ainda pela primeira fase, o time recebe o Capivariano no dia 30, às 18h30, e fecha a tabela contra o Guarani em 14 de fevereiro, às 20h30, num encontro de vizinhos.",
 "O campeonato é curto e não perdoa. São oito rodadas em tabela única. Oito clubes avançam e dois caem. Em 2027 o Primavera também joga pela primeira vez a Série D do Brasileiro, e a Copa do Brasil começa fora de casa, contra o Marcílio Dias, no dia 5 de janeiro, em Itajaí.",
 "O estádio é pequeno para a ocasião. Os sites de estatística indicam 7.820 lugares. Quem quiser ver o Palmeiras de perto deve acompanhar os canais do clube, porque até o fechamento desta edição a venda não tinha sido anunciada nas páginas que lemos.")),
dict(id="campanha",title="Campanha de Popularização das Artes da Cena",category="Teatro em Campinas",headline="Trinta e nove peças até o fim de janeiro",
 deck="Teatro adulto, infantil, dança e circo em dois palcos da cidade, com sessões anunciadas a partir de R$ 11,50.",
 date="8 a 31/01/2027",time="Horário por sessão",city="Campinas",venue="Teatro Castro Mendes e Centro de Convivência",
 service="Sessões do Castro Mendes anunciadas entre R$ 11,50 e R$ 23, na Sympla. As do Centro de Convivência saem pela Astro Ingressos.",source=CAMP,sourceLabel="Programação",
 references=p("https://diariocampineiro.com.br/campanha-de-popularizacao-das-artes-da-cena-2027-comeca-em-8-de-janeiro/","https://campinas.sp.gov.br/noticias/campanha-de-popularizacao-das-artes-da-cena-tera-39-espetaculos-em-campinas-no-mes-de-janeiro-de-2027-156448","https://campinas.sp.gov.br/eventos"),
 body=p("Quem fica em Campinas em janeiro não fica sem teatro. A Campanha de Popularização põe 39 espetáculos em cartaz entre os dias 8 e 31, sendo 21 adultos, 14 infantis, três de dança e um de circo.",
 "A abertura é com O Andante, no dia 8. No dia 10 vem Sonho de uma Noite de Verão em versão de comédia nordestina. Lugar Nenhum ocupa a noite do dia 14, às 20h, e Nany People traz Segunda Chance no dia 16, também às 20h. O Auto da Compadecida fica para o dia 17, Tropicália para o dia 22 e Grease para o dia 24.",
 "Para ir com crianças há sessões às 14h, como Pinóquio no dia 9, Eu Acho que Vi o Lobo no dia 10 e Os 3 Porquinhos no dia 23. Quem já passou dessa fase aproveita mais o circo de Travessia, no dia 15, a dança de NTU, no dia 16, ou o próprio Auto da Compadecida.",
 "O Castro Mendes fica na Rua Conselheiro Gomide, 62, na Vila Industrial. O Centro de Convivência fica no Cambuí. Confira na bilheteria o palco e o horário de cada sessão, porque nem todos apareciam na divulgação que consultamos.")),
dict(id="estadio",title="Janeiro no Nubank Parque",category="Shows em São Paulo",headline="Cinco noites, um estádio",
 deck="Lauryn Hill e Wyclef Jean, Rush em dose dupla, Ney Matogrosso e Pitbull. O mês dos grandes shows cabe inteiro num endereço.",
 date="16, 24, 26, 30 e 31/01/2027",time="Horário por show",city="São Paulo",venue="Nubank Parque",
 service="O Rush do dia 24 está esgotado e o do dia 26 seguia à venda na Eventim. Fugees na Ticketmaster e Ney na Eventim.",source=LAT,sourceLabel="Agenda de janeiro",
 ticketUrl="https://www.livenation.com.br/event/ms-lauryn-hill-and-wyclef-jean-celebrate-30-years-of-fugees-the-score-sao-paulo-tickets-edp1715900",
 references=p(POP,BIL),
 body=p("Comece pelo dia 16. Lauryn Hill e Wyclef Jean celebram os 30 anos de The Score, o disco que fez dos Fugees um nome mundial. Os portões abrem às 15h e o show está marcado para as 21h. Quem tem de 5 a 15 anos entra com responsável.",
 "O Rush ocupa duas noites. A primeira, no dia 24, já esgotou. A segunda, no dia 26, ainda aparecia com ingressos na Eventim quando fechamos esta edição.",
 "Ney Matogrosso sobe ao palco no sábado, dia 30, às 19h, com 85 Anos de Ousadia. O título dispensa explicação. No domingo, dia 31, Pitbull encerra o mês no mesmo gramado.",
 "Se nenhuma dessas datas servir, o estádio segue cheio. Jack Johnson divide a noite com Ben Harper em 20 de fevereiro, Jão volta em 27 de março, Santana toca em 31 de agosto e Alanis Morissette tem uma segunda data em 19 de novembro.")),
dict(id="masp",title="Últimas semanas no MASP",category="Exposições em São Paulo",headline="Três mostras se despedem",
 deck="Histórias latino-americanas, Pablo Delano e Edgar Calel deixam as paredes do MASP em 31 de janeiro. Às terças, a entrada é livre o dia todo.",
 date="Até 31/01/2027",time="Ter 10h às 20h, qua a dom 10h às 18h, sex até 21h",city="São Paulo",venue="MASP, Avenida Paulista, 1.578",
 service="R$ 85 e R$ 42. Grátis às terças e às sextas a partir das 18h, com reserva on-line. Fecha às segundas, em 31/12 e em 1º/1.",source=MASP,sourceLabel="Visite o MASP",
 references=p("https://masp.org.br/exposicoes","https://fatopaulista.com.br/masp-programacao-exposicoes-2027-van-gogh/"),
 body=p("Há uma pressa boa no MASP este mês. A coletiva Histórias latino-americanas sai de cartaz em 31 de janeiro. No mesmo dia terminam as individuais de Pablo Delano e Edgar Calel.",
 "Quem não conseguir ir a tempo ainda encontra Jesús Soto, Rosa Elena Curruchich e Herreros & Manaure até 4 de abril. Dá para voltar em março com outro percurso.",
 "A terça-feira é o melhor dia para o bolso. A entrada é gratuita das 10h às 20h, mas pede reserva no site. Às sextas o museu fica aberto até 21h e não cobra a partir das 18h. No dia 31 e no dia 1º, não abre.",
 "Vale já marcar no calendário o segundo semestre. A programação de 2027 anuncia Van Gogh delirante, de 2 de julho a 3 de outubro.")),
dict(id="torres",verao=True,title="Os Paralamas do Sucesso em Torres",category="Torres",headline="Paralamas de frente para o mar",
 deck="Um dos grandes repertórios do rock brasileiro abre 2027 na Praia Grande, de graça e com fogos sem estampido.",
 date="31/12/2026",time="Horário do show a confirmar",city="Torres",venue="Praia Grande",
 service="Grátis. A prefeitura ainda não tinha fixado a hora do show.",source="https://www.osparalamas.com.br/evento/torres-rs/",sourceLabel="Agenda da banda",
 references=p(LM,RS,SESC),
 body=p("Torres escolheu bem. Os Paralamas do Sucesso têm refrão para três gerações, e a Praia Grande tem espaço para todas elas. O show é gratuito e a queima de fogos será sem estampido, o que os cães e os bebês agradecem.",
 "Falta uma informação. O horário da apresentação não estava fechado nas páginas da cidade e da banda. Antes de sair, veja a grade da noite nos canais da prefeitura.",
 "Quem ficar na praia encontra programa logo depois. A Estação Verão Sesc monta sua estrutura na Praia Grande de 2 de janeiro a 9 de fevereiro, com esporte, recreação e shows gratuitos. O circuito termina em março, na própria Torres, com Vitor Kley.")),
dict(id="capao",verao=True,title="Virada em Capão da Canoa",category="Capão da Canoa",headline="Pagode no Baronda",
 deck="A Turma do Pagode comanda a madrugada no Largo do Baronda. A festa oficial se espalha por cinco pontos do município.",
 date="31/12/2026",time="Shows a partir da 0h15",city="Capão da Canoa",venue="Largo do Baronda, beira-mar",
 service="Grátis. São 15 minutos de fogos antes dos shows. No Baronda tocam DJ Karine Larré e Turma do Pagode.",source="https://jplitoral.com.br/reveillon-em-capao-da-canoa-tera-atracoes-em-cinco-localidades/",sourceLabel="JP Litoral",
 references=p(LM),
 body=p("Em Capão a ordem é inversa à de quase todas as praias. Primeiro vêm os fogos, por 15 minutos. Só depois, a partir da 0h15, começam os shows.",
 "O palco principal fica no Largo do Baronda, com DJ Karine Larré e a Turma do Pagode. Outras localidades do município têm atrações próprias, uma boa saída para quem está em praia mais afastada e não quer pegar a avenida cheia.",
 "Se a ideia for jantar antes, reserve e confirme o cardápio da noite. No fim do caderno Verão há duas casas de Capão para começar a procura.")),
dict(id="tramandai",verao=True,title="Tramandaí na virada e em janeiro",category="Tramandaí",headline="Um mês inteiro na beira-mar",
 deck="A festa do dia 31 começa às 20h e emenda com a Estação Verão do Sesc e com dois dias de rock gaúcho na areia.",
 date="31/12/2026",time="A partir das 20h",city="Tramandaí",venue="Avenida Beira-Mar com Protásio Alves",
 service="Grátis. Fogos silenciosos lançados da plataforma. Robson Almeida, Carlos de Luka, Grupo Doce Desejo e Rodrigo Phel.",source="https://tramandai.rs.gov.br/evento/285",sourceLabel="Prefeitura de Tramandaí",
 references=p(SESC,"https://tcherock.com.br/",LM),
 body=p("Tramandaí começa cedo. Robson Almeida abre a noite às 20h, e a programação segue com Carlos de Luka, Grupo Doce Desejo e Rodrigo Phel. À meia-noite, os fogos saem da plataforma, sem barulho.",
 "No sábado, 2 de janeiro, o Sesc inaugura a Estação Verão na Avenida Beira Mar, 2.015. A abertura tem Grupo do Bola e o Palco RecreArte, e a estrutura fica até 9 de fevereiro com esporte e lazer gratuitos.",
 "Para quem gosta de guitarra, a data é 8 e 9 de janeiro. O Tchê Rock leva Pata de Elefante e Eternos Cascavelletes à beira-mar na sexta, e Acústicos & Valvulados e Alemão Ronaldo no sábado. O evento é aberto ao público, mas os horários ainda não tinham saído.")),
dict(id="harmonia",verao=True,title="Virada no Parque Harmonia",category="Porto Alegre",headline="Oito horas no Harmonia",
 deck="Para quem fica na capital, a virada é ao lado do Guaíba e mistura samba, pagode, rap e música gaúcha.",
 date="31/12/2026",time="Das 19h às 3h",city="Porto Alegre",venue="Parque Harmonia, Avenida Edvaldo Pereira Paiva, 63",
 service="Grátis. Imperadores do Samba, Dalaya, Tchê Guri, Projota e Os Travessos.",source=RS,sourceLabel="RS Notícias",
 references=p(LM),
 body=p("Nem todo mundo pega a freeway no dia 31. Porto Alegre faz a sua festa no Parque Harmonia, das 19h às 3h, com entrada gratuita.",
 "O elenco evita a monotonia. A Imperadores do Samba divide a noite com Dalaya, Tchê Guri, Projota e Os Travessos. É raro ver rap e tchê music no mesmo palco, e essa mistura é a melhor razão para ir.",
 "Chegue cedo e aproveite a orla antes da música. O parque fica a poucos passos do Guaíba, e o último pôr do sol do ano é de graça em qualquer cidade.")),
dict(id="corridas",verao=True,title="Corridas de verão no litoral norte",category="Esporte na areia",headline="A areia vira pista",
 deck="Tem corrida quase todo fim de semana até meados de março. A travessia mais famosa já esgotou, mas a etapa do dia 10, em Atlântida Sul, seguia com inscrições abertas.",
 date="10/01/2027",time="7h15",city="Atlântida Sul, Osório",venue="Circuito Sesc de Corridas, Av. Beira-Mar, entre os quiosques 3 e 4",
 service="3, 5 e 10 km, mais caminhada de 3 km. R$ 90 para o público geral, R$ 70 para comerciários e R$ 73,50 para empresários. Provas infantis de 1 e 2 km sem custo.",source=SESCC,sourceLabel="Correio do Imbé",
 references=p(CRS,"https://www.esportif.com.br/evento/ttt","https://www.maniadecorrida.com.br/2026/12/ttt-2027-esgota-inscricoes.html",PAL,"https://corridasderuars.com.br/local/torres/"),
 body=p("Quem corre na praia sabe que a melhor pista é a faixa molhada, logo depois que a onda volta. É nela que o litoral norte passa o verão em movimento, das provas de bairro à maior travessia do estado.",
 "A primeira do Circuito Sesc é no domingo, 10 de janeiro, às 7h15, em Atlântida Sul, praia de Osório vizinha a Xangri-lá. São 3, 5 e 10 quilômetros, além de uma caminhada de 3. As crianças correm 1 ou 2 quilômetros sem pagar.",
 "Uma semana depois vem a Travessia Torres Tramandaí, com 84,4 quilômetros de areia e cinco mil atletas. As inscrições acabaram em dezembro, então o programa é torcer. A chegada é na Barra de Imbé.",
 "Prefere correr sem sol? No dia 9 há 2 quilômetros em Tramandaí, às 19h, e no dia 16 a Imbé Night Run larga às 20h30. No dia 23, o Paleta Atlântida estreia a sua corrida à beira-mar, com 5 e 10 quilômetros. E em 14 de fevereiro o Running Day leva 5 e 10 quilômetros para Atlântida no fim da tarde, às 16h.")),
dict(id="paleta",verao=True,title="Paleta Atlântida",category="Xangri-lá",headline="Dez anos de brasa na areia",
 deck="O churrasco à beira-mar de Atlântida comemora uma década com cozinha à la carte, corrida e torneios na areia.",
 date="23/01/2027",time="A partir das 10h",city="Xangri-lá",venue="Beira-mar de Atlântida, entre a Av. Atlântida e a Rua Rio Divisa",
 service="Visita grátis, com cadastro. Trios de assadores e corrida têm inscrição paga.",source=PAL,sourceLabel="Litoral Mania",ticketUrl="https://ticket.paletaatlantida.com.br/e/xangrila-2027",
 references=p("https://poa24horas.com.br/noticias/2026/12/paleta-atlantida-anuncia-edicao-de-10-anos-com-novas-atracoes-e-parceria-com-a-opus/","https://jornaldacapital.com.br/jornal-da-capital/paleta-atlantida-celebra-10-anos-com-parceria-da-opus-e-novas-experiencias/"),
 body=p("A ideia é simples e muito gaúcha. Trios de assadores levam a paleta para a beira da praia, acendem o fogo e disputam quem faz melhor. Em dez anos, virou um dos dias mais concorridos do verão em Xangri-lá.",
 "Para quem não vai competir, a novidade é a área com serviço à la carte. Dá para passear entre as tendas, escolher e comer sem depender do trio de amigos.",
 "O esporte também cresceu. Além do futevôlei e do beach tennis, estreia uma corrida na areia, com 5 e 10 quilômetros. A entrada de visitantes é gratuita, mas exige cadastro no site do evento.")),
dict(id="planeta",verao=True,title="Planeta Atlântida",category="Xangri-lá",headline="Duas noites de Planeta",
 deck="Anitta, Jorge & Mateus, Luan Santana, Jão, Marina Sena, Dominguinho e Armandinho. O festival volta à SABA no fim de janeiro.",
 date="29 e 30/01/2027",time="Portões às 16h",city="Xangri-lá",venue="SABA, Atlântida",
 service="A partir de R$ 365 na última consulta, pela Uhuu. Classificação de 14 anos.",source="https://uhuu.com/evento/rs/xangri-la/planeta-atlantida-2027-17025",sourceLabel="Uhuu",
 references=p("https://jurua24horas.com/noticia/planeta-atlantida-anuncia-line-up-com-anitta-dominguinho-e-marina-sena"),
 body=p("Há quem marque as férias por ele. O Planeta Atlântida ocupa a SABA nas noites de sexta e sábado, 29 e 30 de janeiro, com portões abertos às 16h.",
 "O elenco anunciado vai de Anitta a Jorge & Mateus, passa por Luan Santana, Jão e Marina Sena e guarda lugar para o sotaque da casa, com Armandinho e a Fresno ao lado de Di Ferrero.",
 "Os ingressos estão na Uhuu e nas lojas Renner dos shoppings Iguatemi e Praia de Belas, em Porto Alegre. O preço muda por lote, então confira antes de decidir o dia. Para ir sem dirigir na volta, combine a carona com antecedência.")),
dict(id="guarita",verao=True,title="Parque da Guarita",category="Passeio em Torres",headline="A manhã é da Guarita",
 deck="Os paredões de rocha à beira do mar pedem de duas a três horas, sapato firme e disposição para subir.",
 date="Durante a temporada",time="Reserve de 2 a 3 horas",city="Torres",venue="Parque José Lutzenberger",
 service="Estacionamento interno pago. Respeite a sinalização das trilhas e confira as condições de acesso no dia.",source="https://passaporte.torres.rs.gov.br/locais/parque-da-guarita",sourceLabel="Guia de Torres",
 references=p("https://passaporte.torres.rs.gov.br/locais/parque-da-guarita"),
 body=p("Se houver um só passeio nestas férias, que seja este. O Parque da Guarita reúne as formações de rocha que dão nome a Torres, com o mar batendo embaixo e gramado em cima.",
 "O guia municipal recomenda de duas a três horas. A nossa sugestão é ir logo cedo, com a luz baixa e o estacionamento ainda vazio, e deixar a praia para depois.",
 "Siga a sinalização das trilhas e, com crianças, mão dada nos mirantes.")),
]
highlights=[
dict(id="parque-indaiatuba",title="De ônibus grátis ao Parque Ecológico",category="Indaiatuba",familia=True,
 deck="Aos domingos e feriados, os ônibus de Indaiatuba não cobram passagem. É um bom motivo para deixar o carro em casa e passar a manhã junto ao lago. Vale nos dias 27 de dezembro, 1º e 3 de janeiro.",
 date="Domingos e feriados",time="Consulte a linha",city="Indaiatuba",venue="Parque Ecológico",service="Tarifa Zero desde abril de 2026. A ciclovia e a pista de caminhada do parque ganharam 2,3 km revitalizados neste ano.",source=TAR,sourceLabel="Correio da Manhã"),
dict(id="sao-silvestre",title="São Silvestre, da calçada",category="São Paulo",
 deck="A 101ª edição sai e chega na Paulista. Nem precisa correr. A largada das cadeiras de rodas é às 7h25, a elite feminina sai às 7h40, a masculina às 8h05 e o pelotão geral às 8h08.",
 date="31/12/2026",time="A partir das 7h25",city="São Paulo",venue="Avenida Paulista",service="15 km. Grátis para assistir. Kits até 30/12 na Bienal, no Ibirapuera. A prova termina às 12h50.",source=SILV,sourceLabel="Percurso e bloqueios"),
dict(id="pinacoteca",title="Última chamada para Ismael Nery",category="São Paulo",
 deck="A mostra do pintor paraense fica na Pina Luz até 31 de janeiro. Paulo Pedro Leal sai antes, no dia 25. Aproveite que a Pinacoteca abre às segundas, quando quase todo museu fecha.",
 date="Até 31/01/2027",time="Qua a seg, 10h às 18h",city="São Paulo",venue="Pina Luz, Praça da Luz, 2",service="Entrada até 17h. Fecha às terças. Preço e funcionamento na virada devem ser conferidos no site.",source=PINA,sourceLabel="Pinacoteca"),
dict(id="museu-do-ipiranga",title="Domingo grátis no Ipiranga",category="São Paulo",familia=True,
 deck="Em janeiro o museu abre de graça em todos os domingos, em todas as quartas e na segunda, dia 25, aniversário da cidade. Nesses dias o ingresso é retirado na bilheteria, então chegue cedo.",
 date="3, 6, 10, 13, 17, 20, 24, 25, 27 e 31/01/2027",time="A partir das 10h",city="São Paulo",venue="Museu do Ipiranga, Rua dos Patriotas, 100",service="Fecha em 31/12, 1º/1, nas segundas 4, 11 e 18/1 e na terça 26/1. Nos dias grátis a bilheteria abre às 10h.",source=IPI,sourceLabel="Museu do Ipiranga"),
]
linha=dict(titulo="Dia 31, hora a hora",itens=[
 dict(hora="7h25",nome="Largam os cadeirantes",nota="Dubdogz toca desde as 7h"),dict(hora="8h08",nome="Pelotão geral da São Silvestre",nota="Elite sai às 7h40 e às 8h05",forte=True),
 dict(hora="13h",nome="Flavio Vitor",nota="Começa a festa"),dict(hora="14h30",nome="Frei Gilson",nota="Depois, Padre Marcelo Rossi às 15h45"),dict(hora="17h20",nome="Lauana Prado",nota="Sertanejo"),dict(hora="18h40",nome="Joelma",nota="Calypso"),
 dict(hora="20h",nome="Jão",nota="Pop"),dict(hora="22h",nome="Alcione",nota="Samba"),dict(hora="23h20",nome="Péricles e convidados",nota="Márcio Art, Salgadinho e Netinho de Paula"),dict(hora="0h",nome="Fogos silenciosos",nota="16 minutos",forte=True),dict(hora="1h40",nome="Baby do Brasil",nota="Encerramento")])
semana=dict(intro="O que dá para fazer de hoje até o primeiro domingo do ano.",dias=[
 dict(dia="26",nome="sábado",itens=[dict(nome="Presépio da família Curcio",nota="Peças que se mexem, na Sanasa de Campinas. Das 8h às 11h, grátis.",source=CUR),dict(nome="MASP até as 18h",nota="Três mostras em contagem regressiva.",source=MASP)]),
 dict(dia="27",nome="domingo",itens=[dict(nome="Parque Ecológico, com ônibus grátis",nota="Tarifa Zero em Indaiatuba.",source=TAR),dict(nome="Último dia do presépio",nota="Campinas, das 8h às 11h.",source=CUR)]),
 dict(dia="28",nome="segunda",itens=[dict(nome="Pinacoteca aberta",nota="Das 10h às 18h. É dos poucos museus que abrem às segundas.",source=PINA),dict(nome="Blockbuster sem fila de sábado",nota="Vingadores e Duna seguem em Indaiatuba.",source=TOPA)]),
 dict(dia="29",nome="terça",itens=[dict(nome="MASP de graça",nota="Das 10h às 20h, com reserva no site.",source=MASP),dict(nome="BTS ao vivo no cinema",nota="Transmissão da turnê Arirang no Topázio, Polo Shopping.",source=TOPA)]),
 dict(dia="30",nome="quarta",itens=[dict(nome="Angry Birds 3 antes da estreia",nota="Pré-estreia no Topázio, em Indaiatuba.",source=TOPA),dict(nome="Fim da retirada de kits",nota="São Silvestre, na Bienal do Ibirapuera.",source=SILV)]),
 dict(dia="31",nome="quinta",festa=True,itens=[dict(nome="Paulista o dia inteiro",nota="Corrida às 7h25, shows às 13h, fogos à meia-noite.",source=PREF),dict(nome="Réveillon no Indaiatuba Clube",nota="21h, noite espanhola com Banda Medley.",source="https://indaiatubaclube.com.br/social/noticias/594-reveillon-2027"),dict(nome="Praias do litoral gaúcho",nota="Paralamas em Torres, Turma do Pagode em Capão. Veja o caderno Verão.")]),
 dict(dia="1º",nome="sexta",itens=[dict(nome="Ônibus grátis",nota="Em São Paulo e em Indaiatuba.",source=PREF),dict(nome="Museus fechados",nota="MASP e Museu do Ipiranga não abrem. Fique com o parque.")]),
 dict(dia="2",nome="sábado",itens=[dict(nome="Começa a Copinha",nota="Final marcada para 25 de janeiro.",source=COP),dict(nome="MASP reabre",nota="Das 10h às 18h.",source=MASP)]),
 dict(dia="3",nome="domingo",itens=[dict(nome="Paulínia estreia na Copinha",nota="Paulinense x São José, 12h45. Avaí x Noroeste, 15h.",source="https://www.paulinianews.com.br/noticia/sc-paulinense-estreia-na-copinha-2027-contra-o-sao-jose-rs-dia-3-de-janeiro-jogando-em-casa"),dict(nome="Museu do Ipiranga de graça",nota="Retire o ingresso na bilheteria.",source=IPI)]),
])
disputa=dict(numero="16",titulo="O sábado mais disputado de janeiro",texto="No dia 16 a região tem samba, futebol, teatro e um reencontro histórico, todos com hora marcada. Dá para fazer dois. Três, só com helicóptero.",itens=[
 dict(hora="6h",nome="Travessia Torres Tramandaí",nota="A ultramaratona larga da divisa com Santa Catarina. Inscrições esgotadas, mas a praia é livre para torcer."),
 dict(hora="12h",nome="Feijão com Samba no Indaiatuba Clube",nota="Neguinho da Beija-Flor, Samba de Dandara e Mocidade Alegre. Convidados pagam R$ 330 no segundo lote."),
 dict(hora="20h",nome="Nany People em Campinas",nota="Segunda Chance, na Campanha de Popularização. 60 minutos, 16 anos."),
 dict(hora="20h30",nome="Primavera x Palmeiras",nota="Paulistão no Ítalo Mário Limongi, em Indaiatuba."),
 dict(hora="21h",nome="Lauryn Hill e Wyclef Jean",nota="Trinta anos de The Score, no Nubank Parque."),
])
def c(selo,mes,city,title,service,source,**k): return dict(selo=selo,mes=mes,city=city,title=title,service=service,source=source,**k)
regiao=dict(titulo="Perto de casa",intro="Campinas, Indaiatuba e vizinhança, da virada ao fim de janeiro.",itens=[
 c("30","30 e 31/12, 2/1","Valinhos","Réveillon Laroc","Três datas de música eletrônica na Rod. Dom Pedro I, km 118. Só para maiores de 18.","https://www.laroc.club/valinhos/agenda/reveillon/"),
 c("31","dezembro","Indaiatuba","Réveillon no Indaiatuba Clube","21h. Tema Espanha, Banda Medley e bufê de Alessandra Beltrame. Aberto a não associados.","https://indaiatubaclube.com.br/social/noticias/594-reveillon-2027"),
 c("4","a 22 de janeiro","Indaiatuba","Super Férias no SESI","De segunda a sexta, a partir das 13h. O tema é Estrelas em Campo. Consulte vagas e idades.",IND,familia=True),
 c("5","depois de 4/1","Campinas","Observatório Jean Nicolini","Volta do recesso após 4 de janeiro. Antes da pausa cobrava R$ 10, em dinheiro. Confirme dias e horários.","https://www.campinas.sp.gov.br/noticias/de-eclipses-a-superluas-veja-os-fenomenos-que-iluminaram-o-ceu-de-campinas-em-2026-156311",familia=True),
 c("8","janeiro","Campinas","Uma Noite no Museu","Jantar e atividades no MAAS, no Pico das Cabras, das 19h30 às 23h30. R$ 190 mais taxa. Repete no dia 22.","https://www.sympla.com.br/evento/uma-noite-no-museu-7a-edicao/3663367",familia=True),
 c("11","janeiro","Campinas","Vôlei Renata x Norde Vôlei","Superliga masculina no Ginásio do Taquaral, às 18h30.","https://voleirenata.com.br/campeonatos",familia=True),
 c("13","janeiro","Campinas","Guarani x Red Bull Bragantino","Estreia do Guarani em casa no Paulistão, às 19h.","https://www.band.com.br/esportes/futebol/campeonato-paulista/paulistao-2027-veja-tabela-datas-e-horarios-dos-jogos"),
 c("16","janeiro","Indaiatuba","24º Feijão com Samba","A partir das 12h. R$ 250 para associados e R$ 330 para convidados no segundo lote. 14 anos.","https://indaiatubaclube.com.br/social/noticias/591-24-feijao-com-samba-vem-ai"),
 c("21","a 24 de janeiro","Campinas","EP Games 2027","Videogame e cultura geek no Shopping Iguatemi, das 12h às 21h. A partir de R$ 26,27 na divulgação.","https://www.epgames.com.br/",familia=True),
 c("23","janeiro","Jaguariúna","Ensaios da Anitta","Red Eventos, portões às 14h. De R$ 250 a R$ 590 na Ingresse. 18 anos.","https://www.ingresse.com/ensaios-daanitta27campinas/"),
 c("30","janeiro","Indaiatuba","Renato Russo, uma noite para viver sua história","Tributo no The Hops. O horário ainda não aparecia na agenda.",IND),
])
def t(title,date,venue,service,source,elenco=None,**k): return dict(title=title,date=date,venue=venue,service=service,source=source,elenco=elenco,**k)
palco=dict(titulo="Em cena",intro="Teatro, dança e musicais em São Paulo. Os quatro últimos ainda vão estrear e já vendem ou anunciam ingressos.",
 nota="Quando o elenco não aparece aqui, é porque não constava nas páginas consultadas até 26 de dezembro.",itens=[
 t("Segunda Chance","Sextas, 8 a 29/1, 20h30","Teatro Mooca","A partir de R$ 60.",INF,"Com Nany People"),
 t("O Neguinho da Beija-Flor, o Musical","A partir de 7/1","Teatro Claro Mais SP","A história do intérprete que é a voz da Beija-Flor desde os anos 1970.","https://teatroclaromaissp.com.br/programacao"),
 t("Drácula, o Musical","Terças, 12/1 a 23/2","Teatro das Artes","Para quem prefere vampiro a férias na praia.",INF),
 t("Toc Toc","Sábados e domingos, 9/1 a 14/2, 17h","Teatro das Artes","Comédia passada na sala de espera de um psiquiatra.",INF),
 t("Água Fresca para Flores","Sábados e domingos, 9/1 a 28/2, 18h","Teatro UOL","Do romance de Valérie Perrin. A partir de R$ 75.",INF),
 t("Morra, Amor","8/1 a 28/2","Teatro UOL","Do romance de Ariana Harwicz. Confira dias e horários.",INF),
 t("Mande Notícias do Mundo de Lá","15 a 31/1","Teatro Renaissance","A partir de R$ 75.",INF),
 t("Anatomia Frozen","14/1 a 7/2","Teatro Arthur Azevedo","Grátis.",INF),
 t("15 Anos de Lamira","7/1 a 13/2","CCBB São Paulo","Dança e teatro. A partir de R$ 15.",INF),
 t("Edifício Solar","27/1 a 29/4","Teatro FAAP","Temporada longa, sem pressa.",INF),
 t("Gal, o Musical","Estreia em 12/2","Teatro Porto","O repertório de Gal Costa em cena.",MUS),
 t("O Diabo Veste Prada","Estreia em 25/2","Teatro Santander","Versão musical do filme.",MUS),
 t("Hadestown","Estreia em 4/3","Teatro Renault","O mito de Orfeu e Eurídice em ritmo de Nova Orleans.",MUS,"Com Rodrigo Lombardi, Amanda Vicente e Daniel Garcia"),
 t("Into the Woods","Estreia em 5/3","São Paulo","Os contos de fada de Stephen Sondheim. Confira o teatro.",MUS),
])
def z(title,quando,iso,venue,service,source,arte,linhas=None,**k): return dict(title=title,quando=quando,iso=iso,venue=venue,service=service,source=source,arte=arte,linhas=linhas,city="São Paulo",cartaz=True,date=quando,tema="Show",**k)
radar=[
 z("Levitation","23 jan","2027-01-23","Komplexo Tempo","Melvins, Osees e Boris",LAT,6,["Levi","tation"]),
 z("Geoff Tate","27 jan","2027-01-27","Teatro Bradesco","A voz original do Queensrÿche",LAT,3),
 z("Karol G","12 fev","2027-02-12","Pacaembu","Reggaeton de estádio",POP,1),
 z("Foo Fighters","20 fev","2027-02-20","MorumBIS","Ticketmaster",POP,2),
 z("Jack Johnson + Ben Harper","20 fev","2027-02-20","Nubank Parque","Eventim",POP,5,["Jack","Johnson","+ Ben","Harper"]),
 z("Placebo","20 fev","2027-02-20","Suhai Music Hall","Em Porto Alegre no dia 28",POP,7,foto=extra("placebo","Os dois integrantes do Placebo em retrato de divulgação","Placebo.",(.2,0,.8,1))),
 z("Laura Pausini","27 fev","2027-02-27","Pacaembu","Em Porto Alegre no dia 2/3",POP,4),
 z("Ludovico Einaudi","5 mar","2027-03-05","Vibra","Data extra. Dias 6 e 7 esgotados","https://istoe.com.br/ludovico-einaudi-anuncia-terceira-ultima-apresentacao-sao-paulo",7,["Ludo","vico","Einaudi"]),
 z("U2","16 mar","2027-03-16","MorumBIS","Dias 10, 12 e 14 esgotados. Confira se ainda há ingresso para o 16",POP,8),
 z("Lollapalooza","19 a 21 mar","2027-03-19","Interlagos","Três dias de festival",POP,1,["Lolla","palooza"]),
 z("Jão","27 mar","2027-03-27","Nubank Parque","Segunda data, 20h","https://www.eventim.com.br/event/jao-turne-memorias-postumas-nubank-parque-22198087/?inApp=true",6),
 z("Pixies","9 abr","2027-04-09","Espaço Unimed","Indie de primeira hora",POP,2),
 z("Deep Purple","17 abr","2027-04-17","Suhai Music Hall","Hard rock de origem",POP,5),
 z("Damien Rice","3 mai","2027-05-03","Sala São Paulo","Voz e violão numa sala de concerto",POP,3,["Damien","Rice"]),
 z("Santana","31 ago","2027-08-31","Nubank Parque","Abertura às 16h","https://www.eventim.com.br/event/santana-planet-of-free-will-global-tour-nubank-parque-22498574/",4),
 z("Alanis Morissette","19 nov","2027-11-19","Nubank Parque","Segunda data, 20h30","https://www.eventim.com.br/event/alanis-morissette-nubank-parque-22530238/?inApp=true",8,["Alanis","Moris","sette"]),
]
musica=dict(titulo="Compre antes que acabe",intro="Dezesseis shows que ainda dão tempo de planejar. Repare em 20 de fevereiro, quando Foo Fighters, Jack Johnson e Placebo tocam na mesma noite. Toque no cartaz para abrir a fonte.",
 jazz=dict(titulo="Janeiro é azul na Paulista",texto="O Blue Note fica no segundo andar do Conjunto Nacional e abre o ano com uma sequência boa para quem prefere mesa, luz baixa e som de perto. Todos começam às 20h.",source=BLUE,sourceLabel="Programação do Blue Note",itens=[
  dict(dia="5/1",nome="Dominic Miller",nota="Guitarrista e parceiro de Sting"),dict(dia="6/1",nome="Indiana Nomma",nota="Divas do jazz"),dict(dia="7/1",nome="Jay Vaquer",nota="Voz e piano"),dict(dia="15/1",nome="Otto",nota="Acústico"),dict(dia="22/1",nome="Mark Lambert",nota="Tributo a Marvin Gaye e Al Green"),dict(dia="28/1",nome="MusicMan Jazz",nota="Tributo a Milton Nascimento, 50 anos de Geraes")]))
def m(title,prazo,texto,service,source,**k): return dict(title=title,prazo=prazo,texto=texto,service=service,source=source,**k)
museus=dict(titulo="Na parede",intro="Exposições por ordem de despedida. A primeira da lista é a que você não deve adiar.",itens=[
 m("Paulo Pedro Leal","Até 25 de janeiro","Individual do pintor carioca, conhecido por naufrágios, batalhas e cenas de rua.","Pina Luz, Praça da Luz, 2. Qua a seg, 10h às 18h.",PINA),
 m("Fernando Lemos","Até 7 de fevereiro","Fotografia do artista luso-brasileiro, que passou pelo surrealismo.","IMS Paulista. Consulte horários de fim de ano.",LAT),
 m("Luana Vitra","Até 7 de março","Artista mineira que trabalha com ferro e outros minerais.","Pina Luz, Praça da Luz, 2.",PINA),
 m("Ara Güler","Até 7 de março","O fotógrafo que deu rosto a Istambul.","IMS Paulista.",LAT),
 m("Beatriz Milhazes","Até 14 de março","Cor em camadas, para ver de longe e depois de perto.","Pina Estação.",PINA),
 m("Diálogos com Nam June Paik","Até 14 de março e 18 de abril","O pioneiro da videoarte na conversa com outros artistas. São duas mostras, com prazos diferentes.","Pina Contemporânea.",PINA,familia=True),
 m("Jesús Soto","Até 4 de abril","Arte cinética. A obra muda quando você anda.","MASP. Terças grátis, com reserva.",MASP,familia=True),
 m("As Sete Voltas do Tamanduateí","Até 18 de julho","O rio que a cidade escondeu, contado por artistas.","Sesc Parque Dom Pedro II. Grátis. Ter a sáb 9h30 às 19h30, dom até 17h30.","https://www.sescsp.org.br/editorial/sesc-parque-dom-pedro-ii-celebra-inauguracao-com-mais-de-80-atividades-gratuitas/"),
 m("Museu Catavento","Permanente","Ciência para mexer com as mãos, num palácio do começo do século 20.","Ter a dom, 9h às 17h. R$ 20, grátis às terças. Confira os dias de festa.","https://www.museucatavento.org.br/horarios-e-precos",familia=True),
])
def g(title,iso,time,venue,city,service,source,**k): return dict(title=title,iso=iso,date=iso[8:]+"/"+iso[5:7]+"/"+iso[:4],time=time,venue=venue,city=city,service=service,source=source,tema="Esporte",**k)
sports=[
 g("Paulinense x São José","2027-01-03","12h45","Copinha","Paulínia","Avaí x Noroeste joga em seguida, às 15h.","https://www.paulinianews.com.br/noticia/sc-paulinense-estreia-na-copinha-2027-contra-o-sao-jose-rs-dia-3-de-janeiro-jogando-em-casa"),
 g("Cosmopolitano x Madureira","2027-01-04","12h45","Copinha, Estádio Thelmo de Almeida","Cosmópolis","Remo x Água Santa vem às 15h.",COP),
 g("Paulinense x Noroeste","2027-01-06","12h45","Copinha","Paulínia","Segunda rodada do grupo 16.","https://www.diariodepaulinia.com.br/2026/12/copinha-paulinense-estreia-na-copinha.html"),
 g("Paulinense x Avaí","2027-01-09","15h","Copinha","Paulínia","Fecha a primeira fase na cidade.","https://www.diariodepaulinia.com.br/2026/12/copinha-paulinense-estreia-na-copinha.html"),
 g("Primavera x Botafogo","2027-01-10","17h","Paulistão, Ítalo Mário Limongi","Indaiatuba","Primeira partida em casa no ano do centenário.",PRI),
 g("Vôlei Renata x Norde Vôlei","2027-01-11","18h30","Superliga, Ginásio do Taquaral","Campinas","Ingressos pelo link na tabela do clube.","https://voleirenata.com.br/campeonatos"),
 g("Final da Copinha","2027-01-25","Horário a confirmar","Aniversário de São Paulo","São Paulo","128 clubes começam. Sobram dois.",COP),
 g("Primavera x Capivariano","2027-01-30","18h30","Paulistão, Ítalo Mário Limongi","Indaiatuba","Reta final da primeira fase.",PRI),
 g("Travessia Torres Tramandaí","2027-01-16","Ultra às 6h, maratona às 7h","Ponte do Passo de Torres até a Barra de Imbé","Torres","Inscrições esgotadas. Para torcer, a chegada na Barra de Imbé é o melhor ponto.","https://www.esportif.com.br/evento/ttt",verao=True),
]
sports.sort(key=lambda r:r["iso"])
def f(title,date,venue,service,source,**k): return dict(title=title,date=date,venue=venue,service=service,source=source,city=k.pop("city","Indaiatuba"),tema="Cinema",**k)
cinema=[
 f("Vingadores, Doutor Destino","Em cartaz","Topázio, Indaiatuba","Heróis e um vilão à altura. Horários na página do cinema.",TOPA),
 f("Duna, Parte Três","Em cartaz","Topázio, Indaiatuba","Paul Atreides já é imperador e paga o preço disso.",TOPA),
 f("BTS ao vivo de Jacarta","29/12","Topázio, Polo Shopping","Transmissão do show da turnê Arirang.",TOPA),
 f("Angry Birds 3","Pré-estreia em 30/12","Topázio, Polo Shopping","Animação para abrir a temporada de férias.",TOPA,familia=True),
 f("Cinco Júlias","Estreou em 24/12","Circuito, confira a sala","De Matheus Souza, com Jade Picon, Ayomi Domenica e Sanny Feijó.",ADO,city="São Paulo"),
 f("Victor, como Hugo","Estreou em 24/12","Circuito, confira a sala","De Pascal Bonitzer, com Fabrice Luchini e Chiara Mastroianni.",ADO,city="São Paulo"),
 f("Covarde","Estreia em 31/12","Circuito, confira a sala","O novo filme de Lukas Dhont, diretor de Close.",ADO,city="São Paulo"),
 f("Scarlet","Estreia em 31/12","Circuito, confira a sala","Animação de Mamoru Hosoda, para quem já cresceu.",ADO,city="São Paulo"),
 dict(title="Retrospectiva Aki Kaurismäki",iso="2027-01-14",selo="14/1",date="14 a 27/01/2027",time="14 a 27 de janeiro",venue="Cinemateca Capitólio",city="Porto Alegre",service="O humor seco do finlandês volta em sala de rua.",source="https://prefeitura.poa.br/smc/noticias/encerramento-do-ano-na-cinemateca-capitolio-tem-classicos-e-retrospectiva-de-filmes",verao=True,calendario=True,tema="Cinema"),
]
def v(title,palco,service,source,**k): return dict(title=title,palco=palco,service=service,source=source,**k)
veraoBloco=dict(titulo="Mar aberto",intro="Do Mampituba ao Guaíba, a virada, os festivais, as corridas na areia, as mesas e um passeio que vale acordar cedo.",
 tituloViradas="E também na virada",introViradas="Outras três festas da orla, para comparar antes de escolher.",viradas=[
 v("Arroio do Sal","Banda Mazah e convidados","Praça do Mar, a partir das 21h. Grátis.","https://arroiodosal.rs.gov.br/2026/12/07/banda-mazah-sera-a-atracao-do-show-da-virada-2027-em-arroio-do-sal/",foto=extra("mazah","Integrantes da Banda Mazah","Banda Mazah.",(.18,0,.82,1),500)),
 v("Xangri-lá","Dubdogz","Privilège Sul, das 23h às 9h. Ingressos na Sympla, 18 anos. A dupla toca de manhã na Paulista e à noite aqui.","https://www.sympla.com.br/evento/rEveillon-privilege-sul--2027/3336842",foto=extra("dubdogz","A dupla Dubdogz","Dubdogz.",(.2,0,.8,1),500)),
 v("Cassino","Show de drones","Na praia de Rio Grande, para quem está mais ao sul. Confira horário e acesso.",RS)],
 tituloCalendario="Até a Páscoa e depois",introCalendario="Os grandes programas do litoral e da capital, em ordem de data.",
 tituloMesas="Depois da praia, a mesa",introMesas="Sete endereços entre Xangri-lá e Torres. Confirme o horário, que muda na temporada.")
def cc(dia,nome,nota,source=CRS): return dict(dia=dia,nome=nome,nota=nota,source=source)
veraoBloco["corridas"]=dict(titulo="Correr no litoral",intro="Doze datas para pôr na agenda, da rústica de bairro à maratona. Confirme percurso e inscrição com a organização.",itens=[
 cc("3/1","Abertura de Temporada","Tramandaí, 6h."),cc("9/1","Corrida 6 Anos by Joy","Tramandaí, 19h. 2 km.","https://corridasderuars.com.br/evento/corrida-6-anos-by-joy/"),
 cc("10/1","Circuito Sesc, 1ª etapa","Atlântida Sul, em Osório, 7h15. 3, 5 e 10 km.",SESCC),cc("16/1","Travessia Torres Tramandaí","Largada em Torres, 6h. Inscrições esgotadas.","https://www.esportif.com.br/evento/ttt"),
 cc("16/1","Imbé Night Run","Imbé, 20h30. 2 e 5 km.","https://corridasderuars.com.br/evento/5-imbe-night-run/"),cc("17/1","Rústica Colorada do Litoral","Tramandaí, 6h."),
 cc("23/1","Paleta Atlântida Run","Atlântida, 6h. 5 e 10 km.","https://corridasderuars.com.br/evento/paleta-atlantida-run/"),cc("24/1","Rústica Tricolor","Tramandaí, 7h. 3, 5 e 10 km, com prova infantil.","https://brasilquecorre.com/riograndedosul"),
 cc("31/1","Day Run Tramandaí","Tramandaí, 8h."),cc("14/2","Running Day Oficial Brasil","Atlântida, 16h. 5 e 10 km.","https://corridasderuars.com.br/evento/running-day-oficial-brasil/"),
 cc("14/2","Rústica do 42º BPM","Capão da Canoa, 7h."),cc("14/3","Maratona Internacional de Torres","Torres, 5h30.","https://corridasderuars.com.br/local/torres/")])
def k(title,iso,time,venue,city,service,source,**x): return dict(title=title,iso=iso,date=x.pop("date",iso[8:]+"/"+iso[5:7]+"/"+iso[:4]),time=time,venue=venue,city=city,service=service,source=source,verao=True,calendario=x.pop("calendario",True),tema=x.pop("tema","Show"),**x)
praia=[
 k("Estação Verão Sesc","2027-01-02","2 de janeiro a 9 de fevereiro","Av. Beira Mar e Praia Grande","Tramandaí e Torres","Esporte, recreação e shows. Grátis.",SESC),
 k("Tchê Rock na Beira-Mar","2027-01-08","Sexta e sábado","Beira-mar","Tramandaí","Pata de Elefante, Eternos Cascavelletes, Acústicos & Valvulados e Alemão Ronaldo. Aberto ao público.","https://tcherock.com.br/"),
 k("Golden Era Brasil","2027-01-21","21h","Auditório Araújo Vianna","Porto Alegre","Cacife Clandestino e Cartel MCs.",ARA+"programacao/golden-era-brasil/"),
 k("O que é IA","2027-01-22","20h","SABA, Atlântida","Xangri-lá","Palestra no clube. Acesso e valores ainda não divulgados.","https://saba-rs.com.br/agenda-saba/",tema="Palestra"),
 k("Paleta Atlântida","2027-01-23","A partir das 10h","Beira-mar de Atlântida","Xangri-lá","Dez anos do churrasco na areia. Visita grátis com cadastro.","https://paletaatlantida.com.br/xangri-la-2027",tema="Gastronomia",calendario=False),
 k("The Wailers e Pato Banton","2027-01-28","21h","Auditório Araújo Vianna","Porto Alegre","Dois shows completos de reggae.",ARA+"programacao/summer-reggae-the-wailers-pato-banton/"),
 k("Planeta Atlântida","2027-01-29","Dias 29 e 30, portões às 16h","SABA, Atlântida","Xangri-lá","Anitta, Luan Santana, Jão, Jorge & Mateus, Marina Sena, Armandinho e Fresno com Di Ferrero. A partir de R$ 365.","https://uhuu.com/evento/rs/xangri-la/planeta-atlantida-2027-17025",calendario=False),
 k("Sarau de Poesias","2027-02-17","Dia 17 às 15h, dia 19 às 18h","UCS Torres e Lagoa do Violão","Torres","Com Zuleica Marasca Klauck. Grátis, com inscrição.","https://www.ucs.br/site/eventos/sarau-de-poesias-encontro-cultural-e-artistico/",tema="Literatura"),
 k("Placebo","2027-02-28","20h","Auditório Araújo Vianna","Porto Alegre","A turnê RE:CREATED fora do circuito de estádios.",ARA+"programacao/placebo/"),
 k("Laura Pausini","2027-03-02","Confira o horário","Auditório Araújo Vianna","Porto Alegre","Uma casa menor do que a de São Paulo.",ARA),
 k("Pitty","2027-03-20","Confira o horário","Auditório Araújo Vianna","Porto Alegre","Rock no fim do verão.",ARA),
 k("Europe","2027-04-13","Confira o horário","Auditório Araújo Vianna","Porto Alegre","Sim, eles tocam The Final Countdown.",ARA),
 k("Festival de Balonismo","2027-04-21","21 a 25 de abril","Parque do Balonismo","Torres","37ª edição. Voos dependem do tempo.","https://passaporte.torres.rs.gov.br/eventos/festival-internacional-de-balonismo-2027?idioma=pt-BR",tema="Festival",foto=extra("baloes","Balões coloridos em voo sobre a água, em Torres","Festival de Balonismo. Arquivo de edição anterior.")),
]
def w(title,city,body,source,**k): return dict(title=title,city=city,body=body,source=source,tipo="gastronomia",verao=True,**k)
routes=[
 w("Bottega del Mare","Atlântida, Av. Central, 1.830","Polvo e vieiras na brasa e massas para dividir. Jantar das 19h às 23h30, com reserva no site.","https://www.bottegadelmare.com.br/atlantida"),
 w("Cantina Pastasciutta","Atlântida, Ramblas","Massa depois de uma volta no calçadão. Abre todos os dias na temporada.","https://pastasciutta.com.br/nossas-casas/cantina-pastasciutta-atlantida/"),
 w("Petiskos","Capão da Canoa, Av. Paraguassú","Camarão crocante, moranga recheada e vinho sem pressa. Tem opções vegetarianas.","https://vivaors.com.br/lugares/petiskos-bar-e-restaurante"),
 w("Milenium","Capão da Canoa, centro","Linguado, merluza e um risoto de pesto com polvo que rende para dois.","https://vivaors.com.br/lugares/4e80d81f-434a-4b1e-ae41-9b767cb890d7"),
 w("Local Coffee Molhes","Torres, Rua Egídio Michaelsen, 222","Café antes da caminhada pelos molhes. Das 7h30 às 18h30, com extensão até as 20h no verão.","https://passaporte.torres.rs.gov.br/parceiros/local-coffee-molhes?idioma=pt-BR"),
 w("Restaurante Souza","Torres, Rua Egídio Michaelsen, 231","Peixe às margens do Mampituba, com mesas externas e brinquedoteca.","https://passaporte.torres.rs.gov.br/parceiros/restaurante-souza?idioma=pt-BR"),
 w("Cantinho do Pescador","Torres, Av. Beira Rio, 210","Frutos do mar o dia inteiro, das 11h à meia-noite.","https://passaporte.torres.rs.gov.br/parceiros/restaurante-cantinho-do-pescador?idioma=pt-BR",foto=extra("pescador","Espetinhos de camarão servidos em abacaxi","Prato do Cantinho do Pescador.")),
]
# ---------- lista completa ----------
ONDE={"São Paulo":"São Paulo","Campinas":"Campinas","Indaiatuba":"Indaiatuba","Porto Alegre":"Porto Alegre"}
PRAIA={"Imbé","Atlântida Sul","Torres","Tramandaí","Xangri-lá","Capão da Canoa","Arroio do Sal","Tramandaí e Torres"}
def periodo(i): return "Até 3 de janeiro" if i<="2027-01-03" else "De 4 a 17 de janeiro" if i<="2027-01-17" else "De 18 a 31 de janeiro" if i<="2027-01-31" else "De fevereiro em diante"
def onde(x): return ONDE.get(x) or ("Litoral gaúcho" if x in PRAIA else "Região de Campinas")
lista=[]
def L(title,iso,time,venue,city,source,tema,service="",selo=None,mes=False,**x):
    lista.append(dict(title=title,iso=iso,date=iso,time=time,venue=venue,city=city,source=source,tema=tema,service=service,onde=onde(city),period="Em cartaz por várias semanas" if mes else periodo(iso),**({"selo":selo} if selo else {}),**({"fim":True} if x.get("fim") else {}),**({"verao":True} if onde(city)=="Litoral gaúcho" or x.get("verao") else {})))
L("Presépio da família Curcio","2026-12-26","26 e 27/12, 8h às 11h","Sanasa","Campinas",CUR,"Família grátis",selo="26/12")
L("BTS ao vivo de Jacarta","2026-12-29","No cinema","Topázio, Polo Shopping","Indaiatuba",TOPA,"Cinema show")
L("Angry Birds 3, pré-estreia","2026-12-30","Horário no site","Topázio, Polo Shopping","Indaiatuba",TOPA,"Cinema família")
L("Réveillon Laroc","2026-12-30","30 e 31/12 e 2/1","Rod. Dom Pedro I, km 118","Valinhos","https://www.laroc.club/valinhos/agenda/reveillon/","Festa eletrônica")
L("São Silvestre","2026-12-31","7h25","Avenida Paulista","São Paulo",SILV,"Esporte grátis corrida")
L("Réveillon na Paulista","2026-12-31","13h","Avenida Paulista","São Paulo",PREF,"Show grátis virada")
L("Réveillon no Indaiatuba Clube","2026-12-31","21h","Indaiatuba Clube","Indaiatuba","https://indaiatubaclube.com.br/social/noticias/594-reveillon-2027","Festa virada")
L("Réveillon Blue Note","2026-12-31","20h","Conjunto Nacional","São Paulo","https://bluenotesp.com/shows/reveillon-2027/","Jazz festa virada")
L("Os Paralamas do Sucesso","2026-12-31","Horário a confirmar","Praia Grande","Torres","https://www.osparalamas.com.br/evento/torres-rs/","Show rock grátis virada")
L("Turma do Pagode","2026-12-31","A partir da 0h15","Largo do Baronda","Capão da Canoa","https://jplitoral.com.br/reveillon-em-capao-da-canoa-tera-atracoes-em-cinco-localidades/","Show pagode grátis virada")
L("Virada na plataforma","2026-12-31","20h","Avenida Beira-Mar","Tramandaí","https://tramandai.rs.gov.br/evento/285","Show grátis virada")
L("Banda Mazah","2026-12-31","21h","Praça do Mar","Arroio do Sal","https://arroiodosal.rs.gov.br/2026/12/07/banda-mazah-sera-a-atracao-do-show-da-virada-2027-em-arroio-do-sal/","Show grátis virada")
L("Dubdogz","2026-12-31","23h","Privilège Sul","Xangri-lá","https://www.sympla.com.br/evento/rEveillon-privilege-sul--2027/3336842","Festa eletrônica virada")
L("Virada no Parque Harmonia","2026-12-31","19h às 3h","Parque Harmonia","Porto Alegre",RS,"Show grátis virada",verao=True)
L("Museu do Ipiranga de graça","2027-01-03","Todos os domingos e quartas de janeiro","Museu do Ipiranga","São Paulo",IPI,"Museu família grátis")
for r in [x for x in regiao["itens"] if x["title"] not in ("Réveillon Laroc","Réveillon no Indaiatuba Clube","Observatório Jean Nicolini","Vôlei Renata x Norde Vôlei")]:
    iso="2027-01-"+r["selo"].zfill(2); L(r["title"],iso,"",r["service"].split(".")[0],r["city"],r["source"],"Festa família show esporte",r["service"])
L("Ensaios técnicos das escolas de samba","2027-01-08","8 a 24 de janeiro","Sambódromo do Anhembi","São Paulo",LAT,"Samba carnaval grátis")
for tt,iso,h,ve,te in [("O Andante","2027-01-08","Abertura","Campanha de Popularização","Teatro"),("Pinóquio","2027-01-09","14h","Teatro Castro Mendes","Teatro família infantil"),("Sonho de uma Noite de Verão","2027-01-10","Comédia nordestina","Campanha de Popularização","Teatro"),("Eu Acho que Vi o Lobo","2027-01-10","14h","Campanha de Popularização","Teatro família infantil"),("Lugar Nenhum","2027-01-14","20h","Campanha de Popularização","Teatro"),("Travessia","2027-01-15","Circo","Campanha de Popularização","Circo família"),("Segunda Chance, com Nany People","2027-01-16","20h","Campanha de Popularização","Teatro comédia"),("NTU","2027-01-16","Dança","Campanha de Popularização","Dança"),("O Auto da Compadecida","2027-01-17","Teatro","Campanha de Popularização","Teatro família"),("Tropicália","2027-01-22","Teatro","Campanha de Popularização","Teatro música"),("Os 3 Porquinhos","2027-01-23","14h","Campanha de Popularização","Teatro família infantil"),("Grease","2027-01-24","Musical","Campanha de Popularização","Teatro musical família")]:
    L(tt,iso,h,ve,"Campinas",CAMP,te)
L("Avatar","2027-01-10","Confira o horário","Carioca Club","São Paulo",LAT,"Show metal")
L("Lauryn Hill e Wyclef Jean","2027-01-16","21h, portões às 15h","Nubank Parque","São Paulo","https://www.livenation.com.br/event/ms-lauryn-hill-and-wyclef-jean-celebrate-30-years-of-fugees-the-score-sao-paulo-tickets-edp1715900","Show hip hop")
L("Rush, segunda noite","2027-01-26","Dia 24 esgotado","Nubank Parque","São Paulo",POP,"Show rock")
L("Ney Matogrosso","2027-01-30","19h","Nubank Parque","São Paulo",LAT,"Show MPB")
L("Pitbull","2027-01-31","Confira o horário","Nubank Parque","São Paulo",LAT,"Show pop")
L("Ensaios da Anitta","2027-01-31","Confira o horário","Pacaembu","São Paulo",LAT,"Show pop carnaval")
for j in musica["jazz"]["itens"]: d,_=j["dia"].split("/"); L(j["nome"],"2027-01-"+d.zfill(2),"20h","Blue Note","São Paulo",BLUE,"Jazz blues show")
for r in radar: L(r["title"],r["iso"],r["service"],r["venue"],"São Paulo",r["source"],"Show")
for tt,iso,sel in [("Segunda Chance","2027-01-08","8/1"),("O Neguinho da Beija-Flor, o Musical","2027-01-07","7/1"),("Drácula, o Musical","2027-01-12","12/1"),("Toc Toc","2027-01-09","9/1"),("Água Fresca para Flores","2027-01-09","9/1"),("Morra, Amor","2027-01-08","8/1"),("Mande Notícias do Mundo de Lá","2027-01-15","15/1"),("Anatomia Frozen","2027-01-14","14/1"),("15 Anos de Lamira","2027-01-07","7/1"),("Edifício Solar","2027-01-27","27/1"),("Gal, o Musical","2027-02-12",None),("O Diabo Veste Prada","2027-02-25",None),("Hadestown","2027-03-04",None),("Into the Woods","2027-03-05",None)]:
    r=next(x for x in palco["itens"] if x["title"]==tt); L(tt,iso,r["date"],r["venue"],"São Paulo",r["source"],"Teatro musical dança" if "Musical" in tt or "Lamira" in tt else "Teatro",r["service"],selo=sel,mes=bool(sel))
for r in museus["itens"]: L(r["title"],"2026-12-26",r["prazo"],r["service"].split(".")[0],"São Paulo",r["source"],"Museu exposição arte"+(" família ciência" if r.get("familia") else ""),r["service"],selo="em cartaz",mes=True,fim=True)
L("Histórias latino-americanas","2026-12-26","Até 31 de janeiro","MASP","São Paulo",MASP,"Museu exposição arte",selo="em cartaz",mes=True,fim=True)
L("Ismael Nery","2026-12-26","Até 31 de janeiro","Pina Luz","São Paulo",PINA,"Museu exposição arte",selo="em cartaz",mes=True,fim=True)
for r in sports:
    L(r["title"],r["iso"],r["time"],r["venue"],r["city"],r["source"],"Esporte futebol" if not r.get("verao") else "Esporte corrida")
L("Primavera x Palmeiras","2027-01-16","20h30","Paulistão, Ítalo Mário Limongi","Indaiatuba",PRI,"Esporte futebol")
L("Primavera x Guarani","2027-02-14","20h30","Paulistão, Ítalo Mário Limongi","Indaiatuba",PRI,"Esporte futebol")
for r in praia+[x for x in cinema if x.get("verao")]:
    L(r["title"],r["iso"],r["time"],r["venue"],r["city"],r["source"],r["tema"],r["service"],verao=True)
for c_ in veraoBloco["corridas"]["itens"]:
    if c_["nome"].startswith("Travessia"): continue
    d_,m_=c_["dia"].split("/"); lugar=c_["nota"].split(",")[0].replace("Atlântida Sul","Atlântida Sul"); cid={"Atlântida":"Xangri-lá"}.get(lugar,lugar)
    L(c_["nome"],f"2027-{int(m_):02d}-{int(d_):02d}",c_["nota"].split(", ",1)[1].rstrip("."),"Corrida",cid,c_["source"],"Esporte corrida rústica")
L("Teto no NUY","2027-01-09","Confira o horário","NUY, Av. Central, 2.060","Xangri-lá","https://www.vibeindex.com.br/events/xangri-la-rs","Show trap")
L("Esbórnia Atlântida","2027-01-16","Confira o horário","NUY, Av. Central, 2.060","Xangri-lá","https://www.vibeindex.com.br/events/xangri-la-rs","Festa open bar")
vistos=set(); 
for r in lista:
    ch=(r["title"],r["iso"],r["city"]); assert ch not in vistos,ch; vistos.add(ch)
# itens de calendario do Verao vivem fora da lista para nao repetir na pagina
extras=[dict(r,onde=onde(r["city"]),period=periodo(r["iso"])) for r in praia]
lista=[r for r in lista if not any(r["title"]==e["title"] and r["iso"]==e["iso"] for e in extras)]+extras

email=dict(previa="A Paulista do dia 31 hora a hora, o Palmeiras em Indaiatuba e o caderno Verão com a virada no litoral gaúcho.",data="26 de dezembro de 2026 · Da virada ao fim de janeiro",
 semana=[dict(quando="dom 27",nome="Presépio da família Curcio",nota="Último dia, na Sanasa de Campinas, das 8h às 11h. Grátis."),dict(quando="ter 29",nome="MASP de graça",nota="Das 10h às 20h, com reserva no site."),dict(quando="qua 30",nome="Angry Birds 3",nota="Pré-estreia no Topázio, em Indaiatuba."),dict(quando="qui 31",nome="São Silvestre e Réveillon",nota="Corrida às 7h25, shows desde as 13h, fogos à meia-noite."),dict(quando="dom 3",nome="Copinha em Paulínia",nota="Paulinense x São José, 12h45.")],
 ingressos=[dict(quando="16 jan",nome="Lauryn Hill e Wyclef Jean",nota="Nubank Parque"),dict(quando="26 jan",nome="Rush",nota="Nubank Parque. O dia 24 esgotou"),dict(quando="20 fev",nome="Foo Fighters, Jack Johnson ou Placebo",nota="Três shows na mesma noite em São Paulo"),dict(quando="5 mar",nome="Ludovico Einaudi",nota="Vibra. Data extra, as outras duas esgotaram"),dict(quando="3 mai",nome="Damien Rice",nota="Sala São Paulo")],
 praia=[dict(quando="31/12",nome="Capão da Canoa",nota="Turma do Pagode no Baronda, depois dos fogos"),dict(quando="31/12",nome="Tramandaí e Porto Alegre",nota="Beira-mar desde as 20h, Harmonia desde as 19h"),dict(quando="8/1",nome="Tchê Rock na Beira-Mar",nota="Tramandaí, sexta e sábado"),dict(quando="10/1",nome="Circuito Sesc de Corridas",nota="Atlântida Sul, 7h15. 3, 5 e 10 km"),dict(quando="23/1",nome="Paleta Atlântida",nota="Dez anos do churrasco na areia")])

def sha(x): return hashlib.sha256(x.read_bytes()).hexdigest()
def foto(row,destaque=False):
    ident=row["id"]; chave,rec,alt,ctx=FOTOS[ident]
    if chave[0]=="@":
        ac=ACERVO[chave[1:]]; arq0=R/A19/ac[0]; mm=dict(autor=ac[1],licenca="",licenca_url="",original=ac[3],pagina=ac[2],arquivo=ac[0],sha256=sha(arq0))
    else: mm=META[chave]; arq0=R/f"claude/fotos/img/{chave}.jpg"; mm.setdefault("arquivo",chave)
    im=Image.open(arq0).convert("RGB"); W,H=im.size
    im=im.crop((int(rec[0]*W),int(rec[1]*H),int(rec[2]*W),int(rec[3]*H))); im.thumbnail((1500,1500),Image.LANCZOS)
    arq=E/"assets"/(ident+".jpg"); im.save(arq,"JPEG",quality=80,optimize=True,progressive=True)
    autor=mm["autor"].replace("Photograph by ","").replace(" ( www.mikepeel.net ).","").replace("Wilfredo Rodríguez (Wilfredor)","Wilfredo Rodríguez")
    h=sha(arq); rel=f"assets/{ident}.jpg"
    u=dict(id=ident,kind="photo",subject=row["title"],subject_specific=True,depicts=alt,context=ctx,source_url=mm["original"],source_key=("acervo:" if chave[0]=="@" else "divulgacao:" if mm.get("divulgacao") else "commons:")+mm["arquivo"],source_page_url=mm["pagina"],source_file=rel,final_file=rel,source_sha256=h,final_sha256=h,
      sources=list(dict.fromkeys([row["source"]]+row.get("references",[]))),checked_at=D,**{"class":"event"},service=" · ".join(row[x] for x in("date","time","venue","service")),credit=autor+(", "+mm["licenca"].replace("Public domain","domínio público") if mm["licenca"] not in ("","divulgacao") else ""),
      license=mm["licenca"],license_url=mm.get("licenca_url",""),crop=list(rec),original_sha256=mm["sha256"],venue_photo=True,venue_is_subject=True,archive=True,archive_reason="Fotografia de arquivo, identificada na legenda. Não representa o evento futuro.")
    if not destaque: u["page"]=f"materias/{ident}/index.html"
    row.update(editionId="EC-"+D,checkedAt=D,editorialStatus="PUBLISHED",type="evento",**{"class":"event"})
    row["image"]=dict(file=rel,sourceUrl=mm["original"],sourceKey=u["source_key"],sourceSha256=h,finalSha256=h,credit=u["credit"],license=mm["licenca"])
    if not destaque: row["relativeUrl"]=f"./materias/{ident}/"
    return u
ordem=['paulista','primavera','campanha','estadio','masp','torres','corridas','capao','paleta','tramandai','guarita','planeta','harmonia']; features.sort(key=lambda r:ordem.index(r['id']))
units=[foto(r) for r in features]; hl=[foto(r,True) for r in highlights]
meta=dict(brand="ENTRESSALA",id="EC-"+D,editionId="EC-"+D,date=D,title="Da virada ao fim de janeiro",status="PUBLISHED",publicUrl=f"https://primeira-fila-revista.pages.dev/edicoes/{D}/",checkedAt=D,praca="São Paulo, Campinas, Indaiatuba e litoral gaúcho",
 lugares=["Indaiatuba","Campinas","Região de Campinas","São Paulo","Litoral gaúcho","Porto Alegre"],features=features,news=[],highlights=highlights,agenda=lista,cinema=cinema,sports=sports,radar=radar,routes=routes,
 linha=linha,semana=semana,disputa=disputa,regiao=regiao,palco=palco,musica=musica,museus=museus,veraoBloco=veraoBloco,email=email,
 materiasBloco=dict(titulo="Em primeiro plano",intro="Quatro histórias para começar o ano, uma delas no quintal de casa."),destaquesBloco=dict(titulo="Vale a saída",intro="Programas de graça ou quase, para um dia sem ingresso na mão."),
 esporte=dict(titulo="Arquibancada",intro="A Copinha passa por Paulínia e Cosmópolis, e o Paulistão chega a Indaiatuba."),cinemaBloco=dict(titulo="Sala escura",intro="O que já está em cartaz em Indaiatuba e o que estreia na virada."),
 movies=[],qaPending=[])
packet=dict(version="entressala-cor05-v1",id="EC-"+D,channel="revista",edition_manifest=f"dados/edicao-{D}.json",index="index.html",cover_id="paulista",units=units)
visual=dict(version="entressala-cor09-v2",template_version="entressala-editorial-template-v1",id="EC-"+D,highlights=hl,email_units={x:True for x in("paulista","primavera","estadio","campanha","torres","planeta")})
def grava(pth,o): pth.write_text(json.dumps(o,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
grava(E/f"dados/edicao-{D}.json",meta); grava(E/"editorial_gate.json",packet); grava(E/"visual_gate.json",visual)
txt=json.dumps(meta,ensure_ascii=False); assert "—" not in txt and "–" not in txt
print(len(lista),"itens na lista;",len(features),"materias;",len(highlights),"destaques;",len(radar),"cartazes")
