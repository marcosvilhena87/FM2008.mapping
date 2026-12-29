# Fase 14.5.8 — PLAYER_INJURY

## Escopo e reprodução

Amostra PE32 do FM 8.0.2 v1, build privada 52395, base 0x00400000.
SHA-256 `157f484be2ead4ab27006d1002c2c666a7228197b88b14c8d026e76f31b1d62d`.
`py -3 -m tools.injury_rtti "C:\caminho\fm.exe"` confere o hash e lê RTTI
sem executar a imagem. As tabelas e os endereços abaixo pertencem a essa imagem.
As builds 44497, 48774 e 52512 conservam seus leitores existentes. A nova
API rejeita essas três antes da leitura. Faltam imagens e amostras equivalentes.

## Ciclo de vida

O localizador completo MSVC em vftable−4 aponta para PLAYER_INJURY nas
duas vistas. A hierarquia inclui STREAMABLE, WRITEABLE e READABLE.
0x5297C0 constrói a instância vazia com referências nulas, +20 igual a
0xFF e +23/+24 zerados. 0xC897C0 cria a instância com dados de entrada.
0x5298BE passa 0x68 ao alocador de objetos. O último SI_SHORT_DATE termina
em +103. 0x529830 corrige this em −4 e segue para 0x529840. Esse destrutor
chama 0xC89340 e condicionalmente devolve o objeto ao alocador via 0xF56250.
O encadeamento não autoriza remover entradas diretamente.

0xC893B0 e 0xC89480 leem e escrevem a referência ao tipo, SHORT_FIXTURE,
a data, os dois prazos, +21 a +24 e uma referência adicional. A leitura
de +12 depende da versão do fluxo em 0xC8944B. O campo +20 não aparece
nessa sequência. 0xC89610 resolve +8 e +12 por rotinas distintas.

## Layout em bytes

I é a base completa. O vetor da lista de lesões em [B+48]+16 contém
ponteiros de quatro bytes. Sua contagem fica em [B+48]+20. B é a base
esportiva. Person fica em B+236 para jogadores comuns e B+292 para
[híbridos vinculados](player-hybrid-52395.md). A associação decorre da
lista do jogador. A referência I+12 não foi assumida como proprietário.

| Offset em I | Leitura | Evidência |
| --- | --- | --- |
| 0 e 4 | 0x129ACC4 e 0x129ACB8 | Vistas primária e secundária, sempre verificadas juntas |
| 8 | INJURY* | Tipo de catálogo, independente do episódio |
| 12 | Referência opcional | API compara com Player e Person sem seguir referência desconhecida |
| 16 e 18 | Dois Int16 | Primeiro prazo e duração em dias |
| 20 a 24 | Cinco bytes | +23 seleciona um ramo de cálculo, demais significados pendentes |
| 25 a 27 | Não interpretados | Sem atribuição |
| 28 a 95 | SHORT_FIXTURE | Vistas 0x129ACAC e 0x129ACA0, inclui outra data em I+36 |
| 96 a 103 | SI_SHORT_DATE | 0x154E4C0, dia ordinal zero em +100 e ano em +102 |

O construtor de INJURY em 0xC29390 instala cinco tabelas em +0 até +16.
O método 0x1096C90 retorna a chave +20. 0xC8964B usa o índice +24.
Os dois STRING em +28 e +44 são lidos como textos candidatos. Confirmar
a ordem e o idioma na interface. Nenhum texto é inventado quando ausente.

## Datas, gravidade e opções de atendimento

0xC89937 calcula a diferença de datas armazenada em +18. A primeira data
pode ser ajustada durante a construção. 0xC89977 copia a data de referência
para +96. 0xC89790 e 0xC89760 somam respectivamente +16 e +18 à data via
0xF49020. A API informa marcos de calendário. O fim é uma projeção. Dias
restantes negativos sinalizam data passada. A disponibilidade para partida
ou treino depende de regras ainda não comprovadas.

Nesse construtor +16 deriva da duração multiplicada pelo byte assinado
INJURY+73 e por 0,01. Se a diferença exceder 30 dias, +16 recebe +18−30.
O leitor usa os prazos armazenados. 0xC89730 testa duração >= 30 e
0xC89AE0 compara a distância ao primeiro marco com três dias. 0x6616FF
e 0x661709 usam os dois predicados separadamente. São critérios observados,
sem classificação clínica ou autorização de atividade atribuída.

0xD07120 consulta I+23 em um dos caminhos. 0x658D03 a 0x658D47 pedem
quatro previsões com códigos 2, 1, 4, 8. Os pares brutos em type_ranges
estão em ordem de memória. Cada par contém base e acréscimo, antes de
ajustes como os fatores 0,7 e 1,3 em 0xD07249 e 0xD07263.

| Ramo | Base em INJURY | Acréscimo |
| --- | ---: | ---: |
| Padrão, inclusive 1 | +76 | +78 |
| 2 | +80 | +82 |
| 4 | +84 | +86 |
| 8 | +88 | +90 |

Não há correspondência comprovada entre esses códigos e nomes de tratamentos.
Para identificar cada um, confrontar as previsões e a decisão exibida no jogo
antes e depois da escolha. Para restrições, comparar permissão de treino e
escalação em datas próximas aos dois marcos, separando suspensões concomitantes.

## API e comparação dinâmica

```python
from src.fm2008.injury import PlayerInjurySnapshot
snapshot = PlayerInjurySnapshot.from_id(mem, index, 120517)
for injury in snapshot.injuries:
    print(injury.labels, injury.start, injury.first_date, injury.projected_end)
```

A captura é imutável, verifica limites, assinatura dupla, tipos, sobreposição
e releitura dos blocos. Uma falha estrutural rejeita a ficha inteira. Uma
lista válida vazia retorna tupla vazia. Não há escrita ou chamada nativa.

O reteste do operador em 05/03/2007 confirmou pela CLI uma lesão e uma
suspensão para 120517. A coleta anterior verificou tipos e contagens de
377 lesões, sem armazenar os detalhes de cada objeto. No mesmo save pausado:

```powershell
py -3 -m tools.injury_probe --all --save lesoes_2007-03-05.json
```

O arquivo é criado sem sobrescrever. O console limita a saída a cinco
erros e dois exemplos. O relatório completo guarda todas as fichas positivas
e os erros. Para casos individuais usar `--ids 352 838 120517 736495 20`.
A referência inclui 7.226 jogadores, 6.796 pares 0/0 incluindo híbridos,
374 pares 1/0, 53 pares 0/1 e três pares 1/1. baseline_totals_match compara
totais e integridade. example_mismatches compara os oito exemplos disponíveis.
Nenhum dos testes comprova equivalência individual dos 377 episódios.
A coleta detalhada está analisada abaixo. Faltam os controles visuais.

## Auditoria da coleta 518d96b — 05/03/2007

O JSON do operador contém 377 fichas positivas de jogadores comuns, com
377 IDs distintos e uma lesão por ficha. O resumo registra 7.226 tentativas,
zero erros, a distribuição esperada e concordância nos oito exemplos.
As fichas negativas não foram exportadas. Todos os registros detalhados
usaram a vista primária e os dois textos estavam preenchidos.

Para cada registro, o recálculo de início + prazo inicial, início + duração,
fim projetado − data da partida e duração >= 30 reproduziu os quatro campos
da API. Isso verifica a aritmética, ainda sem referência independente da
interface. Duração de 3 a 570 dias, mediana 25. Restavam de 0 a 417 dias,
mediana 11. Havia 168 durações de 30 dias ou mais e 22 registros com fim
projetado no próprio dia. Nenhum primeiro marco ultrapassou o fim.

| Código +23 | Registros | Duração mediana em dias | Pelo menos 30 dias |
| ---: | ---: | ---: | ---: |
| 1 | 260 | 21 | 87 |
| 2 | 90 | 68,5 | 81 |
| 8 | 27 | 11 | 0 |

O modo 8 coincidiu exatamente com virose (11), constipação (9) e síndrome
gripal (7), e com os 27 prazos iguais. Não houve modo 4. Não se pode
inferir a eficácia de um tratamento comparando grupos de lesões diferentes.
Os bytes +20 e +24 ficaram zerados. +21 igual a 0, +22 igual a 1 e intervalo
exato de 30 dias coincidiram nos mesmos 19 casos, todos com início em 2006.
O intervalo de 36 dias do jogador 1394640715 (204 e 240) impede generalizar
o limite observado no construtor a todos os episódios.

As 65 chaves produziram 65 combinações estáveis de índice, textos, percentual
e faixas. Há 62 primeiros textos distintos. Entorse na tibiotársica abrange
as chaves 6 e 7 (37 e 25 casos), perna com hematomas 20 e 34, perna partida
22 e 35. A chave 84, hérnia, tem índice 77. Preservar a chave e o índice
separadamente. Não derivar a chave do nome ou da posição no catálogo.

A referência +12 foi nula 370 vezes. As sete restantes tinham +21 igual a
1 e não correspondiam à própria base Player ou Person. A revisão seguinte
compara o valor com o índice local e revalida os slots Player e Person
encontrados. A saída contém candidatos do índice, sem inferir autoria da
lesão ou seguir ponteiros desconhecidos. Um mesmo endereço pode aparecer
como slot e como entidade. A lista vazia indica ausência de correspondência.

```powershell
py -3 -m tools.injury_probe --refs --ids 302464 315333 315548 2107887 8835192 19000626 19016051
```

Somente o resumo agregado foi incorporado à documentação. O JSON de origem
permanece fora do repositório.

## Referência I+12 — coleta 18fe1d2 de 05/03/2007

As sete referências não nulas coincidiram com slots distintos do vetor
Person. Em cinco, o mesmo endereço também é a vista Person de um jogador
comum indexado. Cada par de candidatos descreve uma única referência.

| Jogador lesionado | Tipo | Slot Person | ID de jogador associado no índice |
| ---: | ---: | ---: | ---: |
| 302464 | 44 | 7613 | 19025016 |
| 315333 | 32 | 4562 | 3300637 |
| 315548 | 18 | 16205 | — |
| 2107887 | 32 | 16663 | — |
| 8835192 | 7 | 3942 | 2110798 |
| 19000626 | 6 | 5632 | 6900073 |
| 19016051 | 23 | 6972 | 19010155 |

A rotina 0xC89629 encaminha I+12 para 0xC21110, que resolve a referência
via catálogo em +0x38. O cruzamento sustenta Person como destino nesta
amostra. A função da pessoa no episódio permanece desconhecida.

Repetir o comando --refs acima para ativar resolve_refs=True. A leitura
opcional exige slot Person único, fora da cauda, e revalida o vetor.
PERSON_TABLES reúne as cinco vftables consecutivas de P até P+16, obtidas
pelos Complete Object Locators da imagem 52395. Exemplo de ACTUAL_PLAYER
em 0xCBA0BC, com P=B+236. Para VIRTUAL_PLAYER, 0xCE842A instala a tabela
em P=B+44. Esses são exemplos de assinaturas, sem classificar previamente
os dois slots. Se a assinatura completa for desconhecida, a saída preserva
o slot com classe e ID nulos. O nome só é apresentado após conferir um
jogador comum já indexado, seu slot, ID e referências de nome. A classe
não implica responsabilidade pela lesão. Nenhum endereço é exportado.

## Resultado de 925e5bd em 05/03/2007

A consulta de sete episódios retornou sete IDs, sem erros. Os slots 7613,
4562, 3942, 5632 e 6972 confirmaram ACTUAL_PLAYER com os IDs da tabela.
Os demais são VIRTUAL_PLAYER.

| Jogador lesionado | Slot Person | ID virtual |
| ---: | ---: | ---: |
| 315548 | 16205 | 1394642502 |
| 2107887 | 16663 | 2000000228 |

O valor histórico outro em ref_12 significa endereço distinto do próprio
Player e Person. A classificação da outra pessoa está em related_person.
A amostra confirma outro jogador nos sete casos. Não permite atribuir a
causa da lesão, uma falta ou uma sanção ao jogador referenciado.

### VIRTUAL_PLAYER na 52395

0xC3B58F solicita 0x4C bytes. O construtor 0xCE8390 chama 0xC8FCD0 para
PERSON em B+44, instala a vftable 0x15B0E64 e a vbtable 0x15B10B0 em B+4
com valores −4 e 40. O ID fica em B+64. P+44 já fica fora da alocação.
Não usar os campos de nome de ACTUAL_PLAYER na própria vista virtual.

0xCE7C1E e 0xCE8330 consultam B+12. O diagnóstico compara esse campo ao
índice de equipes e revalida slot, tipo, ID e proprietário. Trata-se de
um vínculo candidato da sessão, sem prova de equipe na data da lesão.
0xCE7BD0 e 0x90E320 testam o ID do objeto em B+16. Em 0x90E393 há alocação
de 500 bytes seguida de 0xCB9FF0. O índice circular volta a zero ao atingir
200 em 0x90E3E4. O leitor não chama essas rotinas. Somente aceita o nome
de uma cópia já existente com assinatura ACTUAL_PLAYER e ID coincidente.
indexed_name continua reservado ao índice. cached_name é evidência separada.
Nulo ou ID divergente não invalida a identidade virtual e não autoriza
atribuir o nome presente no buffer. A coleta inicial não verificou B+12
nem B+16. Reteste somente dos dois casos com a partida pausada:

```powershell
py -3 -m tools.injury_probe --refs --ids 315548 2107887
```

## Reteste de 208ccfa e hipótese sobre SHORT_FIXTURE

Em 05/03/2007, os dois vínculos virtuais passaram pela verificação de ID
do objeto em cache e pela validação da equipe da sessão, sem erros.

| ID lesionado | ID virtual | Nome no cache | Equipe atual | ID Team |
| ---: | ---: | --- | --- | ---: |
| 315548 | 1394642502 | Manoel Ferreira | América FC (RJ) | 900996 |
| 2107887 | 2000000228 | Jayme Rodrigues do Nascimento | Americano FC (RJ) | 104887 |

A ausência de indexed_name é esperada para os dois virtuais. As sete
pessoas da coleta já têm classe, ID e nome observados. Não atribuir
autoria do incidente, posição em campo ou vínculo histórico a partir disso.

A partir da base F = I+28, 0xCFF150 lê a data em F+8. Em 0xCFF1F0,
F+52 e F+56 passam por 0xC1CF70. A rotina de saída em 0xCFECA0 usa
0xC38680 para ambos. O diagnóstico --refs testa os dois valores contra
o índice de equipes sem seguir endereços desconhecidos e compara a data
com o início da lesão. side_52 e side_56 contêm estado, ID e nome do índice.
A ordem mandante/visitante permanece desconhecida. virtual_team_match só
compara os endereços de equipe quando ambos os lados são distintos e
validados e existe equipe virtual indexada. Nulo indica falta de evidência.
A equipe atual pode ter mudado. Para os sete IDs, repetir o comando --refs
acima e conferir a partida correspondente na interface, se disponível.

## Reteste febd8de — SHORT_FIXTURE em 05/03/2007

Sete datas iguais ao início do episódio, 14 referências indexadas e
seis combinações distintas de data e par ordenado de IDs Team.

| ID lesionado | Data de 2007 | F+52 | F+56 |
| ---: | --- | --- | --- |
| 302464 e 8835192 | 10/02 | 323 Fluminense | 316 Botafogo |
| 315333 | 24/01 | 316 Botafogo | 339 Vasco |
| 315548 | 04/03 | 301247 Cabofriense | 900996 América RJ |
| 2107887 | 04/02 | 323 Fluminense | 104887 Americano RJ |
| 19000626 | 17/02 | 1394631315 Flamengo | 1394631329 Palmeiras |
| 19016051 | 28/02 | 1394631316 Flamengo | 1394631318 Fluminense |

Nos dois casos de VIRTUAL_PLAYER, a equipe da sessão corresponde a F+56.
Não inferir mando, autoria, escalação ou categoria pelo nome do clube.
O JSON anterior mostra +21 igual a 1 em 98 episódios. Sete têm referência
a outra pessoa e 91 não têm. Os outros 279 episódios têm referência nula.

Para comparar os quatro grupos na mesma partida pausada:

```powershell
py -3 -m tools.injury_probe --all --fixtures --save partidas_2007-03-05.json
```

O console mostra grupos e casos, e o arquivo preserva as fichas positivas.
both conta datas coincidentes com duas equipes distintas indexadas.
current compara os elencos atuais por base Player e, para virtuais, o Team
associado. 52 e 56 identificam offsets em SHORT_FIXTURE. Lista vazia indica
ausência nos dois elencos consultados. Nulo indica evidência insuficiente.
opposite só é calculado se cada pessoa corresponder a um lado único.
Erros de elenco aparecem por caso, separados das falhas da captura inicial.
A comparação histórica exige o relatório da partida ou evento equivalente.

## Comparação integral de 0b270f4 na 52395

Resumo de console do operador em 05/03/2007. A varredura de 7.226 atletas
encontrou 377 episódios, zero erros e concordância nos oito controles.

| +21 | +12 | Episódios | Mesma data | Duas equipes distintas | Ambos |
| ---: | --- | ---: | ---: | ---: | ---: |
| 0 | nulo | 19 | 0 | 0 | 0 |
| 1 | nulo | 91 | 91 | 91 | 91 |
| 1 | outro | 7 | 7 | 7 | 7 |
| 2 | nulo | 260 | 0 | 0 | 0 |

Com resolve_refs=True, Injury.origin_code expõe +21 e Injury.match_context
retorna partida_associada para código 1 com as duas confirmações. Retorna
revisar se apenas um dos critérios (código 1 ou confirmação conjunta) está
presente, indeterminado sem ambos e None sem consulta da partida. Os 279
episódios dos códigos 0 e 2 não distinguem treino, doença ou outra origem.
Não usar a presença de +12 como requisito de associação a uma partida.

Os cinco pares localizados estavam em lados opostos na sessão, sempre com
lesionado em F+52 e relacionado em F+56. O relacionado 2110798 não apareceu
nos dois elencos do episódio 8835192. O lesionado 19000626 não apareceu nos
dois elencos do próprio episódio. Os dois resultados continuam inconclusivos.
A nova opção de diagnóstico complementar em --fixtures busca os ausentes
nos demais elencos por endereço Player exato. other_current separa o ID da
equipe do proprietário e informa falhas de leitura. Uma equipe da mesma
instituição não equivale à equipe histórica. Não há inferência de autoria.

```powershell
py -3 -m tools.injury_probe --fixtures --ids 8835192 19000626
```

## Reteste 4451ef3 — equipes distintas e proprietários

Em 05/03/2007, 5.193 equipes foram verificadas sem falhas de leitura.
O relacionado 2110798 do episódio 8835192 estava no Team 1394631305,
Botafogo FR, proprietário clube 316. O lado F+56 do episódio é o Team
316. No episódio 19000626, o próprio lesionado estava no Team 1394631316,
CR Flamengo, proprietário clube 322. F+52 é o Team 1394631315.
São vínculos compatíveis pelos nomes. Os IDs dos proprietários dos lados
históricos não constavam do resumo anterior. Não igualar Team e Club
por coincidência numérica nem deduzir mudança de categoria.

A nova saída inclui owners por lado (tipo de proprietário, ID lido em
[Team+56]+20 e código bruto Team+60), related_id e current_club_sides.
O cálculo por clube exige dois clubes distintos. Na ausência de equipe
exata, a busca complementar precisa estar sem erros e apontar para um
único clube. O resultado não altera current.opposite e não determina
escalação, lance ou responsabilidade. Repetir a consulta dos dois IDs
acima para conferir os proprietários. Os outros cinco casos já tinham
evidência no nível de equipe.

## Reteste 53b088b e atribuição nativa de I+12 e I+21

Em 05/03/2007, 5.193 equipes lidas e zero falhas. Os dois resultados
current.opposite continuam nulos. Em current_club_sides, o lesionado
corresponde a F+52 e a outra pessoa a F+56 nos dois episódios.

| Episódio | Team da partida e tipo | Team da sessão e tipo | Proprietário confirmado |
| --- | --- | --- | --- |
| 8835192, relacionado 2110798 | 316 (0) | 1394631305 (1) | Botafogo 316 |
| 19000626, lesionado 19000626 | 1394631315 (1) | 1394631316 (18) | Flamengo 322 |

O seletor TeamChoice associa 18 à chave 8003 (Sub20) e usa a chave
genérica 8007 para 1. A comparação de proprietários não demonstra
transferência nem participação efetiva no dia da partida. Em conjunto,
cinco casos têm correspondência direta de Team e dois complementares
de Club. Nenhum dos sete identifica por si só o autor de uma falta.

### Fluxo da imagem 52395

A ferramenta injury_rtti confere as tabelas 0x15329A0 (INJURY_MANAGER,
derivado de PROCESS) e 0x15328F4 (vetor de FINISHED_MATCH_INJURY*).
0x7D5FBA instala o vetor no gestor +0x3C. 0x7D5E73 lê a contagem
em +0x44 e 0x7D5E8B obtém cada elemento. No caminho que chega a
0x7D5EC3, o gestor chama 0x7D4530. Com retorno e referência não nulos,
0x7D5ECC lê o campo +12 do elemento da partida encerrada e 0x7D5ED3
copia esse valor para PLAYER_INJURY+12. O papel do participante depende
do código que alimentou o elemento anterior. A cópia não atribui culpa.

Injury.origin_path e o JSON distinguem o ramo indicado por I+21 da
corroboração independente em match_context.

| Código | origin_path | Evidência na imagem e na amostra |
| --- | --- | --- |
| 0 | inicializacao | 0xC8998E grava zero no construtor 0xC897C0 chamado em 0x7D43EF. 19 episódios. Não data a criação do save. |
| 1 | com_partida | 0x7D46D2 chama 0xD8EC60 para preencher F e 0x7D46E0 grava 1. 98 episódios corroborados. |
| 2 | sem_contexto_de_partida | Na ausência de um dos argumentos, 0x7D4718 grava 0xFF em F+60 e 0x7D471C grava 2. 260 episódios, incluindo 27 doenças do modo 8. |
| Outro | desconhecido | O código bruto permanece disponível. |

0xD8ECC0 grava em F+52 a equipe passada à rotina. 0xD8ECD0 compara
essa equipe com o primeiro lado da partida e seleciona o outro para
F+56 em 0xD8ECD9 ou 0xD8ED19. A ordem é relativa à equipe passada,
sem indicação automática de mando. O ramo de inicialização não é prova
de lesão anterior ao início do save. O ramo 2 não identifica treino.
A classificação foi reaplicada aos 377 códigos já exportados.

## FINISHED_MATCH_INJURY na imagem 52395

Execute `py -3 -m tools.finished_match_injury "caminho\fm.exe"` na raiz.
A auditoria offline verifica o SHA-256, RTTI do vetor, 35 destinos de
chamadas diretas e quatro métodos virtuais. O fluxo de dados abaixo
resulta da leitura das instruções. Os testes sintéticos não reproduzem
o motor completo. Não extrapolar endereços para os outros perfis.

### Participantes e evento do motor

Dos cinco CALL diretos identificados para 0xB46AE0, quatro passam zero
no segundo argumento (0x6D6CA3, 0xBAF248, 0xBB4B72 e 0xBB4C20).
Em 0xBAD75D, EDI vem de [[ESI+0x7C]+índice*4+0x5E8]. ESI chama
0xB28810 com EDI e, se o resultado for não nulo, 0xBAD7A0 chama
0xB46AE0 com ECX=EDI e argumento 2=ESI. Assim, EDI é o alvo da
rotina de lesão e ESI é o participante que executa a ação nesse ramo.
Não há comprovação de infração, intenção ou culpa disciplinar.

Os nove locais de chamada de 0xB322E0 em 0xB46AE0 encaminham esse
participante como argumento 3. A rotina marca alvo+0xBB7, exige
[alvo+0x93C] e usa 0x6D7820 sobre a subestrutura +0x938 para obter
[[participante+0x93C]+0x18]. Na ausência do participante ou da referência
interna passa -1. Em 0xB32348 chama 0xAD6760 no motor [alvo+0x74].

Contador em motor+0x5F468. Inicialização de 100 posições em 0xADC211.
Evento em motor+0x5F46C+20*i. O limite de 100 no leitor é defensivo.
O escritor observado incrementa a contagem sem checagem local visível.

| Offset decimal | Evento de 20 bytes | Entrada transitória de 16 bytes |
| --- | --- | --- |
| +0 | Não interpretado | Player do lesionado, virtual +0x2A4 de Person |
| +4 | Não interpretado | Índice retornado por 0x7C9B00 |
| +8 | Índice Person do alvo | Ponteiro Team |
| +12 | Índice Person relacionado ou -1 | Ponteiro Person relacionado ou zero |
| +16 | Código usado na seleção do tipo | Fora da entrada |
| +17 | Valor de comparação assinado | Fora da entrada |

0x7CD170 percorre os lados e atletas. O trecho 0x7CD434–0x7CD4F8
verifica o modo, a marca +0xBB7 e o índice do alvo. Retém a última
ocorrência no empate pelo maior +17 e exige valor acima de 10.
Ainda existem filtros para código 7, limiares 35 e 70 e sorteios.
select_event recebe apenas os eventos ocupados e termina antes desses
filtros. Não equiparar +17 à duração em dias ou ao diagnóstico final.

### Construção e consumo

O nome vem do RTTI do contêiner, sem vtable própria identificada no
elemento. Há duas inicializações em linha com alocação de 0x10 bytes.

* 0x7CD5F3–0x7CD64D usa 0xC21650 em 0x7CD5EA para resolver um índice
  não negativo, grava os quatro campos e insere no vetor do gestor +0x3C.
* 0xAB0D72 chama 0x7CA2E0. Em 0x7CA348–0x7CA398 a equipe vem da
  virtual +0x18C e o quarto campo recebe zero diretamente.

Ressalva de proveniência. Em 0x7CD1AF o zero em [ESP+0x2C] corresponde
a [ESP+0x38] após três PUSH. A gravação de 0x7CD21C ocorre com um PUSH
adicional e corresponde a +0x34. Em 0x7CD5E2 um índice negativo salta
a resolução e a gravação de 0x7CD5EF. 0x7CD61B volta a ler +0x38.
Os retornos do laço em 0x7CD665 e na passagem de lado não mostram
reinicialização por atleta. Há risco de reutilização da última referência
resolvida na mesma chamada. Para comprovar, comparar dois eventos aceitos
na ordem de processamento, primeiro com índice válido e depois com -1,
com as duas entradas da fila antes do consumo. Nenhuma ocorrência desse
efeito foi demonstrada nos sete registros persistentes.

Em 0x8A6C12/0x8A6C26 e 0x8A713D/0x8A7151 a coleta precede o consumo.
0x7D5E20 percorre a fila em ordem inversa, confere Player e equipe e,
com [partida+8] válido, chama 0x7D4530. Este caminho usa o construtor
vazio 0x5297C0 (zera +12 em 0x52981A), instala o tipo em +8,
preenche o contexto em +28 via 0xD8EC60 e retorna a instância em
0x7D51D6 no caminho de sucesso. 0x7D5ED3 copia a referência quando
ambos são não nulos. O caminho de remoção 0x7D5ED6 também pode ser
alcançado sem criação. A virtual +0x0C do vetor chama 0xC26D80,
que delega a +0x34 (0x4C93D0) a liberação e limpeza do ponteiro.
Não conservar endereços da fila após consumo.

Os sete casos associados a clubes adversários são compatíveis com esse
fluxo. A API mantém a descrição neutra de pessoa relacionada. Os dados
de 05/03/2007 não incluem a fila transitória nem o evento original.

## Seleção em 0x7C9B00 e recálculo de prazos

Escopo 52395. Os offsets abaixo estão em decimal. E é o evento de
20 bytes, T é INJURY e I é PLAYER_INJURY. E+16 e E+17 são bytes.
I+16 e I+18 são contagens distintas em dias, cada uma com dois bytes.

### Da intensidade à faixa elegível

0x7CD4A0 escolhe o último máximo de E+17 para o alvo e exige >10.
E+16 segue como categoria. Para 7, 0x408820 exige virtual +0x168 >=15.
0x7CD528–0x7CD5D1 calcula a faixa inclusiva de T+69. R(n) indica o
resultado de 0xF56800 com limite n. Probabilidades nominais pressupõem
sorteio uniforme, condicionadas à chegada ao ramo.

| E+17 | R(5) zero, cerca de 20% | Demais, cerca de 80% |
| --- | --- | --- |
| 11–34 | 4 a 5 sem R(5) | 4 a 5 sem R(5) |
| 35–69 | 3 | 4 a 5 |
| 70–127 | 1 a 2 | 3 |

Em 11–34, se os bytes +37 e +47 da linha de participante forem
respectivamente não zero e zero, só R(4)=0 prossegue. Para +47
assinado <=0 ambos os limites são elevados a pelo menos 4.
A escala sugere faixas menores para impactos maiores. Não determina
o número de dias. O evento original não consta da coleta persistente.

### Seleção ponderada

Chamadas diretas em 0x7CA33D, 0x7CD5D1 e 0x7D4593. Argumentos são
categoria, mínimo, máximo, Player e sinalizador de contexto. O caminho
de partida usa 1 e a alternativa genérica em 0x7D4593 usa 0.
-2 encerra com -1 e -1 aceita qualquer categoria elegível.
0xC21B40 e 0xC21710 percorrem o catálogo. São excluídos nulos,
T+57 igual a 12, chaves 77 a 83 (inclui 0xD155A0), T+65 igual a 3
com sinalizador ativo, categoria incompatível e peso T+60 zero.
O retorno de sucesso é T+24, índice, distinto da chave T+20.

0xD157D0 usa peso base float32 T+60. Na faixa de parâmetros usuais:

1. A fração residual é 100 menos as partes não negativas de T+70
   e T+71. Virtual +0x168 >=15 seleciona T+70 se não negativo.
   Virtual +0x19C >=15 seleciona T+71 se não negativo e tem precedência.
   Na tabela Player e na híbrida, 0xCBA2A0 e 0xCBA370 consultam índices
   0 e 13 via +0x18. Não atribuir nomes pelos índices isoladamente.
2. Multiplicar a base pela fração percentual. Se T+66=1, multiplicar
   por 2 quando o byte da virtual +0x88 excede 28 ou por 0,3 nos demais casos.
3. Usar T+64 por cento com sinalizador ativo ou seu complemento sem ele.
   Se 0xCAED60 e 0xCAED90 identificaram a mesma entrada e categoria,
   0x7C9C46 soma 1 absoluto ao peso.
4. Filtrar a faixa T+69. Acumular em float32 na ordem do catálogo.
   Sortear R(trunc(total × 100000)) × 0,00001. Vence o primeiro acumulado
   estritamente maior. Sem vencedor retorna -1. O modelo recebe sorteios
   externos e aproxima a aritmética x87. Não reproduz o estado do jogo.

### Duração e atendimento

0x7D4AE2 grava a duração inicial. 0x7D4AE6–0x7D4B32 aplica T+73 e
limita a diferença pelo fator 2/9 no ramo observado. Pode haver nova
gravação após a decisão de atendimento. Na via de recálculo, 0xD07510
usa os retornos A e B das virtuais +4 e +0x6C do objeto obtido por
+0x2B0. Para A de 0 a 200 e B de 0 a 20:

    fator = 100 - limitar(((A // 2) * 5 * B) // 100, 1, 99)
    D = base + (acréscimo * fator) // 100

| Modo I+23 | Gravação | Base e acréscimo | Primeiro marco antes de ajuste |
| --- | --- | --- | --- |
| 1 | 0x7D1765 | 76 e 78 | piso de 85% de D |
| 2 | 0x7CEE1D | 80 e 82 | piso de 85% de D |
| 4 | 0x7D31D9 | 84 e 86 | piso de 85% de D |
| 8 | 0x7D165D | 88 e 90 | D |

Modos 1, 2 e 8 podem preservar prazos por argumento de controle ou
adicionar aos dois marcos uma parcela de 0x7CAA60 quando I+24 é
não zero. O modo 4 incrementa I+24. A fórmula inteira é um modelo para
valores positivos usuais. Nomes das opções, liberação para treino e
retorno efetivo dependem de confirmação independente na interface.

### Auditoria reproduzível

    py -3 -m tools.injury_selection lesoes_2007-03-05.json

O arquivo de 05/03/2007 reproduziu as datas dos 377 registros. Todos
tinham I+24 zero. Em origem 0, 19/19 satisfazem o cálculo de inicialização
com limite de 30 dias. Nas outras origens, a busca dos fatores inteiros
1 a 99 reproduziu simultaneamente ambos os prazos em 358/358 casos.

| Origem | Modo 1 | Modo 2 | Modo 4 | Modo 8 |
| --- | ---: | ---: | ---: | ---: |
| 0 | 4 | 15 | 0 | 0 |
| 1 | 86 | 12 | 0 | 0 |
| 2 | 170 | 63 | 0 | 27 |

Os 331 casos recalculáveis dos modos 1 e 2 seguem a regra de 85%.
Os 27 do modo 8 têm marcos iguais. Nenhum dos 358 identifica fator
único. A compatibilidade aritmética não prova qual ramo foi executado.
A coleta antiga não tinha os pesos. A nova propriedade selection usa
os mesmos 92 bytes de catálogo já lidos e revalidados. A auditoria
conta categorias e faixas por tipo observado. Esses tipos são um
subconjunto do catálogo e não permitem estimar as chances originais.

## Coleta de seleção de 05/03/2007

Mesmos 377 IDs e mesmos valores em todos os campos de lesão da primeira
exportação. Os 65 tipos têm parâmetros estáveis. Os agrupamentos abaixo
descrevem os textos observados, sem reivindicar nomes internos do jogo.

| T+57 | Região ou grupo observado | Tipos | Episódios |
| ---: | --- | ---: | ---: |
| 0 | Doenças e intoxicação | 4 | 33 |
| 1 | Pé, tornozelo e Aquiles | 11 | 110 |
| 2 | Perna, canela e musculatura posterior | 5 | 36 |
| 3 | Joelho | 6 | 40 |
| 4 | Coxa, perna e musculatura | 7 | 42 |
| 5 | Anca e virilha | 3 | 32 |
| 6 | Tronco, costas e hérnias | 7 | 19 |
| 7 | Mão e dedo | 2 | 4 |
| 8 | Pulso, cotovelo e braço | 6 | 15 |
| 9 | Ombro | 2 | 18 |
| 10 | Pescoço e clavícula | 3 | 4 |
| 11 | Cabeça e face | 9 | 24 |

As categorias 2 e 4 compartilham textos. A chave continua indispensável.
A categoria 0 contém 27 episódios de modo 8 e seis de modo 1.

| T+69 | Inicialização | Com partida | Sem contexto | Mediana em dias sem inicialização | >=30 dias sem inicialização |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 1 | 0 | 0 | — | — |
| 1 | 13 | 1 | 11 | 112,5 | 12/12 |
| 2 | 2 | 6 | 28 | 62 | 33/34 |
| 3 | 0 | 27 | 62 | 44 | 75/89 |
| 4 | 2 | 46 | 85 | 20 | 26/131 |
| 5 | 1 | 18 | 74 | 10 | 3/92 |

A única faixa 0 é a hérnia de chave 84 com 341 dias, quatro pares
zerados e peso 0. Os demais pesos variam de 0,02 a 3. A faixa 1 tem
mediana de 240 dias incluindo a inicialização. A amostra transversal
favorece episódios longos e não mede a incidência.

T+64 zero ocorre em cinco tipos sem partidas. T+65=3 ocorre nas chaves
41, 42, 45, 52 e 59, todas as 19 ocorrências com origem 2. Nenhuma
das 98 ocorrências de origem 1 contradiz os filtros verificados pelo
relatório. T+66=1 ocorre nas chaves 13, 14, 38 e 45. T+70 é definido
em 11 tipos, inclui 100 nas chaves 49 e 50. T+71 é definido apenas em
67 e 70, com valor 50. Os pesos não identificam os atributos por si só.
O JSON anterior permanece aceito. Verificar observed.missing antes de
interpretar o número de conflitos.

## Modificadores individuais e atendimento em 0xD07510

A conferência de 25 entradas virtuais usa exclusivamente o SHA da imagem
52395. Offsets de métodos em hexadecimal, índices e deslocamentos de dados
em decimal. A resolução depende da subestrutura usada como this.

| Interface | Virtual | Destino e interpretação |
| --- | --- | --- |
| Player | +0x168 | 0xCBA2A0, índice 0, PosGK |
| Player | +0x19C | 0xCBA370, índice 13, NewPosCenterDefender na ordem do projeto |
| Person | +0x88 | 0xCBA5B0 ajusta this e salta a 0xC80B80, idade |
| Player | +0x1D0 com argumento zero | 0xCAE480 e 0xCAE4C9, índice 74, InjuryProne |
| Person | +0x2B0 | Componente NonPlayer, nulo para ACTUAL_PLAYER comum |
| NonPlayer | +0x04 | 0xCDB3C0, WORD +14, CA técnica |
| NonPlayer | +0x6C | 0xCDB510, índice 32, CoachPhysio |

0xCAE280 usa 0xAD15F0 para os índices 0 a 24. 0xCAE304 lê
[Player+204]+28+índice diretamente. As posições ficam em +28 e +41.
O seletor usa >=15, inclusive na condição de categoria 7 para goleiro.
O segundo percentual substitui o primeiro quando ambos forem aplicáveis.
A idade usa data global quando o argumento é nulo, limites 14 e 100 e
correção de aniversário. Para T+66=1, >28 multiplica por 2, senão por 0,3.
A razão de pesos é 6,67 antes do bônus e da normalização. A data civil
calculada pela ferramenta é uma aproximação para comparação com o início.

### Cálculo inicial

0x7D472E começa em 1 e procura o maior retorno +0x6C na lista acessada
em 0x7D47A0. Para acréscimo X, passo = X//20+1. Os multiplicadores do
melhor valor são 0,5 e float32(5/6), truncados antes da multiplicação
pelo passo. O jogo sorteia entre os limites, subtrai e limita a [0,X].
A identidade de cada integrante elegível requer a lista original.

0x7D4878 usa a base T+76. Acima de dez dias, idade >30 e soma de idade
e propensão >45 permitem adicionar R(idade+propensão-45). Aptidão natural
<10 e propensão >15 permitem ainda R(propensão-10). Para bases menores ou
iguais a dez, há reduções com limiares de idade 28/31, propensão 6 e
aptidão 15. O índice 76 é NaturalFitness, em habilidades +104. O índice
74 é InjuryProne, em +102. O caminho acaba subtraindo R(20), com piso
na base e teto 10000 no domínio usual. initial_days recebe o acréscimo
já ajustado. Esses cálculos precedem a eventual troca dos prazos.

### Atendimento

Para técnico, híbrido e humano os ajustes em 0xCE5CB0, 0xD2AA40 e
0xCDB770 passam por 0xCB26D0. As bases esperadas ficam respectivamente
52, 60 e 668 bytes antes de Person nos objetos completos observados.
0xCE1AF0 consulta 0xB625C0, lê o atributo em [NonPlayer+44]+60 e
usa trunc((bruto+2) × float32(0,2)) limitado a 1..20. A prévia do
editor usa bruto//5. Um bruto 58 produz 12 no motor e 11 no editor.
A leitura mantém as duas escalas e usa CA da carreira técnica do atendente.

native_factor reproduz a extensão de sinal de AX e AL, divisão da CA
por dois em direção a zero, produto por cinco vezes a nota, divisão inteira
por cem e limitação do byte assinado a 1..99 antes de subtrair de 100.
Os modos 1, 2, 4 e 8 consultam esse cálculo. A função recebe um componente
técnico já escolhido. Não se pode deduzir a função contratual ou o nome
do atendente apenas do fator. Os rótulos da interface dos quatro modos
ainda precisam de confirmação.

A enumeração das 4020 combinações nominais (CA 0..200 e nota 1..20)
nos 358 episódios recalculáveis deu 2..50 fatores e 15..3378 pares
compatíveis por episódio. Nenhum par único. Os 19 episódios de inicialização
foram separados. O teste sintético de carreira dupla lê a mesma ficha em
Player e Staff, preserva os bytes e combina o fator com uma faixa de INJURY.

    py -3 -m tools.injury_modifiers --exe "caminho\fm.exe"
    py -3 -m tools.injury_modifiers --archive lesoes_selecao_2007-03-05.json
    py -3 -m tools.injury_modifiers --players 2882 307343 2110110 3301537 7561265 8835166 19038414 19055775 --staff 2882

O híbrido 2882 é controle de carreira dupla. A leitura atual não o associa
ao tratamento de outro jogador. A coleta é somente leitura e restrita à
52395. Valores atuais de posição e atributos podem divergir dos históricos.

## Departamento médico e decisão de atendimento (52395)

0xCA3CA9 instala 0x121AE44 em Team+164. RTTI identifica
ARRAY<NON_PLAYER*,char>. A virtual +0x2C (0x50E1A0) usa contagem
assinada em Team+172 e vetor em Team+168. A associação médica deriva
dos consumidores dessa lista, sem deduzir o cargo contratual pelo RTTI.
Club+104 contém o vetor de equipes e Club+108 a contagem. A ordem importa.

Person virtual +0x110 passa por 0xCBA790 e 0xC812C0. O modelo de leitura
testa Person+112 como Team. 0xC7C7A0 exige byte zero em Team+64 antes de
devolver Team+56. O leitor cruza os ponteiros com o índice. Não substitui
a equipe pelo contrato. A virtual +0xFC via 0xC88430 usa outro vínculo
em Person+96. A lista alternativa ainda requer validação dinâmica.

### Dois critérios

* 0x7D472E..0x7D47D6 consulta a primeira equipe, sem ordenar por tipo.
  Retém a maior nota virtual +0x6C com mínimo inicial 1.
* 0xC62DE0 visita todas as equipes e todos os membros na ordem dos
  vetores, ignora nulos e preserva o primeiro máximo por comparação
  estrita em 0xC62E50. 0xD06A70 retorna 100 menos o fator de 0xD07510.
  CA 40 e fisioterapia 20 produzem 20 pontos, enquanto CA 150 e nota 7
  produzem 26. O segundo profissional vence nesse exemplo. Sem membro,
  0xC62E89 consulta o objeto global em 0x1B1EE0C via +0x2B0. A ferramenta
  registra ausência de candidato local e não adivinha a identidade global.

0x7CD948 lê a data I+96. Se a consulta 0xDD7CD0 retornar verdadeiro
e houver equipe alternativa com lista, 0x7CD9D5 pede o índice zero
dessa lista. O outro ramo chama 0xC62DE0 em 0x7CD9F5. 0x7CDA2D envia
o NonPlayer a 0x6588D0, que grava a Person profissional em +56 e a
Person do jogador em +60 do objeto de decisão (0x658A40 e 0x658A53).
Esses campos não pertencem a PLAYER_INJURY. I+12 continua sendo o
participante relacionado ao lance.

### Opções internas e rotinas

0x6580B0 copia a opção em +48. No caminho de execução a consulta
virtual +0x38 distingue os seguintes ramos.

| Opção | Rotina | Modo I+23 no ramo de recálculo |
| --- | --- | --- |
| 7 | 0x7CED90 | 2, com desvio para 1 na comparação com 0x1A0D0 |
| 8 | 0x7D2BD0 | 4 quando chega a 0x7D31D9 |
| 9 | 0x7D16E0 | 1 |
| 10 | 0x7D15D0 | 8 |

Em 0x656480 a seleção usa a máscara +211, testa o bit 2 com condições
adicionais em +232 e +221, depois o bit 8, com alternativa para modo 1.
Os números das opções não são textos traduzidos. Confirmar em tela os
nomes e o percurso de decisão específico de cada atendimento.

### Validação

    py -3 -m tools.medical_department --exe "caminho\fm.exe"
    py -3 -m tools.medical_department --club 323
    py -3 -m tools.medical_department --archive lesoes_selecao_2007-03-05.json --save departamento_2007-03-05.json

O relatório confronta por ID, data do save e assinatura do episódio,
revalida os blocos lidos e mantém erros separados. Para cada clube usa
uma captura do departamento atual. Arredondamentos contam profissionais
distintos. Compatibilidade indica apenas que o fator do candidato atual
reproduz ambos os prazos pelo modelo sem ajuste. Atribuição histórica,
trocas de clube, lista alternativa e preservação de prazos exigem evidência
adicional. Dos 377 casos do arquivo, 19 são de inicialização e 358 admitem
comparação. O arquivo não contém as listas médicas. A integração com
listas reais foi realizada na coleta descrita abaixo.

### Profissional global e vínculos alternativos na 52395

0x01B1EE0C contém um ponteiro no banco 0x01B1ECD0 + 0x13C.
0xC547B0 zera o campo em 0xC5521B. Os caminhos em 0xC5C6BE e
0xC5D0ED chamam 0xCE5AB0 e gravam o resultado em 0xC5C6D1 e
0xC5D0F6. A alocação também mede 0x13C bytes. O construtor instala
a vbtable 0x15B0ADC e as tabelas finais 0x15B09CC e 0x15B06E4.
Os dois Complete Object Locators identificam ACTUAL_NON_PLAYER,
com deslocamentos 0 e 52. A entrada Person+0x2B0 da tabela virtual
passa por 0xCE5CB0 e 0xCB26D0 e retorna à base NonPlayer.
O termo virtual aqui descreve o papel de substituto. A classe concreta
é distinta de VIRTUAL_PLAYER e o objeto pode estar fora do índice Staff.

O construtor zera CA, PA e ponteiro técnico. Em 0xC5CFCC e 0xC5D904
o banco chama 0xCE47E0. Este grava 2500, 2500, 1, 80 e 200 nos
cinco Int16 a partir de +8, substitui +44 por NON_PLAYING_DATA
(68 bytes, 0x6DB2D0, tabela 0x1510144) e preenche +28 a +67 com 50.
A chamada virtual +0xE0 grava 3 em +18 via 0xCD4090. O getter
0xCDB3C0 lê CA 80 e 0xCDB510 pede o atributo 32 escalado, ou seja,
CoachPhysio 10. O modelo de 0xD07510 fornece fator 80.

Na falta de vencedor local, 0xC62E89 usa esse ponteiro. Há também
acessos diretos em 0x7D29BD, 0x7D2A99 e 0x7D2B59. O caminho alternativo
de 0x7CD948 depende de condições temporais e do jogador. A sonda lê
Person+96 e o primeiro membro da lista Team+164 quando possível.
Uma equipe atual não comprova elegibilidade na data da decisão.
Referências anônimas só são reconhecidas por igualdade com o global
validado. Outras referências sem Staff unívoco ficam sem atribuição.

### Comparação de 05/03/2007

377 episódios, 19 fora do recálculo, 217 compatíveis com o vencedor
local, três divergentes e 138 sem candidato em 108 clubes. O padrão
reproduz ambos os prazos em 13/99 no modo 1, 9/25 no modo 2 e 10/14
no modo 8. Entre 1 e 99, os melhores fatores fixos (92 a 95) cobrem
73/138 cada. Os intervalos compatíveis requerem no mínimo sete pontos
pelo algoritmo de escolher a menor extremidade direita e remover os
intervalos cobertos (66, 70, 76, 79, 86, 93, 99). Isso limita o modelo
sem ajuste, sem determinar quantos profissionais participaram.

| ID | Clube | Primeiro/final observado | Vencedor atual | Fatores compatíveis |
| --- | --- | --- | --- | --- |
| 304130 | 330 | 99/117 | 97/115 | 50–55 |
| 19010255 | 330 | 89/105 | 86/102 | 50–53 |
| 8832967 | 326 | 129/152 | 128/151 | 34–37 |

No clube 330 apenas Junio César Chequim (52) reproduz os dois casos.
No 326 servem Paulo Juarez da Silva e Carlos Poisl (34) ou Luiz
Crescente (37). Usar a escala do editor em todos os clubes resolve
um caso mas perde 60 dos 217 antes compatíveis. Verificar contratos,
mudança de equipe e eventual preservação de prazos antes de atribuir autoria.

    py -3 -m tools.medical_fallback --exe "caminho\fm.exe"
    py -3 -m tools.medical_fallback --archive lesoes_selecao_2007-03-05.json --departments departamento_2007-03-05.json --live --save alternativas_2007-03-05.json

Sem --live, a comparação usa apenas arquivos com um episódio por jogador.
Com --live, pausar o mesmo save. A leitura revalida clubes, episódios
e departamentos dos 141 casos, confronta o global e registra contratos
atuais dos profissionais dos clubes divergentes. O arquivo de saída
precisa ser novo. As demais builds continuam fora desta sonda.

### Atualização compartilhada em 0xC6FCA0 (52395)

A captura de 05/03/2007 mostrou CA e PA 20, Physio bruto 50,
fator 95, atributos heterogêneos e zero correspondências no índice Staff.
O inicializador 0xCE47E0 não descreve todo o ciclo de vida.

0xC6252D (após testar +256) e 0xCA7F50 (após consultar a primeira
equipe, quando presente) chamam 0xC6FCA0. Essa rotina lê o mesmo
ponteiro global em 0xC6FCA4, sem alocar um profissional por clube.
Se faltam o objeto ou o contexto necessário, retorna zero. A rotina
chama Person virtual +0x1D0, zera NonPlayer+18..21 e passa a primeira
equipe ou zero a +0x2D8 ou +0x2D0. Retorna via Person virtual +0x2B0.

No ramo de clube, +0x6C virtual fornece o contexto e 0xC61060 lê
Team[0]+112, com 1500 na ausência da primeira equipe. No outro ramo
usa +268 do próprio contexto. A entrada R é Int16. Entre 0xC6FD70
e 0xC6FE4A são aplicados os limites 20..180 após divisão inteira.
Os métodos +0xCC, +0xD0, +0xD8 e +0xDC recebem R/50 (CA, PA,
+10 e +8). +0xD4 recebe R/100 (+12). Assim, R até 1049 produz
20/20. A alternativa 1500 produz 30/30. A captura não identifica R.

Entre 0xC6FE50 e 0xC7006E os bytes assinados +156..168 do contexto
são limitados a 1..100 e copiados, em ordem, nos índices de base zero
0, 19, 3, 20, 21, 5, 7, 8, 10, 16, 24, 17 e 25 de NON_PLAYING_DATA+28.
O índice 32 (Physio) fica fora das escritas diretas. A seleção médica
0xC62DE0 usa o estado disponível em 0xC62E89 sem chamar diretamente
0xC6FCA0. O último contexto pode diferir do clube do lesionado.

Nos 138 episódios, 73 aceitam 95. Dos 20 clubes com episódios repetidos,
13 não admitem fator constante. O mesmo ocorre em 8 das 29 datas
repetidas. A data de início não garante a data de recálculo. Os nove
primeiros membros alternativos representam sete profissionais, nenhum
compatível. Os três casos divergentes locais não têm vínculo alternativo
na captura e todos os contratos examinados começam antes das lesões.

Repetir a coleta anterior com --save contexto_2007-03-05.json.
club_cross compara dois cenários atuais, sem inferir o responsável
histórico. secondary_signature testa coerência numérica das cinco palavras.
outside_style aponta desvios de 50 fora dos treze campos. Os cenários
usam o Physio global observado, sem executar métodos do jogo.

### Contexto em memória

Em 05/03 o perfil 20/20, reputações 20/20/20 e todos os 13 campos
alterados coincidem com o padrão secundário. Nenhum outro byte dos
40 atributos divergiu de 50. Dos 138 episódios, 59 aceitam somente o
global observado, 14 somente o modelo do clube, 14 ambos e 51 nenhum.

Com o ajuste em Person-4 igual a zero, os adaptadores 0xCBAA40,
0xCBAD60 e 0xCBAD80 somam 0x10C. Os destinos 0xC81590, 0xC81190
e 0xC81150 usam -0xBC, -0xAC e -0x9C, respectivamente. Assim a
rotina escreve Nation em Person+80 e pode atualizar +96 (seleção)
ou +112 (clube). Um vínculo residual não determina o último chamador.

    py -3 -m tools.medical_context

A comparação limita os bytes assinados da nação a 1..100. A busca
por perfil exclui o último slot nacional experimental. Conferir identidade,
primeira equipe, nação e cinco palavras de carreira em conjunto. Mesmo
uma coincidência completa descreve apenas o momento consultado.

### Ciclo de vida, despacho e amostragem (52395)

A entrada virtual +0x74 tem quatro ocorrências identificadas por RTTI.

| Classe | Tabela | Destino |
| --- | --- | --- |
| TEAM_CONTAINER | 0x159A804 | 0xC6FCA0 |
| CLUB | 0x15996C4 | 0xC62410 |
| LEAGUE_BODY_CLUB | 0x15EB544 | 0xC62410 |
| NATION | 0x15AA73C | 0xCA7F10 |

Há dois CALL diretos ao método base. A entrada virtual da classe base
também aponta para ele. Uma chamada indireta +0x74 exige confirmar
o tipo do receptor. A ordem dentro de cada chamada é a seguinte.

* Clube. Se o argumento baixo está ativo, tenta 0xC9DE00(1) na primeira
  equipe. Depois percorre as equipes na ordem do vetor +100. Em cada
  uma tenta 0xC9DFA0. Se falhar, escolhe o maior AX assinado de virtual
  +0x10 na lista +192 da primeira equipe com entradas válidas. Empate
  mantém o primeiro. Esgotadas as equipes, usa +256 se presente.
  Só então ocorre 0xC6252D.
* Nação. Obtém a primeira equipe, tenta opcionalmente 0xC9DE00(1)
  e depois 0xC9DFA0. Ausência de equipe ou resultado nulo leva a
  0xCA7F50. O auxiliar 0xC9DFA0 pode alcançar equipes seguintes por
  0xC9DD70. Examina +192 e filtra o retorno de Person virtual +0x114
  ou +0x100 com (AL & 0x7E) == 0x14. O filtro 0xC8C000 usado pelo
  outro auxiliar testa o bit alto.
* A lista +192 é distinta da lista médica +164. O seletor médico
  0xC62DE0 pode consumir o objeto já preparado sem recalculá-lo.
  A ordem dessas buscas não determina a ordem global da simulação.

O setter de clube 0xC81150 escreve +112 sem limpar +96. No caminho
nacional 0xC81190 escreve +96 para Team+64 igual a 1 ou limpa esse
campo se o argumento for nulo. A coexistência Brasil, Vasco EC e
Samoa Ocidental é compatível com vínculo residual, sem provar sequência.

### Controle temporal e limites

    py -3 -m tools.medical_timeline --exe "caminho\fm.exe"
    py -3 -m tools.medical_timeline --context contexto_2007-03-05.json
    py -3 -m tools.medical_timeline --seconds 90 --ms 100 --save ciclo_01.jsonl

Nos 51 casos, ao menos um outro clube dos 138 episódios oferece alguma
compatibilidade quando a data é livre. Exigindo outro clube e o mesmo
início, 17 casos coincidem. Permutar as datas entre as 138 linhas com
semente 52395 preserva multiplicidades, mas não dependências por clube
ou partida. Em 5000 permutações, média 22,2268, intervalo central
empírico 16..29, 4799 com pelo menos 17. Controle exploratório apenas.
Com Physio 10, 304130 admite 55, 8832967 e 19010255 exigem menos de 55.

Iniciar pausado e manter o mesmo save. A primeira linha é a referência.
As demais registram alterações observadas e lacunas, com tempo monotônico
relativo em milissegundos. O índice inicial não acompanha novas entidades.
A verificação de leitura não torna a captura atômica. Eventos menores
que o intervalo podem passar despercebidos. O monitor não intercepta
chamadas nem identifica qual fator foi consumido no instante da lesão.

## Encerramento por INJURY_MANAGER e RECOVERY (52395)

O inicializador em 0x11FE8A0 passa 0x0191CCE0 a 0x7D5F50.
O RTTI da tabela 0x15329A0 identifica INJURY_MANAGER. A entrada
virtual +0x10 leva a 0x7D6020. O receptor filtra 0x47444154
(GDAT), lê uma palavra via 0xF44CF0 e chama 0x7D2240 em 0x7D605A
quando o valor é 0x640. Não atribuir horário civil a esse código.

### Agendamento e transferência

0x7CE2A0 cria RECOVERY via 0x7CB3B0. As tabelas +0 e +4 são
0x152E8AC e 0x152E8A0. O descritor guarda os seguintes campos.

| Offset | Conteúdo |
| --- | --- |
| +8 | Data inicial I+96 mais I+16 dias |
| +16 | Data inicial I+96 mais I+18 dias |
| +24 | Índice Person, distinto do ID de banco |
| +28 | Índice da lesão no jogador, copiado de I+20 |

0x53F2C0 copia a data e 0xF49020 soma os dias em 0x7CE348 e
0x7CE38E. Se a primeira data antecede a final, a entrada vai para
gestor+28. Caso contrário entra diretamente em gestor+44. Ambas as
filas têm tabela 0x15328B8 (DEL_STEP_ARRAY de RECOVERY), vetor +4
e tamanho +8 relativos à fila. 0x7CAC80 e 0x7CAC00 ordenam por marco.

0x7D2240 copia a data de 0x01B1EE10 para comparação. A primeira
passagem verifica ano/dia em +14/+12. 0x7D235C insere a entrada
na fila final antes da retirada em lote da inicial, com flag zero
em 0x7D24AD. 0x7D24D3 reordena a fila final. A segunda passagem
lê ano/dia em +22/+20. Em 0x7D2540..0x7D256D apenas uma data futura
interrompe a seleção de entradas. Igualdade já permite processamento.
0x7D276B retira o intervalo da fila final com flag um. As datas são
de RECOVERY. Não se deduz remoção imediata ao abrir a tela do dia.

### Retirada da lista e destruição

0x7D25E7 resolve Person por 0xC21650 e a virtual +0x2A4 recupera
Player. 0x7D263D consulta o índice por 0xCAED40. Se a entrada não
resolver, o jogo ainda tenta o último índice quando a lista não está
vazia. A sonda mantém divergências explícitas e não imita esse fallback.

0x7D273B chama 0x7D1840. O caminho copia dados para uma estrutura
de 28 bytes (tipo, origem, início, duração) antes de chamar 0xCAED10
em 0x7D1904. O destrutor chamado em 0x7D19E7 é dessa estrutura auxiliar.
A lesão passa por outra cadeia de chamadas.

1. 0xCAED10 valida Player e passa [Player+48] a 0xD207E0.
2. O índice assinado precisa estar entre zero e a contagem exclusiva.
   0xD207FF usa a virtual +12 do DEL_ARRAY em bloco+12 com ambos
   os indicadores ativos. Tabela 0x15E9848, destino 0x9226D0.
3. A virtual +52 em 0x9226EE chama 0xF4E8F0. Este despacha a virtual
   zero com argumento 1 e limpa o slot. Para PLAYER_INJURY primário
   o alvo é 0x529840, seguido por 0xC89340 e devolução ao alocador
   0xF56250. A vista secundária passa antes por 0x529830.
4. 0x922750 desloca ponteiros posteriores e 0x922769 reduz a contagem.
   0xD20839 regrava I+20. Em 0x7D1940 e 0x7D1990 as duas filas
   corrigem índices positivos da mesma pessoa maiores ou iguais ao removido.

### Evidência dinâmica e API

Em 05–07/03/2007 saíram 42 episódios (22 com fim em 05 e 20 em 06),
entraram 35 e os 335 preservados perderam exatamente dois dias restantes.
Os 18 com fim em 07 ainda estavam presentes. A hipótese de comparação
estrita baseada somente nas capturas foi revista diante do ramo inclusivo.
Falta observar a fase GDAT e a data interna nesses registros.

Zinho (3300188), jogador-técnico, tem 1/0 nas listas, tipo 31, 23 dias,
fim em 28/03. O fator local modelado 85 e o global observado 95 estão fora
de 90..94. Em 07/03 restam 47 casos fora dos dois modelos, 46 anteriores
e Zinho. Erick Flores (8832817), tipo 36, referencia Diogo Júnior Pereira
(19052625, ACTUAL_PLAYER, slot 8516). Em 07/03 o contexto Flamengo x
Palmeiras tem equipes tipo 18 e lados opostos +52/+56 corroborados pelos
elencos atuais. A referência não estabelece culpa ou natureza do lance.

A API pública exporta Injury, PlayerInjurySnapshot, RecoveryEntry e
RecoverySnapshot. Injury.injury_index expõe o índice não negativo.
calendar_state indica apenas a posição no calendário. RecoverySnapshot.read
revalida as filas em leitura e separa game_date de manager_date.
A sonda compara o arquivo da mesma data com a lista viva por pessoa,
índice, tipo, início e prazos. As filas podem incluir outras pessoas.
due conta entradas com marco atingido no relógio do gestor. Não é uma
contagem de remoções nem um diagnóstico de disponibilidade.

    py -3 -m tools.recovery_probe --exe "caminho\fm.exe"
    py -3 -m tools.recovery_probe --archive lesoes_selecao_2007-03-07.json --save recuperacao_2007-03-07.json

## Histórico por jogador na 52395

A evidência estática separa três estruturas. O bloco de listas em
Player+48 contém em +0 um ponteiro auxiliar. A virtual +0x158 das duas
classes de jogador chega a 0xCB4FE0 e 0xD20750. Essas rotinas podem criar
os blocos ausentes. O leitor nunca as chama. No auxiliar, 0xD1FEA0 inicia
+24 e +32 em -1. +24 é a chave mutável do histórico e +32 recebe o
índice de catálogo antes mesmo de confirmar a remoção. Assim, +32 sozinho
não comprova a gravação. Person identifica o jogador pelo ID em +20.
Player fica 236 bytes antes de Person no convencional e 292 no híbrido.

0x7D1840 usa 0x5417F0 para construir INJURY_HISTORY de 28 bytes.
RTTI em 0x129F2AC e 0x129F2A0, vistas +0 e +4. Despachos de destruição
0x5296D0 e 0x541860. O temporário é descartado se 0xCAED10 falhar ou
após 0x7D19DB. A lista ativa é reindexada antes da chamada de arquivo.

| Origem em PLAYER_INJURY | Temporário | Fluxo lógico | Campo |
|---|---|---|---|
| ponteiro +8, depois +24 | +8 | 0..3 | índice de catálogo, distinto da chave do tipo |
| +21 | +12 | 4 | origem |
| +96 | +16, valores +20/+22 | 5..8 | dia anual de base zero e ano |
| +18 | +24 | 9..10 | duração em dias |
| gerado pelo armazenamento | ausente | 11..14 | próximo deslocamento ou -1 |

0xD06940 escreve por 0xF451F0, 0xF451A0, virtual +0x24 da data
(0xF48270) e 0xF451B0. A segunda vista lê por 0xD069A0,
0xF44D30, 0xF44CE0, virtual +0x28 (0xF48240) e 0xF44CF0.
0x7D1FF6 cria o objeto, 0x7D2019 usa a segunda vista e 0x7D2038 lê
o elo. A data final é calculada. Não há campo independente de alta,
tratamento, Person relacionada ou partida nesse conteúdo.

### Fluxo de 0x007D0C90

INJURY_MANAGER (0x191CCE0, tabela 0x15329A0) recebe em +0x18 o
armazenamento de 0x84 bytes construído por 0x7D35E0 em 0x7D529D.
Nome injury_histories, sufixos _id, _dt e _ls, extensão .cmt.
+0x3C recebe 11 em 0x7D37A2. O RTTI FILE_LLIST_OFFSETS
(0x168AAC0) identifica o par de posições, não o contêiner inteiro.
0x1021AC0 inicializa +8/+12 em -1 e 0x594420 grava dois inteiros.
A tabela STEP_ARRAY em +0x40 mantém deslocamentos do índice.

1. Recebe this, endereço da chave, registro, par opcional e opção
   de manter fluxos abertos. O encerramento passa NULL e 1 nos dois
   últimos argumentos. Prepara fluxos locais ou reutiliza +0x54/+0x58.
2. Com par externo pula a leitura e a regravação do índice. Caso
   contrário, para chave -1 prepara o índice com 0x7CDCF0 e atribui
   tamanho dividido por oito. Para chave existente lê em chave vezes
   oito. Quando a cauda é -1 procura e retira esse deslocamento de
   +0x40. Reposiciona o índice para a atualização.
3. 0x7D104A confere limite e alinhamento dos dois extremos pelo passo
   de 15 bytes. Extremos inválidos recebem -1. Marca +0x80 em 1.
4. Sem extremos, tenta 0x865360 e, se retornar -1, usa o fim do fluxo
   por 0xFF1700. Define os dois extremos, serializa e termina com -1.
   Com cabeça e sem cauda, reescreve na cabeça e iguala a cauda.
5. Com cauda utilizável, reserva um nó, grava conteúdo e -1, volta
   ao elo da cauda anterior e grava a nova posição em 0x7D1264.
   Atualiza a cauda em 0x7D1275. O ramo 0x7D127D reinicia os extremos
   no fim quando a cauda não serve.
6. 0x7D12FF fecha o fluxo local de dados se necessário e 0x7D132A
   regrava o índice interno. Falhas de busca ou escrita podem desviar
   à limpeza sem completar a sequência. Não presumir atomicidade.

### Verificação

Nas coletas de 05, 07 e 08/03/2007 saíram 42 e 39 episódios de 81
jogadores. Finais projetados nos dias 05 a 08 somam 22, 20, 18 e 21.
A ausência é observada apenas na coleta seguinte. Para 120517, índice
41, origem 2, início 07/02 e duração 28, a ausência foi vista em 08/03.

tools.injury_history aceita as três coletas completas em ordem e --live
para localizar chaves. Salvar em outro slot, repetir após recarregar sem
avançar, usando --against com a primeira saída. Para testar o conteúdo,
fornecer --streams ID DT em ambas as execuções, com cópias dos fluxos
lógicos da respectiva sessão. Não passar um save .fm ou arquivos
encapsulados. O leitor limita a cadeia a 4096 nós, exige cauda e
sentinela coerentes e rejeita ciclos. A associação de fluxos à sessão
é responsabilidade do chamador. A extração do contêiner, a leitura
real dos nós e a persistência após recarga continuam pendentes.

### Validação dos CMT em 08/03/2007

O par pós-recarga em %APPDATA%/Sports Interactive/Football Manager 2008/temporary
resolve a pendência de leitura dos fluxos temporários. Ambos começam por
02 01 74 6D 63 2E 01 00 00. Os deslocamentos são relativos ao primeiro byte
após o prefixo. O índice tem 7953 bytes e os dados 16374. Das 993 chaves,
901 têm um nó, 86 têm dois e seis têm três. Todos os 1091 nós pertencem
a exatamente uma cadeia. Há 59 índices de catálogo e 4, 176 e 911 ocorrências
das origens 0, 1 e 2 respectivamente. Esta fotografia não prova reutilização.

As 81 chaves permaneceram iguais antes e depois. Cada episódio esperado
aparece exatamente uma vez e na cauda, com catálogo, origem, início e duração
iguais. As 81 cadeias contêm 96 registros. As demais 912 ficam sem ID
atribuído. Existe um único par físico pós-recarga, sem comparação binária
prévia. Não se infere o formato interno do save .fm.

Usar python -m tools.injury_cmt historico_cmt historico_depois.json --save resultado.json
sobre cópias da mesma partida. PlayerInjuryHistorySnapshot.from_cmt recebe ID,
chave, bytes do índice e bytes dos dados. A assinatura aceita é a observada
na 52395. Para fluxos sem cabeçalho continua disponível from_streams.

### Catálogo global e proprietários (52395)

0x7C9B5B e 0x7C9B81 carregam ECX com 0x01B1ECD0. A contagem em
0xC21B40 segue [global+0x20], depois [tabela+4] e [array+8].
0xC21710 testa o índice contra tabela+24. Abaixo desse limite usa
o array embutido em tabela+16, nos demais casos o principal. A virtual
+0x2C recebe o índice original. A interpretação do vetor em array+4
exige confirmação ao vivo pelas cinco tabelas de INJURY e pelo campo
+24 igual ao índice. O ID +20 é independente. As duas formas do nome
vêm de +28 e +44. A filtragem de geração em 0x7C9B95 não se aplica
à consulta de ocorrências antigas.

Executar python -m tools.injury_owners historico_cmt historico_depois.json
--save proprietarios.json na mesma partida pausada. O relatório cruza o
slot Person e o ID, valida a base esportiva convencional ou HybridLink,
a chave histórica, o tipo da cauda, as datas e as identidades de referência.
Conflitos ficam separados. Data e tipo iguais não garantem que arquivos de
outra partida sejam compatíveis. Não misturar saves. A leitura não chama
construtores do jogo. Sem bloco ou auxiliar, a ferramenta informa o estado
observado. O relatório inclui as chaves com dono indeterminado.

Player e PlayerSnapshot oferecem injury_history(source, index, folder).
A CLI aceita --player 120517 --historico-lesoes historico_cmt. Caminho
opcional e restrito à 52395. Os demais perfis mantêm a leitura anterior.

No par de 08/03, há cinco repetições do mesmo índice nas chaves 42, 74,
97, 536 e 581. Intervalos de 52, 19, 2, 10 e 5 dias desde o fim calculado
anterior do mesmo tipo. A chave 42 tem uma outra lesão no intervalo.
Não há indicador explícito de reincidência no nó. A identificação das
912 chaves adicionais e dos índices 20, 46, 47, 56, 73 e 74 depende da
leitura dinâmica. Não extrapolar os testes sintéticos a outras builds.

### Reconciliação de +32 com lesões ativas, 08/03/2007

A coleta real encontrou 79 tipos e nomes para todos os 59 históricos.
Dos 7226 jogadores, 6233 não tinham chave e 993 tinham uma chave distinta.
O critério anterior rejeitou 71 candidatos únicos por exigir que +32 fosse
sempre o índice da cauda. Entre os 993, 919 sem lesão ativa coincidiram
com a cauda, três coincidiram com ambas e 71 coincidiram apenas com a
lesão ativa. A chave 404 de Andriy Husin confirma o caminho híbrido.
Oito outros híbridos estavam sem chave, inclusive 3300188 com +32 igual
ao tipo ativo 30.

Em caso de divergência, exigir uma única lesão ativa do mesmo jogador,
tipo igual a +32 e fim calculado da cauda até o início da ativa, com a
data da sessão dentro do intervalo ativo. Manter conflito diante de
ambiguidade ou erro. A cauda histórica vem do CMT. A reconciliação offline
confirmou 993 IDs e slots distintos para 1091 registros. A execução da
regra nova no processo Windows requer uma nova coleta.
