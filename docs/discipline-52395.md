# Regras disciplinares da 52395

Extensão de leitura para v8_0_2v1. Endereços virtuais em hexadecimal, deslocamentos decimais salvo prefixo 0x. Ver também [PLAYER_BAN](player-ban-52395.md).

## Três índices distintos

DE8990 e DAEB70 seguem [01B1FAB8] e o ponteiro em +0x604. DB720E instala
015FCF70 (RTTI STEP_ARRAY de DISCIPLINE_RULES*, índice char, passo 10),
015FD364 (+16, BAN_APPEAL) e 015FD3A0 (+32, FUTURE_BAN).
DE9B10 percorre contextos. No objeto apontado por contexto+40 há em +68
um DEL_ARRAY_EXTERN de DISCIPLINE_RULES* (015F523C). DE9B87 grava contexto
em regra+4 e tamanho global anterior em regra+0 antes de inserir.
O RTTI identifica os contêineres. Não foi confirmada vtable própria na regra.

* PLAYER_BAN+8 indexa a lista global em DE9D2E. Zero também é um valor observado.
* DE9BD0 consulta Fixture+8, D8E510 e a competição. DE9C60 usa virtual +0x2F8
  para contexto e Competition+0xB0 para índice local. Há desvios por equipe.
  Em DE9D5C, ban+33 diferente de 255 exige igualdade com o índice local.
  Com contexto igual e índice explícito igual há caminho de aceitação.
  255 deixa a decisão ao escopo. DE9CC0 também testa datas, referência de
  competição no escopo 1, Nation em Competition+100 e predicados virtuais
  nos escopos nacionais. O escopo 26 exclui Team+64 igual a 1.
  Team+60 é a categoria observada, separada desse teste.
* Regra+13 seleciona a fórmula DE9120. Regra+32 e +33 participam da
  configuração de data e escopo. Não confundir com os bytes de PLAYER_BAN.

## Cartões

CBA193 instala DEL_ARRAY de PLAYER_BOOKING_COUNT* (015AAFDC) em Player+216.
Vetor +220, quantidade +224. CB5190 procura regra em contador+4.
D3F580 cria os tipos identificados pelo RTTI abaixo.

| Vtable | PLAYER_BOOKING_COUNT e variantes | Particularidade |
|---|---|---|
|015EC824|base|+5 amarelos e +6 acumulador de expulsões|
|015EC83C|POINTS|word +8|
|015EC854|LAST_TEN_GAMES|D3F7A0 conta bits da janela|
|015EC86C|LAST_FIVE_GAMES|byte +8|
|015EC884|LAST_THREE_SEASONS|rotação em D3F880|

D3F550 zera +5 e +6 com limite -1 ou +5 estritamente inferior ao limite.
D3F9B0 limpa antes a janela +8. D3F880 desloca +11 e +12 para +10 e +11
e limpa +12. D75A27 chama DE8E30, que pode limpar apenas +5 em DE8EA3.
A data de disparo de cada política ainda requer observação.

DEC084 usa evento+33 integral quando regra+11 é zero. Caso contrário
conta apenas um amarelo isolado. Regra+12 diferencia o caminho convencional
(0), janela de dez (3), ramo 2 e desvio 8. DEB870 compara patamares antes
e depois, DEB8C8 soma uma sanção por patamar ultrapassado repetindo a última
entrada do vetor em regra+16. DEC1C8 atualiza +5. Tabela parcial DE9A88
para a qual há testes, com cartões que cruzam patamares até o nono.

| Seletor | Entrada | Cartões |
|---|---|---|
|0|DE928D|3, 5, 6, 7, 8, 9|
|1|DE92B6|2 a 9|
|2|DE92DA|3, 6, 9|
|13|DE9269|4 a 9|
|15|DE9797|5, 7, 9|

DEC95F exige evento+34 não zero e exclui dois amarelos quando regra+11 é zero.
DECA32 usa regra+29. Modo 0 multiplica regra+28 por evento+34, 6 desvia,
3 examina dois amarelos. Há outros ramos e atualização de +6 em DECB90.
DECB18 escolhe evento+36 com um ou dois amarelos ou evento+48 zero,
senão +35. DECC62 grava 3 ou 0 em ban+40 conforme teste positivo com sinal.
DEB75E e DEC6ED também gravam 3. Não deduzir a cor do cartão desse byte.

## Evidência de 08/03/2007

7.226 jogadores, 59 registros, todos com +33 igual a 255.
Regra 0 agrega 14 por dias e 3 expulsões internacionais. Escopo 6,
Nation[189] Brasil 1651, reúne as outras 42. Regra 13 tem 20 expulsões
(16 com +40 zero e 4 com 3). Regra 15 tem 9 expulsões (7 e 2 respectivamente)
e 13 punições de uma partida com valor 3 por amarelos. Essa amostra
não distingue os seletores 0 e 2 no primeiro limiar.
As 29 SHORT_FIXTURE têm data de início coincidente e equipes indexadas.
O proprietário atual coincide com +52 em 29, a equipe em 22. As sete
diferenças estão na regra 13. Sem competição direta resolvida ou prova
de participação histórica. Não inferir elegibilidade.

Executar com a partida pausada na mesma data.

    py -3 -m tools.discipline_probe --archive suspensoes_2007-03-08.json --context contexto_suspensoes.json --live --save disciplina_2007-03-08.json

Sem --live valida os arquivos. groups usa regra/motivo/+33/+40 e links
usa regra/equipe/proprietário. Com --live repete a coleta completa, cruza
os registros com multiplicidade, lê regras 13 e 15, categorias e contadores
dos suspensos. Conferir matched, missing, added, issues, booking_reads e rules.
conventional_steps simula 1 a 15 no modo 0. Validar valores do vetor com
novas transições, especialmente o quinto e sexto amarelos e a virada da
temporada. Uma suspensão pode sobreviver ao zeramento do contador.
