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
