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
em P−44 (B+248) e a referência de atributos técnicos fica em P−16.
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
identidades artificiais. A confirmação individual em Windows permanece
pendente. O diagnóstico não homologa automaticamente nem altera a memória.
