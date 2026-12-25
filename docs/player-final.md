# Fase 03.8.6 · Auditoria final de Player

A referência de compatibilidade é a main f42c44d. O PR #2 inclui captura,
resolução dos vínculos e simulações sem escrita. Os [30 cenários de Player](player-snapshot.md)
têm implementação registrada. Na [matriz global](matriz.csv), 37 de 59
itens estão implementados e 22 permanecem pendentes. A classificação
inclui prévias locais e não mede paridade com o jogo.

## Divergências verificadas

A execução da suíte antiga contra 1099b09 gerou 17 erros com a mesma causa.
A API Player exigia a leitura de P−44 no híbrido mesmo quando o consumidor
só solicitava a carreira esportiva. A suíte nova já fornecia esse bloco,
ocultando a regressão. A API antiga agora dispensa a carreira técnica.
PlayerSnapshot detalhado continua verificando as duas carreiras e aborta
se encontrar um endereço inválido. O teste de regressão monitora P−44
e P−16 nas quatro builds.

Na seleção de nomes, a origem podia manter o slot, ID e texto após mudança
de marcador ou nacionalidade. A verificação desses campos passou a incluir
o doador e o destino. Divergências invalidam a prévia.

| Registros da [auditoria](auditoria.md) | Tratamento e limites |
| --- | --- |
| A01–A02 | Posições preservadas nas prévias. Inversão original restrita à simulação explícita. |
| A03–A04 | Base pessoal do híbrido para nomes. O bloco médico continua desconhecido e indisponível. |
| A05–A06 | Moral do clube e salários utilizados pertencem a outra etapa. |
| A07–A08 | Ações coletivas incluem o último atleta, sinalizam lacunas e contrato ausente. |
| A09 | CA, PA e reputações técnicas separadas da carreira esportiva. O original omite a gravação desses cinco campos no tipo 1. |
| A10–A11 | Sucesso de escrita e comportamento do processo no Windows dependem de ensaio próprio. |
| A12–A15 | Moral coletiva 100, CA/PA temporárias, truncamento de escala e cálculo de idade permanecem documentados separadamente. |
| A16–A17 | Limite das relações, resolução de candidatos e diferenças de pesquisa e idioma permanecem explícitos. |

## Critérios de regressão

- Builds 44497, 48774, 52395 e 52512 em memória simulada. Exercitar jogador
  comum e híbrido, captura resumida e detalhada, identidade, habilidades,
  personalidade, contratos, relações, movimentos, nomes, estados e equipe.
- Combinar movimentos, estados, carreira técnica e nomes na mesma captura.
  Conferir que as relações e o contrato são preservados e que a memória
  simulada e a ficha original continuam iguais depois das prévias.
- Reexecutar os testes da referência sem alterar os arquivos antigos. Usar
  o código candidato na raiz e a pasta de testes da referência como origem.
- Regerar o [inventário](indices/player-coverage.csv) e comparar os 20 campos
  e 33 métodos com o executável original identificado na [fase binária](binary-reader.md).

Com uma cópia da referência ao lado da árvore candidata, executar na raiz.

```powershell
$env:FMRTE_EXE = 'C:\FMRTE\FMRTE.exe'
py -3 tools/validar.py
py -3 -m unittest discover -s ../referencia/tests -v
py -3 -m unittest discover -s tests -v
py -3 -m tools.player_coverage $env:FMRTE_EXE "$env:TEMP\player-coverage.csv"
```

O CI usa Windows e Ubuntu sem o executável privado. A homologação técnica
do código exige conferir o conteúdo integrado e executar a suíte da main.
A homologação funcional ainda requer uma partida conhecida por build,
comparação com o editor e releitura após persistência quando disponível.
