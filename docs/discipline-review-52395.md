# Julgamento, recurso e cumprimento na 52395

Extensão somente leitura. Endereços em hexadecimal e deslocamentos em decimal.
Ver [regras e cartões](discipline-52395.md). Os arquivos de partida ficam fora do Git.

## Regra e incidente

D64761 aloca 36 bytes. D6477D chama DF6D20 antes de resolver
_setup_discipline_rules. O construtor inicializa +13 e instala ARRAY<char,char>
(0127F2E8) em +16. DF6B03 e DF6C07 também separam seletor e vetor.
+14 e +15 são provavelmente preenchimento para alinhamento de quatro bytes.
Preservar no diagnóstico bruto. A igualdade da configuração observada de 13
e 15 exclui o índice local e esse intervalo, sem provar identidade de calendários.

DEC084 e DEC95F usam evento+33 e +34. Com regra+11 igual a 1, dois
amarelos não somam ao acumulador convencional e o ramo de expulsão pode
prosseguir se +34 for positivo. No modelo de evento completo, dois amarelos
com expulsão indicam segundo amarelo e zero ou um com expulsão indicam
vermelho direto. Essa classificação requer confrontar a súmula. Nunca usar
o total da temporada como contagem da partida.

DECB18 escolhe evento+36 para dois amarelos, um amarelo ou +48 zero,
senão +35. DECC62 grava 3 em PLAYER_BAN+40 se o código assinado é
positivo e 0 nos demais casos. DEB75E e DEC6ED também gravam 3.
DEA15D e DEA3C0 testam 3. DEA643..DEA670 ajusta o escore no processamento
de recurso em -6000, -4000, -2000 ou zero para valores 0 a 3. Seguem
sorteios com argumentos 12500 e 15000, somas de 3250 e 4250 e comparações
com o campo +112 de outro objeto. Não converter em percentual. O valor
255 não tem interpretação específica comprovada. O uso operacional foi
identificado, o nome original do campo permanece desconhecido.

## Filas do gerenciador

| Objeto | Vetor | Contagem i16 | RTTI do contêiner |
|---|---:|---:|---|
| BAN_APPEAL | +20 | +24 | 015FD364 em +16 |
| FUTURE_BAN | +36 | +40 | 015FD3A0 em +32 |

DE8D00 instala 01601258 e 0160124C nas vistas +0 e +4 de BAN_APPEAL.
DEA0C2..DEA136 registra a chave de Person (+8, copiada de Person+24),
índice de suspensão (+12 via CB7A80, busca por escopo), data (+16),
estado (+24) e ajuste i16 (+26). O índice pode envelhecer. DEBC32
confere o índice novamente e DEBC60 chama DEA870. DEBC65..DEBCBD
aplica estado 2 subtraindo o ajuste das partidas (DE7F70 limita a zero)
ou dos dias. Estado 1 chama CB53B0 para remover. Estado 0 não altera
a pena nesse trecho. O estado inicial pode mudar no julgamento. DEE24A
reconstrói o recurso e lê pela segunda vista.

DEE2B0 aloca 20 bytes para FUTURE_BAN. DE8A70 substitui a punição em
+4 por PLAYER_BAN de 44 bytes, lê a chave +0, o objeto, uma referência
+8 via C50130 e data +12. DEA8BA compara Person+24 e em seguida escopo
e referências. O tipo é identificado pelo RTTI do contêiner e pelo fluxo
de carga, sem presumir vtable própria no primeiro campo. A API lê o núcleo
da punição futura sem expandir Fixture ou a referência +8.

## Aplicação e controles

DE86A0 prioriza prazo em dias não negativo. O término calculado precisa ser
estritamente anterior à data corrente. No ramo por partidas, incrementa +10
e retorna verdadeiro quando o novo valor alcança +9. DEAA51 e DEBB41
usam o retorno para chamar CB53B0, que delega a D20330. Não executar
o incremento por dia nem assumir que toda partida é elegível.

08/03/2007, 59 registros. DECA3D no modo 0 multiplica regra+28 por evento+34.
DECC47..DECC59 guarda a quantidade do evento em +16. DECB90 incrementa
o acumulador separadamente. 28 das 29 expulsões brasileiras coincidem com
a base de uma partida. Cionek (19050795) tem duas, Gláuber (2111461) uma.
Ambos têm +16 igual a 1, acumulador vermelho 2 e +40 igual a 3. DECD5C
passa por CB538F até D201F0, onde D202C3 soma penas compatíveis. Essa
agregação é hipótese para Cionek. A coleta não contém o estado anterior
ao lance. Uma fila vazia hoje não exclui julgamento passado.

## Verificação

    py -3 -m tools.discipline_review disciplina_2007-03-08.json --live --save julgamento_2007-03-08.json

Sem --live, compara apenas a base arquivada. Com --live, manter a partida
pausada. PlayerDisciplineSnapshot.from_id(source, index, player_id) valida
chave e slot de Person, reúne contadores, penas, recursos e punições futuras
e relê os bytes. Divergências interrompem ou aparecem em errors. checked conta
jogadores lidos. changed_ids indica mudanças de conteúdo ou ordem desde a
base. O acompanhamento posterior cobre apenas os IDs da coorte original.
