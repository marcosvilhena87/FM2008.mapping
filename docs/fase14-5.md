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
