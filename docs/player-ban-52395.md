# PLAYER_BAN na imagem 52395

A verificação offline usa python -m tools.suspension_rtti fm.exe e o SHA-256
já fixado em tools.injury_rtti. Não executa código nativo. O programa
identifica as duas vistas de PLAYER_BAN (STREAMABLE, WRITEABLE, READABLE),
a lista proprietária, SI_SHORT_DATE e SHORT_FIXTURE.

## Ciclo de vida

* 0xD204C2 reserva 0x2C bytes. 0xD034B0 instala tabelas 0x015CAF08 e
  0x015CAEFC, inicializa a data por 0xF48180 e copia a data padrão.
  Vários campos recebem -1. 0xD033D0 copia campos e zera o ponteiro
  +36. Uma cópia pode perder o contexto da partida.
* 0xD03490 chama 0xD02ED0 e libera a memória conforme a opção do chamador.
  A vista +4 passa por 0xD033C0. O destrutor trata o objeto opcional +36.
* 0xD03550 e 0xD036A0 leem e escrevem no caminho de EXTRA_PLAYING_DATA.
  A outra interface grava em 0xD038E0 e lê pela vista +4 em 0xD03780.
  0xD03220 trata o discriminador de escopo e a referência conforme o tipo.
  0xD0384E reserva 68 bytes para SHORT_FIXTURE se o indicador estiver ativo.
* Player+48 aponta ao bloco. Nele +24 é DEL_ARRAY de PLAYER_BAN*,
  +28 o vetor e +32 o contador assinado. Não confundir com o auxiliar
  indireto das lesões. Person fica em Player+236 ou +292 no híbrido.
  A API reutiliza a validação de identidade e de ambas as listas.
* 0xD201F0 compara escopos e pode agregar quantidades em +9 ou +12
  (0xD202C5 e 0xD202E2). Um objeto não corresponde necessariamente a
  uma única ocorrência disciplinar.

## Layout em memória

| Offset decimal | Tipo | Evidência |
|---|---|---|
| 0, 4 | duas tabelas virtuais | RTTI com ajustes 0 e 4 |
| 8 | byte | índice no conjunto de regras em 0xDE9D2E, exposto bruto |
| 9, 10 | dois int8 | partidas impostas e cumpridas |
| 12 | int16 | duração em dias, negativa fora do modo calendário |
| 14 | int8 | motivo |
| 16 | int16 | valor associado ao motivo, interpretação numérica para 0 e 1 |
| 20 | SI_SHORT_DATE | início, ordinal em 24 e ano em 26 |
| 28 | int32 | índice contextual, não ID universal |
| 32 | int8 | escopo |
| 33 | byte | filtro comparado a +176 do contexto em 0xDE9D65, 255 dispensa a comparação |
| 36 | ponteiro | SHORT_FIXTURE opcional, data +8 e lados +52/+56 |
| 40 | byte | influencia cálculo em 0xDEA643, significado em aberto |

Não atribuir semântica a lacunas de alinhamento. 0xD02F60 traduz 0 em
amarelos, 1 em pontos, 2 em expulsão, 3 em três advertências nas últimas
dez partidas e 4 em indisciplina. 0xDEB74D cria uma expulsão e escreve
1 em +16. Isso não distingue sozinho vermelho direto de segundo amarelo.
0xDEC3DF recebe motivo e valor da regra. O campo +16 não é o saldo.

0xD039C0 e 0xDE9CC0 distinguem competição (1), copa nacional (5),
liga nacional (6), nacional (10), continental (15), internacional (20),
global (25) e restrição de clube (26). Para 1, 0xD030E0 chama 0xC21690
com ECX=0x1B1ECD0 e tabela em +20. A sonda exige correspondência com
a liga indexada. 5, 6 e 10 passam por 0xC21810, 15 por 0xC216D0.
Preservar o índice bruto quando a competição não for individual ou
não puder ser resolvida. Equipes atuais vêm de Team+180/+184 e o
proprietário de Team+56. Esses vínculos não demonstram o clube à época
da punição. Os lados de SHORT_FIXTURE são evidência independente.

## Cumprimento

0xDEBAC7 obtém cada suspensão por 0xCAEEE0. O chamador testa
0xDE9CC0 em 0xDEBAF1. São comparados início, limite calculado, regras,
filtro e escopo. Existe ainda uma exceção na mesma data em 0xDEBAFE.
Não deduzir elegibilidade apenas do contador.

Em 0xDE86A0, se +12 é não negativo, 0xF49020 soma a duração à data.
A condição de remoção é fim estritamente anterior ao relógio global
0x1B1EE10. A igualdade não basta. Caso contrário, se +9 é não negativo,
o jogo incrementa +10 e compara cumpridas >= impostas. 0xD03C83 exibe
a diferença. Se ambos os modos aparecem, o leitor informa misto.
0xDEBB50 encaminha a remoção a 0xCB53B0 e 0xD20330 busca o ponteiro
exato e chama a virtual +12 da lista. A API não chama nenhuma dessas rotinas.

## Coleta

Executar python -m tools.suspension_probe --all --save suspensoes_2007-03-08.json
na partida pausada. Para uma consulta usar --ids 120517 736495 22006061
no lugar de --all. PlayerSuspensionSnapshot.from_id(source, index, id)
relê os blocos antes de devolver o resultado. A ferramenta também procura
os vínculos atuais de equipe para os selecionados.

A coleta antiga só detalhou jogadores lesionados. No dia 08/03 os pares
lesões/suspensões 0/0, 1/0, 0/1 e 1/1 eram 6790, 377, 57 e 2.
Somente os dois últimos com ambos os registros têm identidade recuperável
nesse arquivo. baseline_match compara totais e esses dois IDs. Não comprova
a identidade dos outros 57, a regra de uma competição ou o cumprimento.
A nova leitura dos 59 e uma segunda captura após partida elegível são
pendentes. A API exige v8_0_2v1. Não foram portados endereços a outras builds.

## Resultado da primeira coleta dinâmica de 08/03/2007

O arquivo completo confirmou os quatro totais, 59 IDs suspensos distintos,
59 registros na vista primária, nenhum híbrido suspenso e zero erros nas
5193 equipes. Os três controles individuais coincidiram com a execução completa.
Os 14 registros por prazo apresentam motivo -1, valor 0 e nenhuma partida
associada. O ramo 0xDED3A3 grava -1. A API conserva o código e exibe
nao_especificado. Não há evidência do motivo concreto nesses casos.

As 13 punições de amarelos usam valor 3, uma partida e data padrão.
As 32 expulsões incluem 29 nacionais com SHORT_FIXTURE e três internacionais
sem essa referência. Todos os 45 saldos por partidas têm cumpridas zero.
A amostra não testa o incremento nem a remoção futura.

O índice +8 tem valores 13 (20), 15 (22) e 0 (17). +33 vale 255 em todos.
+40 vale 0 em 23 expulsões com partida e 3 nas outras seis. Vale 255
nos 30 registros sem partida. Em 0xDECC62..0xDECC7A o byte local positivo
gera 3, caso contrário 0. 0xDEB75E também grava 3 diretamente. Esses
dados não discriminam segundo amarelo de vermelho direto.

Nenhum escopo 1. Os 42 escopos 6 usam índice 189. 0xD03050 copia o
campo +24 da referência e 0xD03100 chama 0xC21810. Consultar a nação
pela tabela global +48 e conferir índice e ID. Nas 29 partidas a data
coincide com o início. Em 22 casos o jogador aparece na equipe +52 e
em sete há apenas coincidência nominal com outra equipe. Conferir os
proprietários por ID com python -m tools.suspension_context
suspensoes_2007-03-08.json --save contexto_suspensoes.json na mesma data.
