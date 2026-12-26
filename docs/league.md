# Fase 07 — League e Standings

Uma competição tem ID, nome e uma referência indireta à classificação. Cada linha aponta para uma **equipe**. O clube ou o país é identificado pela equipe. A posição mostrada na tabela, a ordem física das linhas e a última posição da equipe em Team +96 são três dados distintos.

## Consulta e simulação local

No Windows, com uma partida aberta, execute na raiz do projeto. Os IDs 11 e 501 são exemplos dos testes.

```sh
py -3 -m src.fm2008 --buscar "Liga" --tipo liga
py -3 -m src.fm2008 --liga 11
py -3 -m src.fm2008 --liga-da-equipe 501
py -3 -m src.fm2008 --liga 11 --previa-liga 0 points -2 --previa-liga 0 draws 3
```

Use a coluna **Linha** para escolher o registro. Ela começa em zero. A prévia acima altera apenas os pontos e empates da primeira linha. A saída mantém a ordem dos registros. Os exemplos da API pressupõem um leitor e um índice da mesma partida.

```python
from src.fm2008 import LeagueSnapshot

liga = LeagueSnapshot.from_id(mem, index, 11)
for linha in liga.standings:
    print(linha.position, linha.team_name, linha.points, linha.warnings)

if liga.standings:
    copia = liga.preview(0, played=12, wins=5, draws=3, losses=4,
                         goals_for=21, goals_against=15, points=15)
    registros = copia.encoded()
    assert len(registros) == 80 * len(liga.standings)
```

A pontuação é independente das vitórias. O exemplo mantém 15 pontos mesmo que uma regra de três pontos por vitória produzisse 18. O CIL examinado não informa a regra de pontuação, o motivo de diferenças, os critérios de desempate ou as regras de promoção e rebaixamento.

## Evidência estática

[Executável de referência](https://github.com/marcosvilhena87/FMRTE2008/tree/cac57cad924126c40d4a7afdcc79fb1e4ffe22de), SHA-256 `e7ba25394eb1f69fc73814a4cbe198a45a5681670f7472a07d9ba9f2a0b3fb07`. Os RIDs são linhas da tabela MethodDef. O leitor do projeto analisa o CIL sem iniciar o editor. Todos os deslocamentos abaixo estão em bytes decimais, com inteiros em ordem little-endian.

| Build | Marcador da lista de ligas | Tipo do descritor | Equipe de clube | Seleção |
|---|---:|---:|---:|---:|
| 8.0.0 · 44497 | 22399872 | 22400372 | 22478172 | 22606716 |
| 8.0.1 · 48774 | 22558192 | 22558692 | 22638220 | 22767268 |
| 8.0.2 v1 · 52395 | 22638928 | 22639428 | 22715916 | 22848852 |
| 8.0.2 v2 · 52512 | 22638928 | 22639428 | 22715916 | 22848868 |

Os quatro ramos de 293 chamam 291. Os campos de League e Standing são iguais nos quatro perfis examinados. Os descritores das duas revisões 8.0.2 coincidem. A assinatura da seleção difere, conforme os RIDs 991–994. A versão da partida continua sendo identificada pelo carregador.

### Resolução da competição e da tabela

1. O RID 292 lê o vetor global em descritor +4 e a quantidade em +8. Cada entrada é um ponteiro de 32 bits. O RID 297 procura o primeiro ponteiro correspondente e exclui a última posição do vetor global.
2. Os RIDs 294–299 e 302–305 leem ID em League +20 e referência do nome em +60. O endereço do texto UTF-16LE fica na referência +8. O índice expõe o ID de 32 bits sem sinal.
3. O RID 305 lê um ponteiro em League +208, lê outro na base desse objeto e então lê o início da classificação no segundo objeto +52. São três leituras de ponteiro, sem somar os deslocamentos em uma base única.
4. A quantidade é um byte sem sinal quatro bytes antes do início da classificação. Cada linha ocupa 80 bytes contíguos. A linha de índice i começa em tabela + 80 × i. O laço de 305 inclui a última linha e aceita até 255 registros. Não se aplica o limite de elenco.
5. O RID 110 acrescenta o nó XML 0101 quando existe o array Standings. O RID 234 liga o array à grade. Os RIDs 235 e 306 percorrem todas as linhas ao salvar, chamando 327.

### Registro Standing

| Offset | Campo | Tipo | Comportamento do painel |
|---:|---|---|---|
| +0 | team_ptr | Ponteiro de 32 bits | Equipe somente para leitura |
| +4 | raw_position | Byte | Posição exibida igual a (valor + 1) módulo 256 |
| +21 | played | Byte | J, jogos |
| +22 | wins | Byte | V, vitórias |
| +23 | draws | Byte | E, empates |
| +24 | losses | Byte | D, derrotas |
| +26 | goals_for | Byte | GM, gols marcados |
| +28 | goals_against | Byte | GS, gols sofridos |
| +30 | points | Int16 com sinal | Pts, pontos |

Os RIDs 326 e 327 confirmam a largura de cada acesso. Os gols têm **um byte por campo**, embora os deslocamentos estejam separados por dois. A simulação conserva os bytes +25, +27, +29 e todos os outros que não pertencem às sete estatísticas. Os limites de armazenamento são 0–255 e −32768–32767. Não são limites esportivos inferidos.

O RID 231 configura 19 colunas, dez delas ocultas. Entre as nove visíveis, posição e equipe são somente leitura. O RID 233 usa as chaves de idioma 8500–8508. O setter de TeamPtr existe no RID 309, mas 327 não grava o ponteiro. A interface também desabilita a inclusão e a exclusão de linhas.

### Vínculos com Club, Team e Nation

- O caminho da equipe para a competição usa Team +84, também utilizado pelos RIDs 1053 e 110. Para um clube com várias equipes, passe a equipe específica a `LeagueSnapshot.read(mem, index, clube.team(501).choice.team)`. A API não presume que o clube inteiro dispute a mesma liga.
- Na direção inversa, a linha identifica Team +0 como marcador de tipo, +20 como ID e +56 como proprietário. Os RIDs 310, 1001 e 974 buscam o nome curto no proprietário +56. A resolução separa os tipos clube e nação antes de ler o nome.
- Uma linha resolvida oferece `team` e `owner` como entidades do índice. Para abrir o país de uma seleção, use `NationSnapshot.read(mem, index, linha.owner)`. Para localizar o país de um clube, a mesma API segue o vínculo Club +220. A presença de seleções na classificação foi exercitada em memória sintética. O código não presume que o país da equipe seja o organizador da competição.

## Divergências e extensões

| Registro | Referência | Implementação |
|---|---|---|
| EXT-LEAGUE-01 | A interface resolve a liga pelo contexto e pelo índice. | Busca adicional por ID, nome e equipe. O mesmo ponteiro repetido usa a primeira ocorrência. Objetos distintos com o mesmo ID exigem desambiguação por entidade ou vínculo. |
| EXT-LEAGUE-02 | 305 segue a cadeia sem testes explícitos de nulidade. O array só é criado para quantidade positiva. | Ponteiro nulo indica classificação ausente. Ponteiro válido com contagem zero indica tabela vazia. Endereço inválido ou leitura incompleta interrompe a captura. |
| EXT-LEAGUE-03 | 326 soma um e converte para byte. O valor bruto 255 aparece como zero. | Preserva essa conversão e expõe também raw_position e o índice físico. Não ordena nem altera a posição. |
| EXT-LEAGUE-04 | 310 usa o nome curto de clube. | Usa o nome longo na ausência do curto e o nome nacional para seleções. Mostra o ID da equipe. Linhas sem equipe única mantêm os dados e recebem aviso. |
| EXT-LEAGUE-05 | Não há reconciliação das estatísticas em 327. | Exibe saldo de gols calculado e avisa se J difere de V + E + D. Sinaliza equipe repetida ou +84 divergente, sem excluir registros ou corrigir totais automaticamente. |
| EXT-LEAGUE-06 | 306 chama 327 para cada registro. O editor descarta os retornos das sete escritas. | A prévia usa cópias imutáveis. encoded() produz os registros locais sem cabeçalho. Não há escrita no jogo nem confirmação de persistência. |
| EXT-LEAGUE-07 | O painel vincula diretamente o array à grade. | A consulta revalida cabeçalhos, posições no índice, identidade e proprietários e relê os bytes observados. Mudanças durante a captura podem exigir nova pesquisa. A verificação não é atômica. |

## Verificação de FM-056

```sh
FMRTE_EXE=/caminho/FMRTE.exe python3 -m unittest discover -s tests -p test_league.py -v
FMRTE_EXE=/caminho/FMRTE.exe python3 -m unittest discover -s tests
python3 tools/validar.py
```

LeagueEvidence compara a tabela de versões, a cadeia de ponteiros, as propriedades da grade e os sete pares de leitura e gravação com o CIL. Sem FMRTE_EXE esses testes são ignorados. Os testes sintéticos exercitam as quatro builds, os dois tipos de equipe, 255 registros, pontos negativos, identidade alterada e releitura de uma cópia binária após mudar todos os campos editáveis.

**Homologação no jogo pendente.** Em cada versão, registre uma competição sem classificação e outra com classificação. Abra pelo contexto e por equipe, compare primeira e última linhas e registre a ordem. No editor original, em cópia descartável, altere um único campo por vez e confira a releitura após recarregar. Separe efeitos observados após o processamento de uma rodada dos efeitos do salvamento imediato.

## Auditoria 07.1 do PR #6

A revisão de bfb2bac reproduziu duas inconsistências da reconstrução e ampliou as verificações de integridade.

- Quando apenas a equipe B aparecia na tabela, a ficha podia aceitar o clube mesmo após a troca da primeira equipe que originou sua entrada no índice global. A consulta agora compartilha a validação de origem de Club e Squad. Essa validação independe da presença da equipe principal na classificação.
- Na consulta direta por uma entidade repetida, a ficha mantinha a segunda posição do vetor global. O RID 297 procura a primeira ocorrência do ponteiro. A leitura agora verifica a posição fornecida e a primeira ocorrência, inclusive quando a consulta parte de uma equipe. Identidades incompatíveis para o mesmo ponteiro interrompem a captura.
- **EXT-LEAGUE-08** informa posições repetidas ou fora da faixa da tabela. O byte 255 continua aparecendo como posição zero. O aviso mantém o valor bruto. Nenhuma linha é reordenada.
- **EXT-LEAGUE-09** calcula `balance_warnings` a partir da captura ou da prévia atual. Em uma tabela completa com jogos apenas entre seus participantes, as somas de jogos e empates devem ser pares, vitórias e derrotas devem se equilibrar e os gols marcados devem igualar os sofridos. Fases parciais, resultados herdados ou regras especiais podem explicar diferenças. Os avisos são informativos. Não se presume fórmula para os pontos nem se corrigem dados automaticamente.

### Reprodução da auditoria

O teste test_all_stat_values_preserve_other_bytes compara cada registro de 80 bytes com uma cópia montada por offsets independentes da implementação. Por build são 6 × 256 valores de estatísticas de um byte e 65.536 valores de pontos com sinal. São 268.288 comparações nas quatro builds, variando um campo de cada vez. O teste test_single_field_isolation também compara toda a tabela ao alterar a primeira, a intermediária e a última linha. A cobertura é sintética.

A validação cruzada também usa uma seleção e uma equipe de clube com o mesmo ID. A consulta numérica ambígua falha. A entrada pela entidade recupera o proprietário correto por ponteiro e tipo. Para repetir a suíte de compatibilidade, disponibilize f47b4ca em ../base071 e execute `PYTHONPATH="$PWD" python3 -m unittest discover -s ../base071/tests` na raiz da candidata, com FMRTE_EXE absoluto.
