# Jogadores com dupla carreira na build 52395

## Evidência nativa

Amostra PE32 i386 de base preferida 0x00400000, SHA-256
`157f484be2ead4ab27006d1002c2c666a7228197b88b14c8d026e76f31b1d62d`.
Na raiz, `py -3 -m tools.hybrid_rtti "C:\caminho\fm.exe"` verifica o hash
e lê os descritores RTTI da cópia local sem executar o jogo. Os endereços
virtuais abaixo pertencem a essa imagem. Não há suporte implícito a outras
builds nem relocação.

A vftable 0x015EA0D4 identifica ACTUAL_PLAYER_AND_NON_PLAYER. O descritor
de hierarquia MSVC inclui ACTUAL_PLAYER (com PLAYER), ACTUAL_NON_PLAYER
(com NON_PLAYER) e as bases virtuais compartilhadas PERSON e ACTUAL_PERSON.
O deslocamento é relativo à base esportiva B armazenada no vetor Player.

| Componente | ACTUAL_PLAYER | ACTUAL_PLAYER_AND_NON_PLAYER |
| --- | ---: | ---: |
| Vftable primária | 0x015AB414 | 0x015EA0D4 |
| Construtor | 0x00CB9FF0 | 0x00D2A750 |
| Alocação observada | 500 bytes em 0x881CEB | 556 bytes em 0x87C339 e 0xC3B512 |
| ACTUAL_NON_PLAYER | ausente | +232 |
| PERSON (P) | +236 | +292 |
| ACTUAL_PERSON | +272 | +328 |
| ID em P+20 | +256 | +312 |
| Primeiro nome, sobrenome, nome comum | +280/+284/+288 | +336/+340/+344 |
| País em P+80 | +316 | +372 |

O construtor completo chama 0xC8FCD0 com B+292, 0xCB9D60 com B+328,
0xCB9FF0 com B e 0xCE5AB0 com B+232. Em 0xD2A7EB e seguintes instala
as tabelas finais. A vbtable 0x015EA338 referenciada por B+4 contém
(-4, 288, 324). Somar 4 às duas últimas entradas produz 292 e 328.
Os Complete Object Locators das vftables 0x015E9FC4, 0x015E9CDC e
0x015E9C64 confirmam os deslocamentos 232, 292 e 328.
Em B+236 existe uma referência à vbtable 0x015EA32C. Usar esse ponto
como PERSON interpretaria conteúdo técnico como identidade.

## Resolução e limites

O vetor Persons usa P. O valor 0x015E9CDC (22977756) já consta em
staff_types[1]. O papel jogador-tecnico identifica dupla carreira, sem
presumir o cargo de treinador principal. A área técnica conhecida começa
em P−52 (B+240) e a referência de atributos técnicos fica em P−16.
As leituras esportivas existentes recuperam B por P−292.

O índice guarda em index.hybrid_players[B] uma ligação com a entidade
canônica da comissão. Use link.checked(mem, index) para revalidar os
slots, sete referências de tabelas, ID, nomes e país. O ID continua
acessível pela pesquisa da comissão e pelo resolvedor Player.from_id.
Não se cria um segundo jogador comum nem se redireciona B+236.
Falhas permanecem em unmapped_players e issues. Uma vaga de elenco
mostra a identidade apenas para leitura e fica fora das seleções coletivas.
A proteção global de escrita permanece inalterada e pode bloquear
gravações quando há marcadores alternativos.

## Conferência em partida

Execute `py -3 -m tools.index_probe`. A sonda lê Team+180 (vetor),
Team+184 (quantidade) e Team+56 (proprietário), distingue clube e seleção
pela tabela da equipe e exige a base exata. A associação representa presença
no elenco, sem inferir contrato ou vínculo exclusivo. A ausência de equipe
não descarta um jogador. Conferir também team_read_failures e issues.

Na primeira coleta histórica foram observados os slots 42, 221, 234, 413,
541, 2248, 2283, 2336 e 3033. Oito tinham onze vínculos, três deles
simultâneos com clube e seleção. O slot 541 ficou sem correspondência.
Os slots e totais podem variar com a partida. Os testes reproduzem nove
identidades artificiais.

## Validação de identidade em Windows, revisão afabb6b

Transcrição de tools.index_probe, v8_0_2v1 (52395), sem data de jogo
declarada. Os nove vínculos Player–Person–Staff passaram na mesma
execução. Cada ocorrência abaixo foi única no respectivo elenco.

| Player | Person | ID | Nome | Clube | Seleção |
| ---: | ---: | ---: | --- | ---: | ---: |
| 42 | 52 | 2882 | Dorinel Munteanu | 7540449 | 790 |
| 221 | 290 | 106015 | Theodore Whitmore | 105993 | — |
| 235 | 312 | 107009 | Andriy Husin | 130497 | — |
| 415 | 564 | 200564 | Almir de Souza Fraga | 2108480 | — |
| 539 | 782 | 304138 | Fábio Luiz Carille Araújo | — | — |
| 2236 | 3085 | 2000124 | Guillermo Barros Schelotto | 1904 | — |
| 2271 | 3134 | 2003431 | Mark Beard | 5110769 | — |
| 2324 | 3198 | 2014799 | Andrey Tikhonov | — | 791 |
| 3012 | 4492 | 3300188 | Crizan César de Oliveira Júnior | 72000167 | — |

Sete vínculos de clube e dois de seleção em oito pessoas. A ausência
de elenco não estabelece a situação contratual. Não correlacionar os
slots antigos e novos pela ordem. Para comparações entre sessões,
usar o ID e conferir novamente a identidade.

A indexação percorreu os slots 0 a 7225 de um vetor de 7227 entradas.
7217 jogadores comuns mais 9 híbridos cobrem os 7226 slots percorridos.
O conteúdo do slot final 7226 não foi informado. Zero falhas de leitura
de equipes, entradas não mapeadas, referências nacionais sinalizadas
ou ocorrências em issues. O resultado cobre identidade e presença em
elenco nesta coleta. Fichas completas, gravação, persistência e demais
builds não foram homologadas por este teste.

## Carreira técnica da dupla função

Em 05/03/2007, as consultas Player e Staff de Dorinel Munteanu (2882)
mostraram CA/PA esportivas 117/122 e repetiram os cinco valores técnicos
140, 1042, 1042, 0, 15136. Ambas usavam o mesmo leitor deslocado.
O construtor de ACTUAL_NON_PLAYER (0xCE5BEB a 0xCE5BFB) inicializa
cinco palavras entre +8 e +16. Em 0xCE4821 e 0xCE4827 são atribuídos
80 e 200 às últimas duas. Em 0xCE5496 a 0xCE54A1 calcula-se a diferença
entre o limite e a capacidade atual. A partir de +18 há campos de byte.

A base técnica T é B+232, ou P−60. Assim, as três reputações usam
P−52, P−50, P−48 e CA/PA usam P−46, P−44. O 140 da amostra ocupa
a posição de PA. A coleta abaixo registra a CA e as reputações após a correção. A leitura
corrigida requer vínculo híbrido validado na 52395. Foram preservados
os demais perfis, o ponteiro de atributos e as restrições de gravação.

Execute py -3 -m tools.hybrid_career_probe para confrontar as duas APIs.
O indicador review é uma triagem de faixa. A concordância das APIs não
substitui uma referência externa. A sonda não modifica a partida.

## Reteste das carreiras em 05/03/2007

Transcrição do operador no Windows, build 52395, revisão 9a7f9aa.
Os pares são CA/PA. As reputações técnicas seguem a ordem local, atual e mundial.

| ID | Jogador | Técnico | Reputações |
| ---: | ---: | ---: | ---: |
| 2882 | 117/122 | 125/140 | 6000/6000/3000 |
| 106015 | 89/129 | 98/140 | 5500/5500/3500 |
| 107009 | 111/135 | 102/102 | 4600/4600/2300 |
| 200564 | 97/153 | 100/130 | 5000/5000/2500 |
| 304138 | 80/102 | 18/43 | 900/900/270 |
| 2000124 | 134/170 | 98/98 | 4280/4280/2140 |
| 2003431 | 27/111 | 25/61 | 1080/1080/540 |
| 2014799 | 104/160 | 109/109 | 4560/4560/2280 |
| 3300188 | 87/171 | 105/150 | 6600/6600/3300 |

Nove vínculos, zero entradas não mapeadas e zero erros. Todos tinham bloco
técnico e passaram na triagem de faixa. PlayerSnapshot.coach coincidiu com
StaffSnapshot.career. Personalidade, contrato e relações coincidiram por
identidade entre as APIs. As reputações local e atual são iguais nos nove
casos, portanto esta amostra não distingue a ordem desses dois campos.
Os resultados cobrem leitura de híbridos vinculados nesta partida.

## Auditoria de leitura e plano de trabalho

- [x] Revalidar assinatura e identidade nas consultas Player, inclusive resumidas, e Staff quando a base consta do vetor Player da 52395. Uma base recusada na indexação permanece bloqueada. A leitura histórica de Staff sem base no vetor continua separada.
- [x] Recusar os quatro painéis de edição para híbridos vinculados e testar a exclusão como origem e destino da clonagem. Preservar as prévias locais.
- [x] Mostrar empréstimo indeterminado. A consulta Staff resolve o contrato principal. A ausência de um objeto de empréstimo na API não comprova ausência no jogo.
- [ ] Repetir no Windows a coleta abaixo na mesma partida, depois de recarregar e em outra data. Conferir IDs, erros, divergências e vínculos. Registrar casos sem clube separadamente. Um ponteiro diferente de B e P exige inspeção antes de inferir titularidade.
- [ ] Comparar reputações com uma fonte independente quando distinct_home_current for positivo. Em 0xCE380C–0xCE382F há escala por 50 nos três campos. Em 0xCE3A4F–0xCE3A71 existe cópia entre os dois primeiros.
- [ ] Verificar lesão e suspensão com controles positivos e negativos separados. Investigar empréstimo com caso conhecido. Repetir a identificação nativa nas demais builds antes de estender a leitura.

### Diagnóstico médico experimental

Na imagem acima, 0xD2130A e 0xD21317 instalam em +12 e +24 as vftables
0x015E9848 e 0x015E9884. O RTTI identifica DEL_ARRAY de ponteiros para
PLAYER_INJURY e PLAYER_BAN. Os marcadores legados 0x015E9858 e 0x015E9894
ficam 16 bytes adiante. Esta diferença é específica dessas duas comparações.
O relatório distingue matches (legado) de native_matches (RTTI).
O vínculo da estrutura com B+48 (P−244) ainda é uma hipótese. Mesmo com
ambas as tabelas presentes, a coleta não interpreta +20 ou +32 como flags
nem autoriza operações médicas. Um candidato nulo ou ilegível é inconclusivo.

Com o jogo pausado, executar na raiz do projeto no PowerShell.

```powershell
py -3 -m tools.index_probe
py -3 -m tools.hybrid_career_probe
py -3 -m src.fm2008 --player 2882
py -3 -m src.fm2008 --staff 2882
```

Na partida de referência, comparar os nove IDs acima. Conferir unmapped,
errors e reviews em conjunto. A triagem reviews cobre divergências entre
campos compartilhados, ausência de atributos e faixas de CA/PA técnicas.
Ela não certifica contratos, saúde ou persistência. A quantidade de híbridos
pode mudar entre partidas.

## Reteste d986b45 em 05/03/2007

Na saída do operador na 52395, os nove IDs da tabela anterior apresentaram
os dois marcadores nativos em [P−244]+12 e [P−244]+24. Foram 18 correspondências
nativas e nenhuma legada. A cadeia até as duas listas foi observada nos nove
casos. A função dos bytes seguintes continua em investigação. Nenhuma
divergência compartilhada, erro, revisão ou entrada sem mapeamento.
As reputações local e atual coincidiram novamente nos nove casos.

Sete contratos principais apontaram para Person e resolveram um único clube.
A leitura não retornou contrato para 304138 (Carille) e 2014799 (Tikhonov).
Na coleta anterior, o primeiro não apareceu em equipes e o segundo apareceu
somente na seleção 791. A presença em seleção não estabelece contrato com clube.
O empréstimo continua indeterminado em todos os casos.

### Próxima coleta

Com o jogo pausado, usar `py -3 -m tools.hybrid_medical_probe`. A amostra
padrão inclui os primeiros 200 jogadores comuns indexados, ou todos se houver
menos, e os híbridos vinculados. Cada chave de pairs_20_32 representa os bytes
brutos +20/+32 em decimal. A coleta exibe até dois exemplos por par e agrega
falhas de controles à parte. Para comparar casos conhecidos, usar
`py -3 -m tools.hybrid_medical_probe --ids 3301242 315542` com os IDs reais
escolhidos. Registrar na mesma data a condição exibida pelo jogo para cada
ID, distinguindo lesão, suspensão por competição, ambas e nenhuma. Repetir
após mudança de estado. Os bytes podem ser contagens e a presença de uma
entrada pode ter significado diferente da indisponibilidade na próxima partida.
A coleta não percorre os elementos das listas nem altera PlayerStatus.

## Contagens de lesões e suspensões na 52395

Em 05/03/2007, a coleta 911b2fa passou pelos dois marcadores nativos
nos nove híbridos (todos 0/0) e nos primeiros 200 controles, sem falhas.
Foram 186 controles 0/0 e 14 com 1/0, entre eles 352 e 838.
Como PlayerStatus.flag exige igualdade com o marcador legado, essa leitura
retorna indeterminado para os controles observados.

As duas vftables nativas contêm 0x71C900 em +4 e 0x1025730 em +24.
A primeira rotina dimensiona o vetor para (contagem + 1) × 4 bytes.
A segunda percorre o vetor em passos de quatro até atingir o byte em +8
da lista, com comparação assinada. Assim, os bytes +20 e +32 do bloco
são contagens das listas em +12 e +24. Uma contagem positiva não prova
impedimento de jogar determinada partida. Zerar uma contagem isolada
poderia ocultar elementos sem executar o gerenciamento nativo da lista.

A coleta opcional `py -3 -m tools.hybrid_medical_probe --all` usa todos
os jogadores comuns indexados e os híbridos vinculados. Confere cada
elemento de listas não vazias contra as duas vftables RTTI candidatas de
PLAYER_INJURY (0x129ACB8, 0x129ACC4) ou PLAYER_BAN (0x15CAEFC, 0x15CAF08).
verified_lists indica o modo solicitado. Casos recusados ficam fora do
histograma e aparecem em failures ou no próprio híbrido. A tabela de
pares cobre somente controles comuns. Manter o jogo pausado.

## Varredura integral de 05/03/2007 e consulta

Na execução de 063829c com --all, os 7.217 jogadores comuns indexados
e os nove híbridos passaram pelos marcadores sem recusas ou entradas
não mapeadas. Os nove híbridos apresentaram 0/0.

| Entradas de lesão / suspensão | Comuns | IDs para conferência |
| --- | ---: | --- |
| 0/0 | 6787 | 20, 21 |
| 1/0 | 374 | 352, 838 |
| 0/1 | 53 | 301896, 302074 |
| 1/1 | 3 | 120517, 736495 |

São 377 entradas de lesão e 56 de suspensão em 430 jogadores distintos.
As 433 entradas passaram pela validação de tipo. Não houve contagem
superior a um por lista nem híbrido com lista positiva nesta amostra.
O total representa objetos indexados, sem contar o slot final do vetor.

Na build 52395, a consulta detalhada por --player exibe as duas contagens
quando a validação é bem-sucedida. Na API, usar
`from src.fm2008.medical import MedicalCounts` e
`MedicalCounts.from_id(mem, index, 120517)`. Os campos injuries e bans
são quantidades. Falhas de validação ou leitura não equivalem a zero.
A opção --resumido preserva a consulta anterior. As contagens nativas
não alimentam PlayerStatus, prévias, clonagem ou planos de escrita.

Próximo controle em jogo na mesma data e partida — conferir 120517 nas
duas telas, 352 para lesão, 301896 para suspensão e 20 como controle
sem registros. Registrar a competição e a vigência da suspensão antes
de inferir disponibilidade. Repetir após a mudança de estado.

A investigação dos elementos individuais está em [PLAYER_INJURY](player-injury-52395.md).
