# Fase 14.4 — Campos sem endereçamento comprovado

Base: main pós-PR #16, `9320ba8c7a3bc54d3e1ddd6be2d07b208539fb94`.
Referência: FMRTE.exe, SHA-256
`e7ba25394eb1f69fc73814a4cbe198a45a5681670f7472a07d9ba9f2a0b3fb07`.
A análise não executa nem modifica o binário original.

## 1. Inventário reproduzível

[Índice JSON](indices/campos-sem-endereco.json) · [Extrator](../tools/field_evidence.py) · [Testes](../tests/test_fase14_4.py).

Foram percorridos 1.375 corpos CIL e 320 campos cujo nome começa por
`Offset`. Dezesseis não possuem referência direta de token que não seja
inicialização: 15 apenas com `stsfld`; um sem referência. A inexistência
de consumo direto não exclui acessos por constante literal, alias,
reflexão ou cálculo de endereço. É evidência negativa delimitada, não
prova de inexistência do campo na memória do jogo.

| Símbolos (16) | Origem | Resolução |
| --- | --- | --- |
| Clubs.OffsetPointer | 967, 0 | Inicialização sem consumo; não criar campo novo. |
| Clubs.OffsetSquadTotalNumber | 967, +152 | Candidato não comprovado; contagens efetivamente utilizadas nas listas em +108/+184 permanecem independentes. |
| Contracts.OffsetGoalBonus | 365 IL_0065, +76 | Constante sem consumo; leitura histórica opcional e identificada como candidata. |
| Persons.OffsetCoachAdptability, Ambition, Loyalty, Pressure, Professional, Sportsmanship, Temperament, Controversy (8 símbolos com prefixo OffsetCoach) | 1170–1173, +28..+35 | Nomes duplicados/legados; a personalidade já possui acessos próprios, não inferir outro bloco de atributos técnicos. |
| Persons.OffsetCoachRelationsPTR | 1170–1173, +208 | Sem consumo deste símbolo; descritor de relações já mapeado por outros acessos. Não presumir suporte no humano. |
| Persons.OffsetPlayerCoachAnoNasc / DiaNasc | 1170–1173, ambos −278 | Colisão com a região de reputação; não utilizar. Nascimento em +72/+74 da pessoa, conforme acessos existentes 715/716. |
| Players.OffsetPlayerNationPtr | Sem referência de token | Não substituir o mapeamento efetivo OffsetNationPtr: +316 comum, +80 híbrido. |
| Teams.OffsetClubID | 991–994, +20 | Não criar outro ID: +20 é usado para identificar Team; manter resolução de clube por vínculo comprovado. |

## 2. Campos e lacunas funcionais

| Campo / lacuna | Evidência | Política após a fase |
| --- | --- | --- |
| Bônus por gol (+76) | 365 inicializa; 350/351 getter/setter do campo gerenciado; 279/281 usam os controles. 356/357 acessam presença +72 e clean sheet +80, não o bônus por gol. | Se a janela candidata estiver acessível, manter valor bruto na API e conversão em prévia local; se ilegível, None sem invalidar os outros campos do contrato. CLI explicita a incerteza. Sem escrita. |
| Ranking FIFA e pontos | XML l302/l303; ausência de campos/literais correspondentes nos tipos e corpos CIL examinados. | Sem endereço, largura ou significado confirmados. Nenhuma leitura interpretada ou edição. |
| Nation +248 e intervalo +250..+267 | Seis indicadores já mapeados em +244, +245, +246, +247, +249 e +268. | Não atribuir os bytes intermediários ao ranking ou aos pontos. Janela bruta diagnóstica. |
| Médico do jogador-técnico | OffsetPlayerBanInjuryPtr +48 é carregado antes da classificação em 747 IL_0008 e 749 IL_0006; no híbrido +48 identifica sobrenome. | O candidato P−244 (P−292+48) resulta apenas de translação da base esportiva. Nunca promover coincidência de marcadores à condição médica. |
| Tipo e duração de lesão/suspensão | Os leitores e rotinas existentes expõem marcadores e estados, não endereços semanticamente comprovados para todas as informações clínicas/temporais. | Não confundir bytes de estado com duração ou tipo. |
| Skills +70 | Lacuna entre GkThrowing +69 e Anticipation +71; 54 atributos nomeados. | Preservar byte; capturar bruto apenas para investigação. |
| Relations +5 | Byte intermediário não consumido pelos acessos de tipo/valor conhecidos do registro de 8 bytes. | Preservar byte; diagnóstico bruto. |
| Club +152 | Inicialização sem consumo; sem largura confirmada. | Janela diagnóstica de quatro bytes, não campo de contagem. |
| WageUsed +192 | Leitura já estabelecida, 1023 não grava. | Somente leitura; não é um endereço desconhecido, mas uma limitação de gravação. |

Os 59 itens mantêm as classificações da Fase 14.1 (15 consulta, 33
prévia, 11 parciais). Nenhum dos 158 campos editáveis é ampliado;
nenhuma lista branca ou estrutura de proteção foi relaxada.

## 3. Protocolo de coleta dinâmica (pendente de partida real)

O [diagnóstico](../tools/field_probe.py) é uma extensão arquitetural
somente leitura, utiliza o carregador, índice, captura consistente
e releitura existentes. Não possui escritor ou mecanismo de aplicação.
O candidato médico nunca origina status ou plano; valida limites do
ponteiro e exclui sobreposições com estruturas próprias conhecidas antes
de observar exclusivamente as duas palavras de marcador +12/+24.
Na auditoria do PR #17 foram incluídos também os descritores de contrato
e relações, cabeçalhos e vetores globais, data, entidade atual e nação
resolvida do jogador. Esta exclusão não constitui uma auditoria global da propriedade nem
prova o tipo ou o tamanho da alocação.

Em Windows com a partida aberta em uma cópia descartável:

```sh
py -3 -m tools.field_probe player 12345
py -3 -m tools.field_probe nation 12345
py -3 -m tools.field_probe club 12345
```

Substituir os IDs pelos reais de cada tipo. Registrar build, data,
entidade, cenário antes/depois e a observação independente no jogo.
Repetir com jogador comum, jogador-técnico, técnico e humano conforme
aplicável (diagnóstico player é para os dois primeiros), com controles
positivos/negativos e diferentes partidas:

- contrato: comparar presença, gols e clean sheet após renegociação
  legítima; controles mudando apenas um bônus por vez;
- médico: observar indivíduos saudáveis, lesionados, suspensos e
  recuperados; comparar com os estados no jogo sem gravar no candidato;
- país: comparar evolução dos indicadores oficiais e dados exibidos,
  sem pressupor que +248 seja FIFA;
- clube: observar mudanças de elenco por transferência normal,
  distinguindo as listas conhecidas da janela candidata;
- Skills e Relations: observar mudanças naturais de atributos e
  vínculos, sem alterar os bytes não identificados.

Exigir repetibilidade, entidade proprietária, endereço/base, largura,
tipo/sinal, escala, significado, controle de vizinhança e ausência de
colisões em cada build (44497, 48774, 52395, 52512). Se uma build não
demonstrar esses requisitos, mantê-la bloqueada, sem extrapolação.
Somente depois, propor alteração isolada da lista branca, testar
persistência, restauração, reabertura e interface, em fase separada.

## 4. Reproduzir e validar

```sh
python -m tools.field_evidence /caminho/FMRTE.exe > docs/indices/campos-sem-endereco.json
python -m unittest discover -s tests -v
python tools/validar.py
python -m tools.auditoria_global --original /caminho/dos/arquivos/originais
```

Definir `FMRTE_EXE` para executar também a comparação integral do índice
com o binário original. Testes das quatro builds usam fixtures sintéticas.
A análise de CIL é estática; nenhuma captura ao vivo foi realizada.
Permanece 0/236 cenários homologados em jogo real.

Resultado local: 372 testes coletados, 369 aprovados e 3 ignorados
(requisitos específicos de plataforma/ambiente). Validador: 59 itens
válidos; auditoria original: 1.375 métodos com corpo, 199 candidatos a
eventos e 262 chamadas de escrita. Nenhuma regressão observada nos testes
executados. GitHub Actions e homologação em jogo são verificações distintas.


## 5. Consolidação do PR #17

Auditoria da revisão inicial `9cca19c6ecff9c8f94f4a00bb16799927bec6454`:
os dois workflows (push e pull_request, runs 52032427230 e 52032431257)
foram aprovados em Windows e Ubuntu. O PR está alinhado com a base pós-#16.

A revisão confirmou os 16 símbolos individualmente. O índice passou a
registrar os dois acessos ao campo gerenciado goalBonus (350/351) e as
seis chamadas aos acessores (279/281), separando estas chamadas do token
OffsetGoalBonus. Os rótulos l302 e l303 foram conferidos nos dois XML.
Não são prova de endereço FIFA.

Correções da auditoria: ampliar exclusão conservadora de sobreposição
na sondagem híbrida para estruturas já conhecidas; registrar evidência
dos acessores; restaurar a continuidade da tabela C01–C09 em contracts.md.
Testes adicionais cobrem nulo, limite de endereço, descritores, vetores
globais, marcadores ilegíveis, mudança durante captura e falha em campo
contratual obrigatório, em cada build. A sondagem continua somente leitura;
não se garante propriedade de todos os objetos existentes na memória.
A API de escrita e a lista branca permanecem inalteradas.

Validação da revisão: 375 testes coletados, 372 aprovados, 3 ignorados
por requisitos de Windows; nenhuma falha. Validador e auditoria global
originais mantêm os mesmos números. Homologação real continua 0/236.
