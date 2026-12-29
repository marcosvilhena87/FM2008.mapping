# Fase 14.5 — Coleta dinâmica de campos candidatos

Base: main pós-PR #17, `30cfda52f251362bbfb769260f285693df70558f`.
Esta entrega prepara a coleta, NÃO conclui a homologação. O ambiente
de desenvolvimento é Linux, sem processo FM 2008 ou partidas reais.
Na entrega inicial, nenhum registro real havia sido capturado; veja os resultados posteriores abaixo. Nenhum campo novo foi autorizado.

## Preparação no Windows

1. Use uma instalação própria do FM 2008 e uma cópia descartável de
   uma partida. Mantenha uma única instância aberta e pause o jogo.
2. Abra PowerShell na raiz do repositório, na revisão desta fase.
   Python 3.12 é a versão usada no CI.
3. Confira versão/build do jogo. Localize a entidade pela pesquisa do
   editor (`py -3 -m src.fm2008 --buscar "Nome da entidade"`) e anote seu ID.
   O ID de clube não é necessariamente ID da equipe.
4. Anote a observação independente visível no jogo, incluindo moeda,
   escala, estado e data quando relevantes. Não use o valor candidato
   do próprio diagnóstico como observação independente.

A nova ferramenta `tools.field_capture` utiliza apenas `windows.game()`,
verifica a build detectada contra a indicada e chama `field_probe`.
A sonda tem controles adicionais: bônus de presença/clean sheet e salário
em GBP, vizinhos +69/+71 de Skills, códigos e destinos resolvidos de
Relations, seis indicadores nacionais e contagens de equipes de clube.
Nenhum novo ponteiro candidato é seguido. Nenhum mecanismo de gravação
ou ajuste do processo é introduzido.

## Primeiro experimento: contrato

Exemplo (ID 12345 e valores são placeholders, substitua pelos reais).
A build 52512 é apenas exemplo; repetir nas demais.

```powershell
py -3 -m tools.field_capture capture contract 12345 --build 52512 --experiment contrato_01 --stage before --observed "Bônus por gol exibido no jogo: INFORMAR VALOR E MOEDA" --output contrato_01_antes.json
```

Depois de uma mudança legítima no jogo (renegociação com somente o
bônus-alvo alterado, se possível), pause novamente e repita para a
mesma entidade, mesma build e mesma partida:

```powershell
py -3 -m tools.field_capture capture contract 12345 --build 52512 --experiment contrato_01 --stage after --observed "Novo bônus no jogo: INFORMAR VALOR E MOEDA" --output contrato_01_depois.json
py -3 -m tools.field_capture compare contrato_01_antes.json contrato_01_depois.json --output contrato_01_comparacao.json
```

Envie os dois JSON originais e, se possível, a comparação e imagens
do jogo. A ferramenta recusa sobrescrever evidência, trocar build,
entidade, caso, carreira, experimento, origem declarada ou etapa e
retroceder a data da partida. A origem declarada não atesta
autenticidade de um arquivo externo; o resultado sempre mantém
`homologated: false`. Não exporta ponteiro arbitrário nem dump integral.

## Matriz de coleta

| Caso CLI | Entidade | Controle positivo / negativo | Critério específico |
| --- | --- | --- | --- |
| contract | Jogador | Alterar bônus por gol por negociação / alterar apenas presença | Correlacionar +76 com gol separando os outros bônus e moeda |
| hybrid-medical | Jogador-técnico | Lesionado, suspenso, recuperado / saudável | Marcadores +12/+24 no candidato P−244; coincidência não confirma estados, duração ou propriedade. +20/+32 não são lidos no híbrido. |
| medical-control | Jogador comum | Estados conhecidos / saudável | Referência de controle do layout comum; não extrapolar para híbrido |
| skills | Jogador | Evolução de treino / vizinhos estáveis | Byte +70, sem atribuir habilidade por associação isolada |
| relations | Jogador | Vínculo ou intensidade alterado / estável | Byte +5, comparar destino/tipo; não parear automaticamente uma lista reordenada |
| nation | País | Atualização de ranking / indicadores estáveis | Janela +244..269; não pressupor que ranking ou pontos estejam no intervalo |
| club | Clube | Transferência ou mudança de equipe / elenco estável | Janela +152..155 comparada à contagem de cada equipe; somatório não é prova |

Repita cada caso em pelo menos dois indivíduos/entidades e mais de uma
transição independente em cada uma das builds 44497, 48774, 52395 e 52512.
Faça controles negativos, registre casos ilegíveis, ausência de
mudança e possíveis colisões. Não use operações de escrita do editor
durante a coleta. Identidade, proprietário, base, largura, escala,
significado e persistência exigem evidência independente e repetível.

| Build | Capturas reais verificadas | Situação |
| --- | ---: | --- |
| 44497 | 0 | Pendente |
| 48774 | 0 | Pendente |
| 52395 | 0 | Pendente |
| 52512 | 0 | Pendente |

A avaliação do tipo/duração médico no híbrido e dos endereços FIFA
pode exigir investigação adicional além das janelas atuais. Este
protocolo não varre memória arbitrária nem autoriza hipóteses.
A matriz de 59 funcionalidades / 158 campos editáveis não é ampliada.
Homologação das 236 combinações funcionais em partida real: 0/236.

## Testes

```sh
python -m unittest discover -s tests -v
python tools/validar.py
python -m tools.auditoria_global --original /caminho/original
```

Os testes de coleta são sintéticos, incluindo as quatro builds, casos
incompatíveis, recusa de sobrescrita e origem declarada sem homologação.
A execução do caminho de coleta real exige Windows.

Validação local inicial: 379 testes coletados, 376 aprovados, 3
ignorados por exigirem Windows; nenhuma falha. Validador: 59 itens;
auditoria global: 1.375 métodos com corpo, 199 candidatos e 262
chamadas de escrita. A tentativa de captura real em Linux foi recusada
sem produzir arquivo de evidência.

## Evidência inicial em partida real: build 52395

Transcrição fornecida pelo operador (Windows, Python 3.14.3, build
detectada 52395). O carregador reportou 5187 equipes, 1339 ligas, 6698
entradas no vetor de jogadores, 21394 pessoas, 3550 índices de comissão
e vetor de nações com 230 entradas. A tela atual resolveu um treinador
humano. O índice produziu seis falhas de Player e três de Nation.

| Player slot | Tag lida em +0 | Referência de nome em P+280 | Falha em nome+36 |
| --- | --- | --- | --- |
| 42 | 0x015ea0d4 | 0x10 | 0x34 |
| 221 | 0x015ea0d4 | 0x210 | 0x234 |
| 234 | 0x015ea0d4 | 0x2 | 0x26 |
| 413 | 0x015ea0d4 | 0x30 | 0x54 |
| 2336 | 0x015ea0d4 | 0x2 | 0x26 |
| 3033 | 0x015ea0d4 | 0x10 | 0x34 |

O RID 754 IL_0355–IL_0364 inicializa a translação 236 e o marcador
22721556 (0x015ab414); RID 758 despacha a família 8.0.2. A busca
por inteiro literal 22978772 (0x015ea0d4) nos 1375 corpos CIL não
encontrou ocorrência. Isso não identifica a semântica do tipo alternativo:
não presumir jogador cinza, objeto temporário, posição, pessoa ou
equivalência em outra build. RIDs 759–779 consultam a lista de Player
e não constituem prova de que todos os seus objetos tenham esse layout.

As três falhas Nation nos slots sintéticos 230/231/232 foram produzidas
por referências baixas 0x310, 0xc17, 0xc49 dos campos interpretados
como nacionalidade de três entradas indexadas como jogador com ID zero.
O tipo dessas três entradas ainda precisa ser revalidado na partida.
Não atribuir as falhas ao vetor original de países.

**Correção de indexação:** verificar a palavra de tipo em P+0, antes
de ler P+236 ou qualquer ponteiro de nome. Entradas desconhecidas são
registradas em `Index.unmapped_players` e em `Index.issues`; nenhuma
é apresentada como jogador convencional ou gravável. A auditoria de
propriedade da Fase 14.3 não foi relaxada. A ausência de layout comprovado
continua a impedir uma autorização segura de escrita global.

Executar na revisão atualizada, na mesma partida:

```powershell
py -3 -m tools.index_probe
```

O relatório exibe slots e tipos desconhecidos, referências nacionais
baixas ainda presentes nas entidades indexadas e as ocorrências
restantes. Comparar com os dados acima. A correção não pretende
eliminar os avisos de tipos não mapeados nem prova a recuperação de
funcionalidades desses objetos.

Validação local da revisão: 381 testes coletados, 378 aprovados, 3
ignorados por exigência de Windows. Os novos casos verificam exclusão
de layout desconhecido antes de ler nomes/nacionalidade, preservação
da outra entidade e manutenção de aviso para referência nacional
inválida em jogador de tipo conhecido. Nenhuma nova escrita.

## Contratos: observações independentes e falha de sondagem (52395)

Evidência fornecida pelo operador, jogo real em 31/12/2007, Flamengo
(ID 322). Valores monetários em GBP, conforme as telas fornecidas.

| Jogador | ID | Salário na tela/semana | Prêmio por gol na tela | Salário lido | Candidato +76 |
| --- | --- | --- | --- | --- | --- |
| Leonardo Moura | 127913 | 5500 | 140 | 5557 | 138 |
| Diego Tardelli | 8825510 | 3400 | 325 | não coletado | não coletado |

A proximidade de 138 e 140 é indício, não confirmação do endereço nem
da regra de arredondamento. A tela de Tardelli registra contrato
profissional com datas 24/12/2007–31/12/2012 e cláusula de rescisão
de GBP 16.250.000; a ausência de informação de empréstimo nessa tela
não demonstra ausência de empréstimo na memória.

A coleta de Tardelli abortou com WinError 299 em
`LoanContract.read -> word(mem, ptr) -> ReadProcessMemory`.
A sequência do RID 368 segue o segundo alvo do descritor contratual
(+4), testa se é nulo e compara a palavra de tipo com 22335388.
O endereço que falhou não foi fornecido no traceback; não é possível
determinar se o alvo era obsoleto, outro tipo ou inacessível por outra
razão. O erro ocorreu antes de a sonda emitir o candidato +76.

Correção restrita à coleta: `loan_diagnostic` distingue
`ponteiro_nulo`, `ponteiro_invalido`, `marcador_ilegivel`,
`marcador_divergente`, `presente` e `nao_aplicavel` (híbrido).
A sondagem opcional do marcador pode falhar com OSError sem descartar
o contrato principal; não se declara ausência de empréstimo nesse caso.
A leitura do descritor, do contrato principal e dos dados de um
empréstimo reconhecido continua estrita. Releitura de vínculos,
identidades e blocos capturados continua obrigatória. As APIs normais
de Player/Contract e as proteções de escrita não mudam. Nenhum endereço
novo comprovado nem escrita autorizada.

Repetir na mesma partida, sem avançar a data, na revisão corrigida:

```powershell
py -3 -m tools.field_probe player 8825510
```

Testes locais: 385 coletados, 382 aprovados, 3 ignorados por exigência
de Windows; 4 novos testes (subcasos das quatro builds) simulam
OSError 299, classificações de marcador, falhas obrigatórias e mudança
de vínculo/marcador. Validador: 59 itens; auditoria CIL: 1375 corpos,
199 candidatos, 262 chamadas de escrita. A confirmação dinâmica da correção em Windows era pendente nesta revisão; veja o reteste abaixo.


## Experimentos reais fornecidos pelo operador — consolidação 52395

Origem: transcrições do PowerShell e imagens do próprio FM 2008
fornecidas pelo operador na discussão do PR #18. Não são testes
automatizados, nem arquivos autenticados pelo ambiente de CI.
Os relatórios de comparação mantêm `homologated: false`.

### Observações contratuais transversais

| Jogador | Data | Salário UI | Salário lido | Prêmio gol UI | Contract+76 | Clean sheet lido |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Leonardo Moura (127913) | 31/12/2007 | 5500 | 5557 | 140 | 138 | 0 |
| Diego Tardelli (8825510) | 31/12/2007 | 3400 | 3374 | 325 | 337 | 0 |
| Bruno (8832803) | 31/12/2007 | 6750 | 6849 | não exibido | 0 | 2054 |

A UI de Bruno mostra prêmio de 2100 por jogo sem sofrer gols.
O reteste real de Tardelli após 60ec078 concluiu com
`loan_diagnostic.state=ponteiro_nulo`; a condição anterior de
marcador ilegível não foi reproduzida. CI 52040823137: Ubuntu e
Windows aprovados. Nenhuma confirmação da causa do WinError 299.

O experimento tardelli_01 foi recusado por retrocesso de data
(31/12/2007 → 29/12/2006). Preservar ambos arquivos, sem contornar
a validação. O valor observado digitado 500/3400 era incompatível
com a tela posterior (prêmio 350, salário 3500); não usar como par
longitudinal.

### Comparações longitudinais em carreira com Flamengo

| Experimento | Data anterior → posterior | Salário UI | Salário bruto | Prêmio gol UI | Contract+76 |
| --- | --- | --- | --- | --- | --- |
| tardelli_02 (8825510), positivo | 29/12/2006 → 01/01/2007 | 3500 → 3500 | 3527 → 3527 | 350 → 600 | 352 → 606 |
| leomoura_01 (127913), negativo | 04/01/2007 → 08/01/2007 | 4900 → 5750 | 4887 → 5742 | 140 → 140 | 138 → 140 |

Ambos os pares foram aceitos por `tools.field_capture compare`.
Bônus de presença e clean sheet ficaram em zero. Tardelli teve
mudança de papel no elenco e data de início; Leonardo teve mudança
da cláusula de rescisão e da data de início. O resultado negativo
não é invariância binária: +2 no candidato, apesar de +855 no
salário bruto. Não presumir regra de conversão/arredondamento.
O conjunto sustenta fortemente a semântica de prêmio por gol
na leitura da build 52395; propriedade, largura, gravação segura
e generalização nas outras builds não estão homologadas.

### Recarga da partida

O operador informou encerramento e reabertura do FM 2008 e
forneceu duas sondagens em 08/01/2007:

| Jogador | Salário esperado | Salário após recarga | Candidato esperado | Candidato após recarga |
| --- | ---: | ---: | ---: | ---: |
| Tardelli | 3527 | 3527 | 606 | 606 |
| Leonardo Moura | 5742 | 5742 | 140 | 140 |

Os quatro valores permaneceram iguais aos últimos resultados
longitudinais (Tardelli antes em 01/01, Leonardo em 08/01).
Não houve captura pareada de Tardelli imediatamente antes de fechar;
não afirmar estabilidade de todos os campos entre 01 e 08/01.
Trata-se de persistência observada de contratos alterados pelo
próprio jogo, não de teste de escrita do editor. Nenhum campo novo
autorizado. Homologação global real permanece pendente.

### Relações e atributos

Bruno: Relation+5 alterna 255, 0 e 78, inclusive tipos 1/3 com
valores distintos em +5. Tardelli: novo registro 0/71, sem alvo
resolvido, valor 18 em 01/01 e 27 em 08/01; Leonardo: registro 0/71
valor 28 em 01/01 e 04/01, 42 em 08/01. +5=0 nos registros
observados desse tipo. Não prova que 0/71 denote renovação,
estado emocional ou prazo. A recarga mantém o registro.
Bruno: Skills+69=75, +70=80, +71=70. UI confirma os vizinhos
GkThrowing=15 e Anticipation=14 em escala 20. Resistência e
impulsão também exibem 16, mas já têm offsets +91 e +93.
O byte +70 continua sem nome. Estados médicos null não equivalem
à ausência confirmada pela UI.

### Política de conclusão

- Build 52395: dois pares experimentais reais relatados e duas
  sondagens pós-recarga; forte corroboração de Contract+76 em leitura.
- Builds 44497, 48774 e 52512: testes sintéticos existentes,
  sem experimento real equivalente relatado nesta fase.
- Nenhuma alteração na lista de campos graváveis, nem promoção
  automática de candidato. Investigar conversão, largura e
  propriedade; repetir controle em outras builds e em novas
  transições independentes conforme matriz de coleta.
- PR #18 permanece em rascunho.


## Ranking mundial FIFA — investigação real 52395 (08/01/2007)

Fonte: transcrições e tela do ranking mundial do FM 2008 fornecidas
pelo operador; PR #18, discussão. A competição 1301385 resolve como
Campeonato do Mundo; sua cadeia de standings (RID 305) não retorna
classificação vinculada. Não confundir standings e ranking FIFA.

### Nation e resultados negativos

A janela Nation+244..269 dos cinco países confirma os seis
indicadores já mapeados, porém +260=3 e +264=4 em todos, apesar
de ranks distintos. +252 é compartilhado, +256 varia. A leitura
limitada e validada de +256 mostra três referências com diferenças
de 12 e quarta nula; os 15 intervalos referenciados repetem
0x0166a398 em +0 e 0x0166a38c em +4, com +8 variável. Hipótese
de vetor 3/4, finalidade não demonstrada nem associada ao ranking.
Busca por nove pontos consecutivos em LE16/LE32, stride até 256,
examinou 291717120 bytes dos blocos legíveis e não achou candidato.
Não exclui estruturas não ordenadas, indiretas ou não abrangidas.

### Estruturas candidatas encontradas

Busca por ID/ponteiro e pontos em +6, sem divisor, confirmou cinco
países; ampliação confirmou os nove abaixo e 34 ocorrências
impressas (25 ID, 9 PTR). Em todas, +4 LE16 coincide com a posição,
+6 LE16 com os pontos; +8 LE16=0, portanto LE32 em +6 também
coincide. Não confundir estas larguras sobrepostas.

| País | ID | Rank UI e lido | Pontos UI e lidos |
| --- | ---: | ---: | ---: |
| Brasil | 1651 | 1 | 1648 |
| Itália | 776 | 2 | 1550 |
| Argentina | 1649 | 3 | 1478 |
| França | 769 | 4 | 1462 |
| Inglaterra | 765 | 5 | 1434 |
| Holanda | 784 | 6 | 1322 |
| Espanha | 796 | 7 | 1308 |
| Portugal | 788 | 8 | 1300 |
| Alemanha | 771 | 9 | 1228 |

PTR: segmento reconhecido de 66 registros (passos de 24) entre
0x1bcb2958 e 0x1bcb2f70; há outras ocorrências fora desse segmento.
ID: três grupos de ocorrências (passos de 12), um segmento de 161
registros entre IDs em 0x0db2cf6e e 0x0db2d6ee. Os endereços são
observações da sessão, não constantes de implementação.

Brasil em ID−2 decodifica <HIHI> = (189,1651,1,1648).
Hipótese de registro de 12 bytes: slot u16 +0, ID u32 +2,
rank u16 +6, pontos brutos u32 +8. A extensão por prefixos
consecutivos cobre 72 registros (126..197) e interrompe em lacunas;
não implica fronteira de tabela. Não extrapolar base pelo ordinal.

**Validação com vetor Nation:** 160 dos 161 registros ID têm
prefixo igual ao slot indexado e ponteiro do vetor correspondente.
Exceção: Uganda ID 52, prefixo 10, slot 47, rank 99, pontos 270;
não corrigir automaticamente, descartar como registro elegível
na sonda estrita e manter divergência explícita. Semântica de
ranking e pontos tem forte corroboração transversal em 52395,
mas proprietário, limites definitivos, autenticidade das cópias,
largura efetiva, atualização temporal e persistência FIFA não
foram homologados.

### Ferramenta experimental reutilizável

```powershell
py -3 -m tools.fifa_probe --anchor 1651 --anchor 776 --anchor 1649 --anchor 769 --anchor 771
```

A ferramenta busca assinaturas dinâmicas de slot/ID obtidas do
vetor atual (até 16 âncoras; sem pontos, ranks ou endereços fixos),
em blocos legíveis já abrangidos pelo carregador. Agrupa registros
ID com incremento estrito de slot (permite lacunas), mínimo 8,
variedade de posições/pontos, rank dentro do catálogo e pontos
brutos u32 <=65535 como filtro conservador desta sonda, não limite
funcional comprovado. Revalida registros, IDs, ponteiros do vetor
e data, relata limites e discrepâncias reconhecíveis, mantém
cópias independentes e sinaliza conflitos. Não segue ponteiros
candidatos e não escolhe uma tabela autoritativa. `--full` mostra
todos os registros aceitos; sem a opção, são exibidos os 15
melhores em cada segmento. O algoritmo não garante cobertura
integral de tabelas com lacunas, formatos diferentes, segmentos
curtos ou regiões fora da faixa do scanner. O formato PTR não é
resolvido por esta ferramenta.

Validação local: 390 testes coletados, 387 aprovados, 3 ignorados
por exigirem Windows; 5 novos testes (incluindo subcasos das
quatro builds) cobrem cópias divergentes, prefixo incompatível,
fronteira de blocos, falso positivo curto, vetor/registro
alterado e âncora inexistente. Matriz: 59 itens válidos.
Rodar a sonda no Windows 52395, com tela FIFA aberta e depois
fora dela, após recarga e após atualização real do ranking.
Não promover campos FIFA à API normal ou autorizar escrita.

### Primeira homologação operacional da sonda em Windows (relato do operador)

Tela final FIFA confirma posições até 208; pontos 0 legítimos para
Aruba (197) a Timor Leste (208). Bhutan 187/24, Comoros 199/0,
Montenegro 204/0 e Timor Leste 208/0 coincidem com registros
observados anteriormente. A primeira execução de `fifa_probe`
(ea1a734) com nove âncoras em 08/01/2007 examinou 292192256 bytes,
encontrou 20 sementes e aceitou um segmento ID com 118 registros
distintos de slot 52 a 174, 0x0e42a6a8..0x0e42ac24. Limites:
ID não resolvido e fora da faixa diagnóstica. Somente três das
âncoras (Itália, França, Alemanha) estão no segmento; Aruba 197/0
e Belize 198/0 foram preservados. Não houve conflitos, mas apenas
uma cópia foi aceita, portanto ausência de conflitos não confirma
equivalência entre cópias. Rank e pontos ainda não homologados
para todas as 208 posições. A busca anterior manual observou
161 registros em outra cópia; não afirmar que ela deixou de
existir, pois a primeira sonda não detalhava sementes rejeitadas.

### Extensão diagnóstica ID e PTR

A versão seguinte procura candidatos por slot+ID (passo 12) e
ponteiro de Nation (passo 24, sem exigir ordem crescente de slots
neste último; exige identidade única). Âncoras PTR exigem registro
vizinho plausível para reduzir falsos positivos ao buscar palavras
de ponteiro comuns. Mantém limites conservadores, captura e
reverifica os dados aceitos e não escolhe fonte autoritativa.
O relatório acrescenta resultados por tipo de semente, exemplos
limitados de rejeição (até 24), motivos de limite separados para
rank e pontos, número de países e posições positivas distintas,
além de conflitos. Os números são cobertura observacional, não
validam tabela completa. A sonda continua limitada aos blocos
legíveis existentes; não segue referências secundárias e não
promove os campos à API normal. A execução real da nova extensão
está pendente.

Validação local: 392 testes coletados, 389 aprovados, 3 ignorados
por exigência de Windows; 7 testes específicos, incluindo cópias
ID/PTR em ordem distinta nas quatro builds e motivos de rejeição.
Matriz 59 itens válidos. Nenhuma escrita autorizada.

### Reteste real da extensão ID/PTR (44bec5a)

Em 08/01/2007, build 52395, com as nove âncoras 1651, 776,
1649, 769, 771, 131012, 919586, 62002127 e 5626837, o operador
forneceu relatório de 292192256 bytes examinados e 29 sementes
(20 ID, 9 PTR). Foram aceitos dois segmentos:

| Tipo | Passo | Primeiro registro | Último registro | Registros |
| --- | ---: | --- | --- | ---: |
| ID | 12 | 0x0e42a6a8 | 0x0e42ac24 | 118 |
| PTR | 24 | 0x1bcb2958 | 0x1bcb2f70 | 66 |

A união contém 150 países e 150 posições positivas distintas;
34 países estão nas duas estruturas, sem conflitos reportados.
Cobertura observacional em relação às 208 posições exibidas na UI:
72,12%, faltando 58 posições. Não equivale a homologação integral.
O segmento ID repete o resultado anterior. O limite superior agora
explicita País de Gales (ID 801, slot 175, rank 56) em 0x0e42ac30,
com pontos_raw_u32=1022062529 (0x3ceb6fc1); rejeição por faixa.
Não reduzir a largura ou ignorar a divergência para aprovar a linha.
O PTR tem ponteiros não resolvidos em ambos os limites.
Sementes ID: 2 já cobertas, 1 aceita, 3 fora da faixa de pontos,
14 curtas/sem variação. PTR: 4 cobertas, 1 aceita, 4 curtas/sem
variação (2 linhas cada). Não se demonstrou o proprietário da
estrutura ou a natureza das sementes rejeitadas. Próximo controle:
repetir com a tela FIFA fechada, mesma data e --full, depois após
recarga e atualização real do ranking; comparar por ID e não por
endereço absoluto. Manter authoritative_table=null, homologated=false
e campos FIFA indisponíveis para gravação. CI do 44bec5a:
52129458835, concluído com sucesso; não substitui teste real.

### Controle fora da tela FIFA — 08/01/2007

Relatório integral fifa_fora_da_tela.json fornecido pelo operador,
seguindo a instrução de navegar para fora da tela FIFA sem avançar
a data. Mesma build, nove âncoras, 292192256 bytes e 29 sementes.
Os dois segmentos preservaram endereços, contagens e limites;
30/30 linhas anteriormente exibidas (15 por segmento) coincidem
em ID, slot, rank, pontos e endereço. Não havia relatório integral
anterior para afirmar invariância das 184 linhas. União: 150 IDs,
150 posições positivas, 34 IDs compartilhados sem conflitos.
Na comparação com as duas telas enviadas, 22/28 posições iniciais
e 22/28 finais estão presentes e coincidem em identidade, posição
e pontos, inclusive sete pontuações zero. As quatro âncoras
Bhutan, Comoros, Montenegro e Timor Leste não integram segmentos
aceitos. O resultado indica disponibilidade fora da tela na mesma
sessão, não demonstra ausência de cache persistente. Nomes do JSON
apresentam mojibake de codificação; comparação por ID e valores
numéricos, não por texto corrompido. Próximo controle: salvar e
reiniciar o processo, recarregar a mesma partida/data sem abrir
ranking FIFA, repetir a captura integral com as mesmas âncoras.
Manter homologated=false e authoritative_table=null.

### Controle após reinicialização do FM — 08/01/2007

Relatório fifa_apos_recarga.json fornecido após instrução de
reiniciar o FM, carregar a mesma partida sem abrir a tela FIFA
nem avançar a data. Build 52395, mesmas nove âncoras, 292921344
bytes examinados, 16 sementes. Nenhum segmento ID aceito (nove
sementes rejeitadas por ranking fora da faixa, todas do Brasil
com rank 1541). PTR: duas sementes aceitas, duas cobertas, três
curtas/sem variação. Segmentos PTR de passo 24:

| Primeiro | Último | Registros |
| --- | --- | ---: |
| 0x19e42200 | 0x19e42428 | 24 |
| 0x19e42458 | 0x19e42800 | 40 |

Há uma lacuna de um registro em 0x19e42440 com ponteiro não
resolvido; não se assume seu significado. União de 64 IDs e
64 ranks positivos, sem conflitos. Comparação com a coleta
integral anterior (fora da tela): 63 IDs comuns à união antiga,
63/63 rank e pontos idênticos; restrito a PTR, 62 comuns e
62/62 iguais. Dois IDs novos em PTR (759 rank 42/660; 129532
rank 172/50), dos quais somente 129532 é novo na união histórica.
Quatro IDs PTR antigos ausentes dos segmentos atuais (381,
376, 769, 770). O resultado comprova reprodução observacional
parcial de valores e formato PTR em endereços diferentes,
mas não a persistência de todos os dados ou a fonte autoritativa.
A ausência de ID aceito sugere possível cache ou outra forma de
armazenamento, sem provar sua inexistência. Próximo controle:
abrir a tela FIFA nesta mesma sessão e data e repetir com as
mesmas âncoras e --full, sem recarregar. Não promover escrita,
nem alterar homologated=false/authoritative_table=null.

### Controle de reativação da tela FIFA — 08/01/2007

Relatório integral fifa_tela_reativada.json recebido após instrução
de reabrir Rankings Mundiais na mesma sessão e data. Build 52395,
mesmas nove âncoras, 292708352 bytes, sete sementes, todas PTR;
duas aceitas, duas cobertas e três curtas/sem variação. Ausência
de sementes ID, inclusive as nove anteriormente rejeitadas. Os
dois segmentos PTR conservam endereços, limites e contagens 24/40;
64/64 registros são idênticos em todos os campos numéricos e
endereço em relação à captura após recarga. A abertura da tela
não reproduziu o candidato ID. Não afirmar que ID seja cache
específico dessa tela. PTR tem forte evidência de estabilidade
nesta sessão, e não de propriedade autoritativa. Próxima coleta:
usar a seleção automática de até 16 âncoras distribuídas pelo
vetor Nation, com --full, para buscar outros segmentos. Não
alterar critérios de validação ou liberar gravação, mantém
homologated=false e authoritative_table=null.

### Correção da seleção automática de sementes

No Windows 52395, a primeira busca automática com --full foi
interrompida por LoadError: Excesso de sementes; reduza as âncoras.
O limite de 4096 funcionou como projetado; a coleta não gerou
relatório válido. Não foi identificado qual padrão excedeu o limite.
Na revisão, a seleção automática de sementes exige rank positivo,
faixa de pontos plausível e vizinho válido (ID e PTR); ID também
verifica correspondência de ID/slot. A expansão continua permitindo
rank zero e pontos zero. A seleção explícita conserva a política
anterior e o limite fail-closed permanece. A opção --kind PTR ou
--kind ID restringe o formato pesquisado; seed_policy indica a
política usada. O filtro pode deixar de localizar segmentos sem
âncora elegível; não demonstra inexistência de dados.
Teste sintético de 4100 ocorrências ID com rank zero nas quatro
builds e teste de modo PTR exclusivo adicionados. Suíte local:
394 coletados, 391 aprovados, 3 ignorados por exigência Windows;
59 itens válidos. A causa específica do excesso e a eficiência
real da correção ainda precisam de validação em 52395.

### Reteste real da busca automática PTR (6d87ed7)

Build 52395, 08/01/2007, --kind PTR --full. O relatório
fifa_busca_ampliada.json confirma conclusão sem exceder limite:
292937728 bytes, 16 âncoras, 14 sementes (3 aceitas, 7 cobertas,
4 curtas). Três segmentos PTR: 98 em 0x19e41618..0x19e41f30,
24 em 0x19e42200..0x19e42428 e 40 em 0x19e42458..0x19e42800.
162 países, 162 ranks positivos, zero conflitos; cobertura 77,88%
das 208 posições. 64/64 registros da coleta após recarga mantêm
rank/pontos; 139/139 IDs comuns ao relatório fora da tela inicial
mantêm rank/pontos. União histórica 173 países (83,17%), não
confundir com cobertura de uma única sessão. As quatro sementes
curtas (5,3,2,2 registros) e seus limites estão todos no mesmo
alinhamento de 24 bytes dos segmentos aceitos; intervalo total
observado 0x19e410c0..0x19e42a28, 272 posições candidatas, não
272 países. A hipótese de uma sequência maior com lacunas requer
leitura limitada ao intervalo revalidado da sessão, resolução
explícita dos ponteiros e manutenção das rejeições; não implica
fonte autoritativa. CI 52134753446 concluído com sucesso.
A busca ID automática combinada ainda não foi retestada em Windows.

### Leitura limitada das lacunas PTR — 08/01/2007

Relatório integral fifa_lacunas.json da build 52395: intervalo
0x19e410c0..0x19e42a28, 272 posições de 24 bytes. Revalidação
dos 162 registros aceitos anteriormente por ID, rank, pontos e
endereço, 162/162 coincidentes. A leitura limitada encontra 202
registros válidos, 202 IDs distintos e 202 ranks positivos
únicos entre 1 e 208 (97,12%). Faltam exatamente ranks 24, 105,
130, 174, 200, 208; tela já identifica Egito (24/840), Djibuti
(200/0) e Timor Leste (208/0). 10 registros com zero pontos são
válidos. Nas telas de 28 posições iniciais/finais estão presentes
27 e 26, respectivamente. Os 70 rejeitados incluem 13 com os
primeiros 16 bytes totalmente nulos, 52 com rank bruto >230,
54 com pontos brutos >65535 (classes sobrepostas). Em todos os
70 rejeitados, LE16 em +21 corresponde exatamente a 456 mais o
índice físico no intervalo; de 456 a 727 nas bordas. Os bytes
iniciais variam e contêm padrões semelhantes a ponteiros.
Evidência de células de 24 bytes com metadados comuns, hipótese
de região de alocação com formatos misturados, não prova de um
vetor FIFA contíguo. A captura não armazenou os bytes +10..23
dos 202 aceitos, portanto não generalizar o padrão de +21 a eles.
Próximo passo: localizar as seis posições por ponteiro Nation
de países ausentes no catálogo observado, confirmar identidade
e valores e identificar a origem das referências. Nenhuma
promoção de escrita ou fonte autoritativa.

### Recuperação das seis posições faltantes — 08/01/2007

Build 52395, transcrição de fifa_seis_posicoes.json fornecida pelo
operador. Busca por ponteiros dos países não incluídos nos 202 IDs,
limitada aos ranks faltantes, examinou 292724736 bytes e retornou
seis candidatos, um para cada posição:

| País | ID | Slot | Rank | Pontos | Endereço observado |
| --- | ---: | ---: | ---: | ---: | --- |
| Benin | 7 | 2 | 105 | 244 | 0x19e41018 |
| República Centro Africana | 13 | 8 | 174 | 48 | 0x19e41030 |
| Chade | 14 | 9 | 130 | 156 | 0x19e41060 |
| Djibuti | 15 | 10 | 200 | 0 | 0x19e41078 |
| Egito | 16 | 11 | 24 | 840 | 0x19e41090 |
| Timor Leste | 5626837 | 224 | 208 | 0 | 0x19e42ad0 |

União com fifa_lacunas.json: 208 IDs distintos, 208 ranks positivos
únicos, conjunto exato 1..208, mesma build/data/sessão relatada;
100% de cobertura numérica observacional, não homologação final.
Egito, Djibuti e Timor Leste correspondem à UI anteriormente
fornecida. Benin, República Centro Africana e Chade ainda precisam
de confirmação visual. Os seis endereços obedecem ao mesmo
alinhamento de 24 bytes: índices -7,-6,-4,-3,-2 e 278 a partir
de 0x19e410c0. A extensão mínima que contém os 208 candidatos
é 0x19e41018..0x19e42ad0 inclusive (286 células de 24 bytes,
6864 bytes). Os 208 não foram relidos em uma única captura
neste experimento; próximo controle é leitura integral e busca
de referências de entrada. Nenhuma estrutura autoritativa ou
permissão de gravação estabelecida.

### Captura integral e vetor ordenado candidato — 08/01/2007

Relatório integral fifa_integral.json (52395): captura revalidada
simultaneamente de 208 IDs distintos e ranks únicos 1..208.
LE16 +21 em todos os 208 registros corresponde a 449 mais índice
físico desde 0x19e41018, consistente com padrão dos rejeitados.
Bytes +10..15 nulos em 204 registros; +12 LE16 varia: Gana e
Guiné Equatorial=1, Finlândia e Geórgia=47. Significado desconhecido.
Não tratar os 24 bytes como payload integral editável.

Busca de referências de entrada para nove registros encontrou
exatamente nove palavras, todas em uma sequência ordenada:

| Rank | Referência | Ptr de registro |
| ---: | --- | --- |
| 1 | 0x19e25ea0 | 0x19e425c0 |
| 2 | 0x19e25ea4 | 0x19e423c8 |
| 3 | 0x19e25ea8 | 0x19e42620 |
| 24 | 0x19e25efc | 0x19e41090 |
| 105 | 0x19e26040 | 0x19e41018 |
| 130 | 0x19e260a4 | 0x19e41060 |
| 174 | 0x19e26154 | 0x19e41030 |
| 200 | 0x19e261bc | 0x19e41078 |
| 208 | 0x19e261dc | 0x19e42ad0 |

9/9 obedecem à fórmula 0x19e25ea0 + 4*(rank-1). Nenhuma
referência está na janela Nation+0..269 do país correspondente.
Hipótese forte de vetor de 208 ponteiros ordenado por rank,
832 bytes, último slot 0x19e261dc, fim exclusivo 0x19e261e0.
Ainda não foram lidos os 208 ponteiros conjuntamente nem identificado
proprietário do vetor; não confundir caminho candidato com raiz
fixa. Próximo controle: comparar todos os slots com os 208 registros
já capturados e buscar referências à base do vetor, com contexto
limitado e validação. Não autorizar gravação.

### Validação integral do vetor e descritor candidato — 08/01/2007

Transcrição de fifa_raiz.json, build 52395. Os 208 slots de
0x19e25ea0 foram validados em ordem de rank; identidade Nation,
ponteiro, rank e pontos coincidem com a captura integral. Busca
pelo ponteiro base retornou duas referências:

| Referência | +0 | +4 | +8 | -4 |
| --- | --- | --- | --- | --- |
| 0x0e46f154 | 0x19e25ea0 | 0xd0 (208) | 0x190 (400) | 0x01557c70 |
| 0x1a02aeb0 | 0x19e25ea0 | 0x043efed0 | 0 | 0x005bdab7 |

Primeira ocorrência tem padrão consistente com descritor
ponteiro/quantidade/capacidade; hipótese de capacidade 400 ainda
não verificada contra alocação ou código. Segunda referência
não tem o mesmo padrão e sua função não foi estabelecida.
Não afirmar que -4 seja vtable ou que 0x0e46f150 seja início
do proprietário. Próximo controle: buscar referências ao endereço
do descritor e ao candidato de objeto imediatamente anterior,
examinar contexto de memória e relações com index/competição.
A localização dinâmica entre sessões e a raiz estável continuam
pendentes; 208/208 leitura observada em 52395, sem permitir escrita.

### Busca negativa de proprietário e sonda de descritor dinâmica

Transcrição de fifa_proprietario.json, build 52395, 08/01/2007:
zero referências alinhadas a nove endereços entre descritor
0x0e46f154 e descritor-32. Não prova inexistência de proprietário:
pode ser estrutura embutida, acesso indireto ou fora dos blocos
abrangidos. O vetor e descritor validados não foram invalidados.

Nova ferramenta experimental tools.fifa_descriptor_probe procura
o marcador observado 0x01557c70 apenas em v8_0_2v1, sem fixar
endereço do descritor, vetor, quantidade ou capacidade. Filtros
diagnósticos: quantidade mínima 8, até tamanho do vetor Nation,
capacidade >= quantidade e <=4096, alinhamento e intervalos
legíveis, máximo 128 cabeçalhos plausíveis. Confere todos os
slots em ordem rank 1..count, identidade Nation/slot, ausência
de duplicidade, pontos brutos até 65535 e estabilidade da captura
e data. Mantém candidatos separados; não seleciona fonte
verdadeira nem autoriza gravação. As outras três builds são
recusadas por ausência de marcador comprovado, não testadas
em partida real. Validação local: 399 coletados, 396 aprovados,
3 ignorados por exigência Windows; 5 testes específicos, 59
itens válidos. Próxima coleta real: comando
py -3 -m tools.fifa_descriptor_probe --full, primeiro na sessão
atual, depois após recarga sem abrir ranking, para comprovar
redescoberta do marcador. Não afirmar raiz estável até essa prova.

### Testes reais da sonda de descritor (9c1e53b)

Relatórios fifa_descritor_atual.json e fifa_descritor_recarga.json,
52395, 08/01/2007. Na sessão atual: 292745216 bytes, seis hits
do marcador observado, um cabeçalho plausível e aceito, zero
rejeições após seleção de cabeçalhos. Marcador em 0x0e46f150,
descritor 0x0e46f154, vetor 0x19e25ea0, quantidade 208,
capacidade candidata 400. 208/208 IDs, ranks, pontos e endereços
coincidem com fifa_integral.json. Redescoberta dinâmica na mesma
sessão comprovada. Após reiniciar e carregar sem abrir ranking,
281808896 bytes, um hit do marcador, nenhum cabeçalho elegível,
nenhum descritor aceito. Não foi comprovada redescoberta entre
sessões, nem se o marcador mudou, se o descritor não foi criado,
ou se o único hit representa outro objeto. O relatório não
expõe contexto do hit filtrado. Próximo controle: abrir ranking
FIFA na mesma sessão pós-recarga, manter data e repetir a sonda.
Não promover a leitura normal de Nation, nem autorizar escrita.

### Redescoberta real após abertura da tela FIFA pós-recarga

Relatório fifa_descritor_reativado.json (52395, 08/01/2007):
292593664 bytes, seis hits do marcador 0x01557c70, um cabeçalho
aceito, zero rejeições após seleção. Marcador em 0x0e4bf400,
descritor em 0x0e4bf404, vetor em 0x1a647a48, count=208 e
capacidade candidata=400. Comparado a fifa_descritor_atual.json:
208/208 IDs, slots, ranks e pontos idênticos, 0/208 endereços
de registros iguais. Redescoberta dinâmica após reinicialização
com abertura da tela FIFA comprovada nessa sessão. Antes da
abertura, nenhum cabeçalho elegível; depois, um. Forte evidência
de dependência da ativação da interface, não prova de que esse
seja o único mecanismo de criação ou de armazenamento persistente.
O marcador permanece igual entre as duas sessões desta build.
CI 52137304720 do commit 9c1e53b concluído com sucesso. Próximo
controle: sair da tela sem avançar e verificar disponibilidade
pós-ativação; depois capturar atualização real do ranking com
mudança observada de posição/pontos, mantendo a mesma carreira.
Apenas leitura diagnóstica; proprietário persistente e escrita
seguem não comprovados; demais builds sem marcador homologado.

### Controles fora da tela pós-ativação e avanço temporal

fifa_descritor_fora_da_tela.json, 52395, 08/01/2007: 293617664
bytes, cinco hits, nenhum cabeçalho elegível. A retirada da tela
correlacionou-se com perda do descritor detectável nessa sessão;
reforça dependência da interface, não exclui outra cópia persistente.
fifa_ranking_atualizado.json, 05/02/2007: 313720832 bytes, seis
hits, um cabeçalho plausível, rejeitado por identidade, posição
ou pontos divergentes. Nenhum descritor aceito, portanto não
há comparação longitudinal válida de pontuação/posição.
A causa não pode ser deduzida do motivo composto original.
O modo experimental --diagnose na sonda realiza captura separada
dos cabeçalhos rejeitados, reporta rank esperado/observado,
identidade Nation e duplicidades, palavras LE16 em +6,+8,+10,+12,+14,
LE32 em +6 e os primeiros 16 bytes, com limites de leitura e
revalidação dos dados lidos. Não relaxa a validação estrita, nem
promove resultado para descriptors. --full mantém todas as linhas.
Testes locais: 402 coletados, 399 aprovados, 3 ignorados (Windows);
8 testes específicos, 59 itens de matriz válidos. Reteste real
com a tela de ranking em 05/02/2007 e screenshot da UI necessários
para interpretar as divergências. Sem autorização de gravação.

### Prova longitudinal de pontuação UInt16 e variação Int16

fifa_diagnostico_fevereiro.json, 05/02/2007, 52395: 314499072 bytes,
seis hits, um cabeçalho (descritor 0x0e4bf4ac, vetor 0x1af96478,
count 208, capacidade candidata 400). Diagnóstico estável de 208
linhas, 208 IDs distintos e posições ordenadas 1..208, 120 únicos
problemas: interpretação de +6 como UInt32 excedia 65535.
Comparação por ID com fifa_descritor_reativado.json de 08/01:
208/208 IDs, 120 mudanças de posição e 46 mudanças de pontos
interpretados em +6 LE16, sequência de pontos não crescente nas
duas datas. +8 LE16 interpretado como Int16 corresponde exatamente
em 208/208 casos a rank_janeiro-rank_fevereiro, intervalo -7..+22,
88 zeros, 120 não zeros. Ex.: EUA 23→22, pontos 848→848, +8=1;
Guiné 22→29, pontos 850→810, +8=-7 (0xfff9). +10 e +14 sempre zero;
+12 quatro valores 1, sem semântica comprovada.
Não é necessário supor overflow de pontuação: o UInt32 agrupava
as duas palavras. Confirma a separação longitudinal na build
52395; falta captura visual do ranking atualizado. A sonda de
descritor passa a decodificar <IHHh> (Nation, rank, pontos UInt16,
variação Int16), preserva points_raw_u32 apenas como palavra
bruta sobreposta de compatibilidade, adiciona points_u16,
variation_i16 e previous_rank_candidate. Verifica ordem de pontos
e permutação das posições anteriores (filtro conservador; novas
entradas no ranking ainda não investigadas). Sonda antiga ID/PTR
permanece exploratória e baseada no filtro bruto anterior; não
usá-la para concluir ausência de registros após atualização.
CI 52138707569 aprovado para commit 06ca2c1. Validação local da
correção: 404 testes coletados, 401 aprovados, 3 ignorados Windows;
10 testes específicos, matriz 59 itens válidos. Reteste real em
05/02 e captura de tela para confrontar pontos/variação. Nenhuma
escrita permitida, demais builds não homologadas.

### Reteste real corrigido e consulta explícita

fifa_fevereiro_corrigido.json, build 52395, 05/02/2007:
314339328 bytes examinados, seis hits do marcador, um cabeçalho
elegível, zero rejeições, 208 registros aceitos. Os 208 IDs e
posições coincidem com o diagnóstico de fevereiro; 208 slots
distintos e permutação das 208 posições anteriores. Descritor
0x0e4bf4ac, vetor 0x1af96478, capacidade candidata 400.
O resultado comprova leitura estrutural da tabela ativa nesta
sessão, não demonstra proprietário persistente, escrita nem
homologação universal. A comparação visual de fevereiro continua
pendente; endereços absolutos de sessão não são constantes de código.
CI 52139239982 aprovado para c8447b8.

A API imutável FifaRankingSnapshot e a opção explícita
`py -3 -m src.fm2008 --ranking-fifa` reutilizam a sonda estrita,
sem escrita. abrir Campeonato do Mundo > Rankings Mundiais antes
de consultar. Exige marcador conhecido, data válida/inalterada,
um único cabeçalho elegível aceito, registros e identidades
revalidados. Sem tela/descritor, recusa; descritores ambíguos
também recusados. Não altera consultas Nation existentes,
nem preenche campos FIFA automaticamente; a CLI reporta leitura
experimental e condicionada à tela. Teste real desta CLI ainda
pendente, demais três builds sem marcador comprovado. Os quatro
novos testes sintéticos cobrem captura imutável, falta de descritor,
data alterada, ambiguidade e integração CLI; a matriz conserva
os 59 itens.

### Validação real da consulta CLI (05/02/2007)

Execução de `--ranking-fifa` no Windows, build 52395, duas chamadas
(terminal e redirecionamento para arquivo). Evidência recebida:
fifa_cli_fevereiro.txt, SHA-256
a7dd6c8e0764518645567cac1b0f212f9fdc0b5f1ba56c3fac2035881baca873
(arquivo original CP1252). Comparação automatizada com
fifa_fevereiro_corrigido.json, SHA-256
c46230794a6ca573456c72f5f2ae9ab1c8ed7c62133eb38567b38732ac0cc49d:
208/208 linhas idênticas em posição, ID, nome, pontos e variação.
208 IDs e posições distintos, pontuação não crescente e posições
anteriores formando permutação 1..208. Variação: 41 subidas,
79 descidas, 88 sem mudança; limites -7 e +22.
Confirma a integração CLI em partida real, condicionada à tela,
na build 52395; a sonda e a CLI compartilham o decodificador,
portanto a igualdade não substitui confronto visual independente.
A seleção de 9 jogadores de tipo não mapeado permanece reportada
pelo índice; nenhum layout alternativo foi interpretado e não
impediu a consulta FIFA. Não representa índice integral homologado.
GitHub Actions 52139871969 aprovado para d448433.
Próximos controles: captura da UI de fevereiro com posições,
pontos e variações; saída da tela e reabertura sem avançar data
para confirmar comportamento da CLI. Sem escrita, sem promoção
automática de campos em Nation, sem extrapolação às outras builds.

### Controle real de retirada e reabertura da tela

Retorno do operador na mesma carreira, 05/02/2007, build 52395:
fora de Rankings Mundiais a CLI falha de forma controlada
("Ranking FIFA indisponível ou inválido"); após reabrir, sem
avançar a data, volta a apresentar as 208 posições, de Brasil
(1648, +0) a Timor Leste (0, +0), incluindo as alterações de
fevereiro (Guiné 29/810/-7, Níger 147/113/+22).
Os mesmos nove jogadores não mapeados são reportados em ambas as
execuções. Confirma comportamento de recusa e recuperação da CLI,
sem alteração no código, não demonstra que toda informação FIFA
desaparece da memória. A estrutura de registros ID/slot observada
em janeiro merece investigação separada, com âncoras exatas de
fevereiro, fora e dentro da tela. A autoridade dos dados e a
escrita continuam não comprovadas; confronto visual ainda pendente.
CI 52140403071 aprovado para 9bee0d3.

### Assinaturas de fevereiro fora da tela

Busca real de seis âncoras (Brasil, Nigéria, EUA, Guiné, Congo,
Níger), 52395, 05/02/2007, 316362752 bytes examinados. Nove
ocorrências PTR, zero ID para as assinaturas escolhidas; todas
com posição, pontos e variação iguais à referência de fevereiro.
Confronto com fifa_fevereiro_corrigido.json: três endereços
(0x1d701578, 0x1d701590, 0x1d7017d0) iguais aos registros
referenciados pelo descritor anterior. Seis outros endereços
(0x1af91b80, 0x1af92390, 0x1af92d20, 0x1af92e58, 0x1af92ea0,
0x1af93050), ausentes dos 208 endereços anteriores, estão na
mesma congruência módulo 24, intervalo abrangendo 223 posições
potenciais. Hipótese: segunda representação de registros PTR
com stride 24, disponível mesmo sem descritor ativo. Não prova
alocação viva, completude, proprietário nem fonte autoritativa;
as cópias anteriores também podem ser resíduos de alocação.
Próximo teste: expansão limitada a partir de uma âncora validada
de cada grupo, cruzamento de cada identidade, rank, pontos e
variação com os 208 registros de fevereiro, revalidação de leitura
e data. Não promover campos Nation ou habilitar gravação.
CI 52140696182 aprovado para ce7df05.

### Expansão dos grupos fora da tela (resultado relatado)

Operador executou a expansão limitada (461 posições potenciais
por âncora, stride 24, build 52395/data 05/02/2007). Grupo A:
208 registros, 208 países e posições distintos, zero duplicados,
nenhuma posição faltante; Grupo B: 15 registros, 15 países e
posições distintos, zero duplicados, 193 posições faltantes.
A busca exige correspondência de ID resolvido, rank, pontos e
variação com a captura fevereiro, revalida identidade Nation,
slot, bytes e data. A cobertura de B é apenas para a janela
pesquisada, não demonstra que a representação anterior seja
incompleta globalmente. O resumo do console comprova recuperação
relatada de todos os países fora de Rankings Mundiais nesta
sessão; não comprova contiguidade física, limites, propriedade,
persistência após recarga, atualização longitudinal independente
ou autorização de escrita. Arquivo fifa_estrutura_persistente.json
gerado no Windows; inspeção integral ainda pendente de envio.
Próximo passo: auditar endereços, lacunas, ordem e possíveis
referências ao grupo A sem assumir endereço absoluto constante.
CI 52141132062 aprovado para 9baf95d.

### Auditoria integral do arquivo de expansão

Arquivo fifa_estrutura_persistente.json recebido, SHA-256
cc94206c51d8743393de5adaa02408c8e14690957db6d4e4275153e3de02ad27.
Grupo A: 208/208 linhas com ID, nome, slot, rank, pontos e
variação iguais à referência corrigida; nenhuma das 208
localizações coincide com a representação do descritor anterior.
Intervalo 0x1af91160..0x1af930e0 (inícios de registros),
337 posições potenciais de 24 bytes, 8088 bytes incluindo
o último registro candidato, 129 posições não correspondentes.
171 dos 207 intervalos consecutivos são de 24 bytes; outros
36 apresentam lacunas (máxima de 34 posições). A ordenação
física não segue rank nem slot Nation; não é um array denso
indexável por qualquer desses campos. Grupo B: 15/15 linhas
iguais e 15/15 endereços coincidentes com a captura do
descritor anterior. A é representação distinta e completa
no recorte, ainda não necessariamente fonte autoritativa.
Próxima busca: referências aos endereços A por múltiplas
âncoras, validação de possíveis vetores de ponteiros e
posterior investigação de seus proprietários. Sem gravação.

### Referências diretas ao grupo A: resultado negativo

Operador reportou REFERENCIAS=0, CANDIDATOS=0 na busca de
ponteiros absolutos de 32 bits para sete âncoras do grupo A
(ranks 1,22,29,97,147,180,208), após revalidação dos 208
registros em 52395, 05/02/2007. O JSON completo da busca
fifa_vetor_persistente.json ainda não foi recebido. Nenhum
vetor de ponteiros para essas âncoras foi demonstrado nos
blocos examinados; não exclui endereçamento indireto,
relativo, via outro campo ou registros residuais. A captura
completa fora da tela não distingue memória ativa de cópia
residual criada pela interface. Próximo controle: salvar
em arquivo separado, encerrar o processo, recarregar a
mesma data sem abrir Rankings Mundiais e procurar assinaturas
de valores de fevereiro com ponteiros Nation redeterminados.
Comparar antes/depois da primeira ativação da tela na nova
sessão. Nenhuma escrita ou promoção de mapeamento.
CI 52141500870 aprovado para f8cf6b1.

### Reteste das sete âncoras e identidade do processo

Console: 52395, 05/02/2007, 316362752 bytes, dez ocorrências
PTR, zero ID, sete países distintos. Todos os sete endereços
do Grupo A coincidem exatamente com fifa_estrutura_persistente.json;
três ocorrências adicionais (Níger, Congo e Timor Leste). O
total de bytes é idêntico à busca anterior fora da tela.
O objetivo do teste era nova instância sem abrir Rankings
Mundiais, mas não foram coletados PID e hora de início antes
e depois. Não se pode distinguir nova instância com alocação
repetida da mesma sessão. Não classificar como persistência
após recarga. Próximo controle: identificar PID e StartTime,
salvar em separado, confirmar encerramento, reiniciar e
recarregar a mesma data sem ativar a tela, registrar identidade
da nova instância e repetir as assinaturas exatas.

### Controle relatado após reinicialização completa

Operador informou reinício e recarga da mesma carreira sem
ativar Rankings Mundiais. Busca das sete assinaturas exatas
(ID/PTR, rank, pontos, variação), 52395, 05/02/2007:
279347200 bytes examinados, zero candidatos. Em contraste,
na sessão anterior foram 316362752 bytes e dez ocorrências
PTR (sete países distintos). O resultado negativo reforça
a hipótese de materialização ligada à interface/cópias
residuais, porém não prova ausência de todos os dados FIFA
nem exclui outra codificação, endereçamento ou memória fora
dos blocos examinados. O operador relatou reinício; PID e
StartTime não foram fornecidos. Não promover Grupo A a fonte
persistente. Próximo controle na nova instância, mesma data:
abrir Rankings Mundiais, executar CLI e repetir exatamente
a busca das sete assinaturas. Se recuperadas, sair da tela
e repetir para distinguir ciclo de vida das cópias e do
descritor. Sem escrita e sem inferência às outras builds.

### Reativação da consulta após recarga relatada

Após o teste negativo de assinaturas (279347200 bytes, zero
candidatos), operador abriu Rankings Mundiais e executou
--ranking-fifa na mesma data 05/02/2007. Console voltou a
mostrar 208 países (posições 1..208; Brasil 1648/+0,
Guiné 810/-7, Níger 113/+22, Timor Leste 0/+0), com as
mesmas nove ocorrências de jogadores não mapeados.
A recuperação da consulta condicionada está demonstrada
no retorno relatado; ainda falta executar a mesma busca
de sete assinaturas após ativação e obter relatório do
descritor para distinguir cópias, comparar endereços e
verificar seu ciclo de vida. Não prova fonte persistente.

### Auditoria da captura do descritor na nova sessão

fifa_descritor_nova_sessao.json, SHA-256
66d9b393acbf00f628e7cee5eb325cfcdc4f0af84c5ea12c1e9636618325f09e.
52395, 05/02/2007, 281686016 bytes, seis hits, um cabeçalho
aceito, nenhuma rejeição, 208 registros/IDs/posições únicos.
Descritor 0x0e5033d4, vetor 0x1a459ca0, capacidade candidata
400 (antes 0x0e4bf4ac e 0x1af96478). Todos os 208 valores
(id, nome, slot, rank, pontos, variação e posição anterior)
coincidem com fifa_fevereiro_corrigido.json; zero endereços
de registro coincidentes. Permutação das posições anteriores
1..208 preservada. Novos endereços de registro no intervalo
0x1abd60b8..0x1abd78a0, congruentes módulo 24: 256 posições
potenciais (6144 bytes com o último registro), 208 ocupadas
pelos registros confirmados e 48 não correspondentes. Ordem
física não segue rank nem slot, 182 intervalos adjacentes
de 24 bytes. Isto comprova redescoberta dinâmica do descritor
com endereços relocados; não prova que todas as cópias
sobrevivam à retirada da tela ou sejam autoritativas.
Próximo controle na mesma sessão: busca das sete assinaturas
antes e após sair da tela, comparar endereços ao descritor
novo. Captura visual de fevereiro ainda pendente.

### Controle pareado de assinaturas na sessão relocada

05/02/2007, 52395: com Rankings Mundiais aberto, 281698304
bytes, sete resultados PTR, zero ID; 7/7 endereços iguais
aos do novo descritor (Guiné 0x1abd6598, Níger 0x1abd68b0,
Congo 0x1abd69a0, Antilhas Holandesas 0x1abd6d48, EUA
0x1abd6e80, Brasil 0x1abd7588, Timor Leste 0x1abd7708).
Após abrir perfil de jogador, 283439104 bytes, zero
candidatos das mesmas assinaturas. Em conjunto com o
teste após reinicialização relatada (zero antes de ativar),
e redescoberta relocada dos 208 registros, confirma
dependência da interface desta representação na sessão
examinada. A sobrevivência de antigas cópias na primeira
sessão não demonstrava uma fonte persistente; nenhum
dos sete registros exatos foi detectado após retirada
da interface na nova sessão. Não exclui representação
diferente, codificação ou outra localização. A consulta
--ranking-fifa fica classificada como leitura real validada
condicionada à tela em 52395, sem escrita e sem extensão
automática para Nation ou demais builds. Buscar fonte
subjacente mediante correlação dos valores conhecidos
em intervalos já mapeados de Nation/seleção, mantendo
a consulta existente intacta. Confronto visual pendente.

### Correlação direta no prefixo Nation

Operador reportou 52395, 05/02/2007, 208 países, janela
Nation +0..269, comparação de valores inteiros LE de
larguras 1/2/4 conforme o campo, excluídos zeros. Máximos:
pontos 3/196 (1,53%) em +208, rank 3/208 (1,44%),
rank anterior 4/208 (1,92%) em +20, variação 24/120
(20%) em vários offsets. +20 é ID já conhecido; não
reinterpretar como rank. A referência fevereiro contém
exatamente 24 ocorrências de variação +1 (e 39 de -1,
24 de -2), portanto coincidências com bytes/sentinelas
comuns não demonstram significado. Sem candidato coerente
para campos diretos no prefixo examinado; resultado não
exclui outra codificação, dados indiretos ou estrutura fora
do prefixo. Nenhuma alteração no layout Nation.
Próximo teste: busca de sequência de pontos na ordem
dos slots 187..196, dez países sul-americanos, com larguras
2/4 e strides diagnósticos, antes de abrir Rankings
Mundiais. Eventuais candidatos devem ser validados contra
todo o catálogo, não confundidos com a estrutura da UI.

### Busca por pontos em ordem dos slots: negativa

52395, 05/02/2007, 283734016 bytes examinados, zero
sequências candidatas para dez slots Nation consecutivos
187..196 (Argentina..Venezuela), valores de pontos LE
de 2/4 bytes, strides entre largura e 64. Resultado
negativo para as representações específicas pesquisadas,
não prova ausência de dados persistentes. Em conjunto
com a correlação Nation direta e o ciclo de vida da UI,
recomenda-se interromper as buscas puramente correlacionais.
Preservar consulta --ranking-fifa condicionada à interface.
Próxima investigação proposta: identificar o executável
nativo fm.exe correspondente a 52395 (SHA-256, arquitetura
PE, base/RVAs, seções), localizar referências ao marcador
0x01557c70 após confirmar seu vínculo ao módulo, e rastrear
as rotinas de criação/preenchimento do vetor FIFA e
origens dos valores. Não confundir o PE nativo do jogo
com FMRTE.exe (.NET) nem tratar marcador absoluto como
RVA comprovada. Não incluir executável proprietário no
repositório, não realizar escrita/process patch.
Depende de disponibilização do binário local pelo operador.

### Identidade do executável nativo informada pelo operador

Processo fm PID 3012, StartTime local 27/12/2026 14:17:51;
arquivo fm.exe em instalação local. SHA-256 reportado pelo
Get-FileHash:
157f484be2ead4ab27006d1002c2c666a7228197b88b14c8d026e76f31b1d62d.
A build 52395 foi obtida nos testes em execução; o hash
identifica o arquivo local informado, mas o binário ainda
não foi disponibilizado para verificação independente de
hash, PE, versão, arquitetura, seções ou referências nativas.
Não armazenar o binário no GitHub. O PID/StartTime descreve
esta sessão, não comprova retrospectivamente o PID da sessão
anterior.
