# Club e Team no FMRTE 2008

A ficha usa o ID do **clube**. Se a pesquisa padrão encontrar a equipe 502 do clube 77, consulte 77. A reputação, a liga, a posição anterior e o estádio pertencem à equipe escolhida. Não deduza esses valores do primeiro elemento do vetor. A ordem pode começar na equipe B.

```sh
py -3 -m src.fm2008 --buscar "Porto" --tipo clube
py -3 -m src.fm2008 --clube 77 --moeda EUR
py -3 -m src.fm2008 --elenco 77 --equipe 502
```

Os IDs são ilustrativos. Para uma sessão já carregada, com leitor e índice da mesma partida, a API também aceita o caminho de pesquisa por equipe.

```python
from src.fm2008 import ClubSnapshot, ClubLink, SquadSnapshot

c = ClubSnapshot.from_team_id(mem, index, 502)
t = c.team(502)
reputacao = t.preview(reputation=6800)
if t.stadium:
    estadio = t.stadium.preview(seating=45000)
if c.finances:
    orcamento = c.finances.preview(currency="EUR", transfer_budget=1450000)
if c.affiliations:
    parceiro = ClubLink.select(mem, index, 78)
    vinculo = c.affiliations[0].preview(other=parceiro, benefits=[1, 8])
jogadores = SquadSnapshot.read(mem, index, c.club.id, 502).selection()
```

Cada prévia devolve uma cópia do componente. Os valores em memória permanecem intactos. Repita a captura depois de trocar de partida. O leitor confere de novo os bytes consultados antes de devolver a ficha. Essa verificação detecta mudanças durante a captura, mas não torna a leitura atômica.

## Referência e versões

[FMRTE.exe de referência](https://github.com/marcosvilhena87/FMRTE2008/tree/cac57cad924126c40d4a7afdcc79fb1e4ffe22de), SHA-256 `e7ba25394eb1f69fc73814a4cbe198a45a5681670f7472a07d9ba9f2a0b3fb07`. Análise estática do CIL com o leitor do projeto. Os RIDs abaixo identificam métodos desse binário. Os quatro inicializadores chamam o mesmo RID 967, apesar do sufixo 8_0_2v2. Os dois marcadores de equipe estão em decimal e a assinatura financeira em hexadecimal.

| Build | RID | Equipe de clube | Seleção | Finanças |
|---|---:|---:|---:|---|
| 8.0.0 | 993 | 22478172 | 22606716 | 0155EEDC |
| 8.0.1 | 994 | 22638220 | 22767268 | 01585954 |
| 8.0.2 v1 | 992 | 22715916 | 22848852 | 015994B4 |
| 8.0.2 v2 | 991 | 22715916 | 22848868 | 015994B4 |

O marcador da seleção distingue as duas revisões 8.0.2 neste recorte. O [carregador](carregamento.md) continua responsável pela identificação. Os RIDs 982, 984 e 997 consultam o vetor global de equipes. O construtor 1052 segue Team +56 até Club. O índice mantém a distinção entre equipes de clubes e seleções. No vetor interno, cada elemento ocupa quatro bytes. O tipo 0 aparece sem sufixo no original. Os tipos 10, 9, 18, 11, 3 e 13 correspondem a Sub-21, Sub-23, Sub-20, Sub-19, B e C (XML 8001–8006). O painel usa 8007 para os demais.

## Campos e unidades

Deslocamentos decimais relativos ao objeto indicado. Os RIDs 597–599 leem byte sem sinal (B), inteiro com sinal de 16 bits (H) e inteiro com sinal de 32 bits (I), em ordem little-endian. Ponteiros, identificadores do índice e máscaras usam os 32 bits sem sinal (P). Nomes seguem referência, endereço em +8 e texto UTF-16LE. O nome de estádio começa no endereço do campo +36, como nos RIDs 1065 e 1075.

| Objeto | Deslocamentos e tipos | Evidência |
|---|---|---|
| Club | +20 ID P, +40 nome longo P, +56 curto P, +220 país P (nome +40) | 973–975, 980, 1026–1029, 1053 |
| Club | +104 vetor de equipes P, +108 quantidade B | 1053 |
| Club | +224 academia B, +225 base B, +232 moral H, +234 regime B, +235 instalações B | 563, 573, 576–578, 1053–1054 |
| Club | +244 público médio I, +248 mínimo I, +252 máximo I | 572, 1053–1054 |
| Club | +284 finanças P, +308 vetor de filiações P, +312 quantidade B (308 + 4) | 1022, 1056 |
| Team | +0 marcador P, +20 ID P, +56 proprietário P, +60 tipo B, +84 liga P (nome +60), +96 última posição B, +108 estádio P, +112 reputação H | 291, 298, 991–997, 1053–1054 |
| Team | +180 elenco P, +184 quantidade B | 1077–1078, 1138, 1141–1143 |
| ClubFinances | +0 marcador P, +4 caixa I, +64 saldo de transferências I, +68 orçamento de transferências I, +72 percentual B, +184 orçamento salarial I, +192 gasto salarial I | 577–578, 1022–1024 |
| Stadium | +36 nome P, +56 capacidade I, +60 assentos I, +64 uso I, +68 expansão I, +78 comprimento B, +80 largura B | 1061–1076 |
| Affiliation | +0 principal P, +4 afiliado P, +12 máscara P, +16 benefício principal H, +24 dia H, +26 ano H, +44 pagamento anual I | 215–221, 228–229, 1056–1060 |

O RID 967 também define +152 (OffsetSquadTotalNumber). A montagem de elenco nos RIDs 1053 e 1078 usa +108 e +184. A implementação não atribui outra função ao +152.

Regime 1 profissional, 2 semiprofissional, 3 amador (XML 0022–0024). A interface usa índice mais um. Valores monetários são inteiros em GBP. Os RIDs 1093–1096 multiplicam por 1,45 em EUR e 1,93 em USD e dividem na volta, com arredondamento para o par. A porcentagem permanece independente do orçamento. O painel limita público a 1–200000, instalações, moral e base a 1–20 e porcentagem a 1–100. A academia usa a caixa de seleção. Para os demais números a prévia verifica o tipo de armazenamento, sem presumir regras esportivas de validade.

### Filiações

O RID 216 exibe a contraparte. Os RIDs 228 e 229 alteram separadamente os dois ponteiros. O dia é contado a partir de zero em 1º de janeiro. O código principal é uma chave inteira, distinta da máscara adicional.

| Chaves XML em ordem | Valores em ordem | Significado |
|---|---|---|
| 3001–3007 | bits 0, 1, 2, 3, 8, 9, 11 | Transferência gratuita, empréstimo, preferência, amistoso, pagamento anual, instalações, marketing |
| 3008–3013 | 33, 65, 261, 389, 513, 1025 | Empréstimo local, nacional, preferência, licença de trabalho, benefício financeiro, empréstimo internacional |

## Diferenças observadas e escolhas da reconstrução

As diferenças abaixo são comuns aos quatro caminhos de inicialização. O efeito de gravação é inferido do código do editor com memória estável. A opção `original=True` reproduz apenas os três efeitos indicados, sem executar o salvamento.

| Caso | Referência | Prévia ou leitura local |
|---|---|---|
| EXT-CLUB-01 | 1054 relê o moral e sobrescreve o valor solicitado antes de salvá-lo | A prévia aceita o valor solicitado. Com `original=True` mantém o moral capturado. |
| EXT-CLUB-02 | 578 altera WageUsed no objeto, mas 1023 omite +192 | A prévia financeira aceita o gasto. Com `original=True` mantém o gasto capturado. |
| EXT-CLUB-03 | 219 recompõe a máscara só com caixas visíveis. 220 aceita código principal desconhecido. | A prévia preserva os bits não expostos e o código existente. Com `original=True` descarta bits fora de 0xB0F. |
| EXT-CLUB-04 | 577 oculta finanças inválidas. 578 acessa Finances sem testar a presença. 1053 instancia Stadium mesmo com ponteiro nulo. | Blocos ausentes ficam explícitos. Assinatura financeira divergente impede leitura dos valores. Erro de memória interrompe a captura. |
| EXT-CLUB-05 | 1053, 1056 e 1078 limitam a carga a menos de 200. 1057 percorre o conjunto se a contagem é positiva. | Vetores vazios são aceitos. Contagem excessiva, filiação nula ou duplicada e equipe inconsistente geram erro ao carregar o vetor correspondente. |
| EXT-CLUB-06 | 572, 573 e 575 ajustam o texto aos limites. 215 cria a data do controle. | A leitura preserva valores brutos. A prévia rejeita entradas fora da faixa. Data inválida retorna None e mantém dia e ano. |
| EXT-CLUB-07 | 577 abre uma equipe pelo índice. 1142 e 1143 acrescentam uma linha ou todas à lista da janela. | A ficha mostra todas as equipes internas, com tipo numérico se desconhecido. A API selection(row) devolve identidades resolvidas, e selection() inclui todas na ordem, sem acionar janela. Ver [elenco](squad.md). |
| EXT-CLUB-08 | 217 atualiza a filiação selecionada e 1057 percorre todas. 1054 encadeia estádio, filiações, finanças, clube e equipe. | Prévia isolada por componente, sem propagação automática entre referências ao mesmo estádio, sem persistência ou recriação dos controles gráficos. |

## Conferência

Execute na raiz com Python 3.9+ e o caminho local do executável de referência.

```sh
FMRTE_EXE=/caminho/FMRTE.exe python3 -m unittest discover -s tests -v
python3 tools/validar.py
```

FM-010, 011 e 048–052 têm testes sintéticos em tests/test_club.py. ClubEvidence compara inicializadores, campos, chamadas e chaves diretamente no CIL quando FMRTE_EXE está definido. Sem o executável esses testes são ignorados. Os dados simulados cobrem dois clubes de nomes parecidos, equipe B antes da principal, compartilhamento de estádio, caixa negativo, ano bissexto, benefícios desconhecidos e alteração durante a leitura.

**Homologação pendente.** Em cópia descartável de cada versão no Windows, registre IDs, equipe, idioma e moeda. Compare as fichas com o original antes e depois de alternar equipe. Teste um clube sem finanças e outro com filiações em ambas as direções. Compare no original a releitura de moral, gasto salarial e benefícios após alterar um campo por vez. Registre os resultados conforme o [método](metodo.md). A validação da matriz comprova os vínculos documentais.

## Auditoria 05.1 do PR #4

A revisão de 153a5da reproduziu quatro falhas na reconstrução. Os controles abaixo são extensões locais de consistência. Não há evidência de que o editor original faça essas verificações.

| Cenário reproduzido | Resultado após a revisão |
|---|---|
| A consulta da equipe 501 aceitava 501.0 | As APIs de clube, equipe e elenco exigem inteiro sem sinal de 32 bits, como Player e Staff. |
| A equipe trocou de proprietário depois da seleção | TeamSnapshot.read exige uma escolha de list_teams ou da ficha do clube. Confere cabeçalhos, posição global, identidade, vínculo, posição no clube, tipo, quantidade de atletas e liga. Ao final relê os bytes. |
| O clube perdeu a equipe que originou sua entrada no índice e o vetor interno estava vazio | A captura revalida a equipe de origem antes de aceitar a lista vazia. |
| O ID ou o nome curto do clube afiliado mudou depois da pesquisa | A ficha e a seleção comparam os dois campos com o índice por ponteiro. Contrapartes sem equipe indexada continuam legíveis diretamente, sem inferir uma correspondência pelo nome. |

O teste test_shared_index_player_staff_and_loan usa a mesma partida sintética para as cinco fichas. Nas quatro builds, o clube 77 é o empregador e o clube 78 recebe o empréstimo do jogador 11. Uma relação aponta ao clube 77 e outra à equipe B de ID 502. O teste compara a carreira esportiva e a técnica do híbrido 14, os contratos de 13 a 15 e a seleção do elenco 501. Compara também os bytes antes e depois das prévias de moral institucional e inspiração dos jogadores.

Para repetir a verificação de compatibilidade, disponibilize a árvore de ac133bf em ../base04 e execute da raiz da revisão candidata, com FMRTE_EXE absoluto. O comando usa os testes antigos com o pacote Python da revisão candidata.

```sh
PYTHONPATH="$PWD" python3 -m unittest discover -s ../base04/tests
```
