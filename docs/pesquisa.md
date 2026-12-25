# Pesquisa, indexação e resolução de entidades

A Fase 02 implementa FM-003, FM-017, FM-018 e FM-019 no núcleo Python. A interface disponível é o terminal. A seleção e o cancelamento também estão disponíveis pela API. A comparação com partidas reais permanece pendente.

## Consultar uma partida

Abra uma única instância do FM 2008 no Windows, carregue e pause uma partida. Na raiz do repositório, execute uma das consultas abaixo com Python 3.9 ou superior. Os nomes e IDs são exemplos.

```powershell
py -3 -m src.fm2008 --buscar "João" --buscar "12345"
py -3 -m src.fm2008 --buscar "Sil" --tipo jogador --campo sobrenome
py -3 -m src.fm2008 --buscar "Bra" --tipo nacao
py -3 -m src.fm2008 --buscar "Liga" --tipo liga
py -3 -m src.fm2008 --atual
```

Cada execução faz uma carga. Repita --buscar para reutilizar o índice. --atual lê a seleção ao fim da indexação. Sem argumentos, o programa continua mostrando apenas os totais do carregador.

| Escopo | Nome pesquisado | ID pesquisado |
| --- | --- | --- |
| Padrão | Jogador, clube e comissão | Jogador, equipe de clube e comissão. A equipe é apresentada pelo clube proprietário. |
| jogador ou comissao | Prenome, sobrenome, nome completo e apelido | Pessoa do tipo indicado |
| equipe | Nome longo ou curto da organização | Equipe específica |
| clube | Nome longo ou curto | Clube proprietário |
| nacao | Nome da nação | Nação |
| liga | Nome da liga | Liga |

**Por que o ID exibido pode ser diferente?** Um clube pode ter várias equipes. Se as equipes 501 e 502 pertencem ao clube 77, a busca padrão por 502 apresenta o clube 77. Use --tipo equipe para ver a equipe 502 ou --tipo clube para pesquisar 77. A busca de nome padrão exibe esse clube uma única vez.

Os campos nome, sobrenome e apelido restringem a busca a um componente da pessoa. A comparação usa prefixos literais sem diferenciar maiúsculas. Aceita Unicode composto ou decomposto e conserva acentos. Uma consulta vazia não devolve todo o cadastro. Consultas numéricas sem campo usam o índice de IDs.

## Evidências da engenharia reversa

RIDs decimais do [inventário da revisão cac57ca](indices/metodos.csv). Os módulos [entities.py](../src/fm2008/entities.py) e [search.py](../src/fm2008/search.py) separam leitura do jogo e consulta local.

| RIDs | Comportamento identificado |
| --- | --- |
| 89, 94–95, 104, 106–107 | A janela principal separa inteiro e texto. As três famílias de pesquisa são jogadores, equipes e comissão. |
| 594–595, 759–771, 774–781 | Nomes UTF-16LE. O ID de jogador está em +256. Os três nomes partem de +280, +284 e +288. A referência usada pela tela é a base +236. |
| 1176–1177, 1182–1191 | O vetor de pessoas preserva os índices dos técnicos, jogadores-técnicos e treinadores humanos. ID em +20, nomes em +44, +48 e +52. |
| 967, 977–984, 991–1005, 1052 | O ID buscado por 997 vem da equipe. O vínculo em +56 leva ao proprietário, que tem ID próprio, nome longo e nome curto. A classificação depende da build. |
| 291–299, 504–515, 518 | Ligas e nações têm ID em +20 e nome em +60 ou +40, respectivamente. Uma seleção nacional aponta para a nação. |
| 169, 1098 | A tela atual usa um endereço por família de versão. A resolução considera equipe, jogador, nação e liga. |
| 108, 166–167, 484–496, 777–779 | Listas de resultados, seleção, limpeza, confirmação, cancelamento e busca por componente do nome. |

Os nomes de pessoa usam uma referência adicional em +36. A estrutura de texto aponta para a cadeia por +8. A leitura limita cada texto a 512 unidades UTF-16 e exige terminador alinhado. A última posição dos vetores é ignorada seguindo os limites dos laços originais. Não há comprovação de que seja sempre sentinela.

## API e ciclo de vida

```python
from src.fm2008.windows import game
from src.fm2008.loader import load
from src.fm2008.entities import build_index, current_entity
from src.fm2008.search import Selection

with game() as (memory, version, private):
    snapshot = load(memory, version, private, include_nations=True)
    index = build_index(memory, snapshot)
    atual = current_entity(memory, snapshot, index)

seletor = Selection(index)
resultados = seletor.search("Bra", kind="nacao")
if len(resultados) == 1:
    seletor.choose(0)
    print(seletor.confirm())
else:
    seletor.cancel()
```

- O índice mantém listas por ID e ponteiro para preservar colisões e homônimos. Uma tabela de chaves ordenadas permite busca binária por prefixo. Os resultados seguem a família e a ordem dos vetores.
- index.at(tipo, posição) consulta a posição de origem. Para clubes, usa a primeira equipe. Nações obtidas só por vínculo recebem posição local após o vetor auxiliar. index.teams(clube.ptr) recupera todas as equipes. index.resolve(ponteiro, tipo) devolve todas as correspondências do tipo.
- index.issues identifica registros que não puderam ser lidos. A CLI avisa quando o índice é parcial. Sem nenhum registro legível e com erros, a operação falha. A releitura dos cabeçalhos detecta mudança de vetor ou quantidade, sem garantir imutabilidade de cada campo.
- Consultas locais continuam disponíveis após fechar o processo de leitura. Para atualizar a partida, recrie a captura e o índice. A consulta à tela atual exige a captura original e o processo aberto.

## Diferenças deliberadas e limites

O original percorre listas e usa expressões regulares em parte das buscas de jogador. A reconstrução trata pontuação literalmente, normaliza espaços, admite abreviação do prenome com sobrenome composto e mantém todos os IDs coincidentes. O seletor não escolhe automaticamente um homônimo. A busca direta de liga, o filtro por ID do clube e a resolução adicional de comissão por ponteiro são extensões.

A carga padrão original não aciona o vetor de nações. Em modo de pesquisa a implementação procura também a assinatura do RID 505 e agrega vínculos de pessoas, clubes e seleções. Sem esse vetor, nações sem vínculos podem ficar ausentes. A pesquisa padrão reserva nações ao filtro explícito. Clubes sem equipe vinculada não são inventariados.

Para homologar, compare o editor original e a CLI em cada build. Registre consultas por ID e apelido, dois homônimos, clube com reservas, técnico híbrido e a tela atual de jogador, equipe, seleção e liga. Compare conjuntos, ordem, grafia e última entrada. Repita após trocar de partida.
