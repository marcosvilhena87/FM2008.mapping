# Fase 14.5 — Coleta dinâmica de campos candidatos

Base: main pós-PR #17, `30cfda52f251362bbfb769260f285693df70558f`.
Esta entrega prepara a coleta, NÃO conclui a homologação. O ambiente
de desenvolvimento é Linux, sem processo FM 2008 ou partidas reais.
Nenhum registro real foi capturado nem nenhum campo novo autorizado.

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
199 candidatos, 262 chamadas de escrita. A confirmação dinâmica da
correção em Windows permanece pendente.
