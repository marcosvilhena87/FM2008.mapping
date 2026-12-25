# Fase 03.5 — Personality

[FM-031](matriz.csv) · [Referência](referencia.md) · [Índice gerado](indices/personalidade.csv) · [Métodos](indices/metodos.csv) · [Auditoria geral](auditoria.md)

## Caminhos de leitura

O construtor 653 chama 672, que armazena o ponteiro e lê oito bytes independentes. O ponto de partida P é o endereço da entidade no vetor correspondente. O endereço do bloco B é o valor de 32 bits lido no deslocamento indicado abaixo. Os bytes dos traços ficam em B + 28 até B + 35. Não são bytes do bloco Skills.

| Build | Inicializadores Players / Persons | Jogador P | Jogador-técnico P | Técnico ou treinador humano P |
|---|---|---|---|---|
| 44497 · 8.0.0 | 756 / 1173 | +440 | +204 | +204 |
| 48774 · 8.0.1 | 755 / 1172 | +440 | +204 | +204 |
| 52395 · 8.0.2 v1 | 754 / 1171 | +440 | +204 | +204 |
| 52512 · 8.0.2 v2 | 754 / 1170 | +440 | +204 | +204 |

747 escolhe 786 no jogador comum e 1178 no tipo 1. A base pessoal do comum é P + 236, portanto somar 204 resulta em 440. Em 1232 a comissão usa 1178 depois dos ramos de tipo. 782 também resolve por índice, sem chamada direta identificada. Não usar +204 diretamente no jogador comum, pois na série 8.0.2 esse deslocamento aponta para Skills.

## Leitura, interface e gravação

| Campo original | Offset de leitura e escrita | Getter / setter | XML | Rótulo em português |
|---|---:|---|---|---|
| Adaptability | 28 | 656 / 657 | l124 | Adaptabilidade |
| Ambition | 29 | 658 / 659 | l125 | Ambição |
| Loyalty | 30 | 660 / 661 | l126 | Lealdade |
| Pressure | 31 | 662 / 663 | l127 | Pressão |
| Professional | 32 | 664 / 665 | l128 | Profissionalismo |
| Sportmanship | 33 | 666 / 667 | l129 | Sportmanship |
| Temperament | 34 | 668 / 669 | l130 | Temperamento |
| Controversy | 35 | 670 / 671 | l131 | Controvérsia |

O gerador verifica os campos internos, os métodos de acesso, as chamadas de byte, os offsets, os vínculos de texto 422 e 263, a linha vertical de cada rótulo e a associação aos validadores em 397 e 238. Os métodos 420 e 261 usam 3018 para o grupo. As telas vinculam Controversy em terceiro lugar, mas o campo ocupa a última posição na memória. Não há inversão de valores.

749 e 1233 chamam 673 quando há personalidade. A rotina grava todos os oito bytes. A omissão de capacidades do tipo 1 registrada em A09 ocorre depois da chamada de personalidade. Os perfis de atributos e as posições não participam da conversão desses oito valores.

## Registro de divergências e limites

| ID | Evidência | Decisão |
|---|---|---|
| P01 | Em 1085 a referência de currentP.Personality é atribuída ao objeto de trabalho. 654 e 655 redirecionam o ponteiro compartilhado ao destino antes da seleção final e de 749. O efeito em salvamentos posteriores depende da vida do objeto. | clone_from copia os bytes para uma nova instância com o ponteiro do destino. Origem e destino anteriores ficam intactos. A clonagem integral de jogadores continua fora desta API. |
| P02 | 747 e 1232 passam o resultado do auxiliar ao construtor sem testar nulo nesse trecho. | Ponteiro zero estável retorna None. Ponteiro inválido, leitura parcial ou alteração do vínculo durante a captura interrompem a operação. A verificação não garante atomicidade do processo. |
| P03 | 672 lê bytes sem limite de 20. 248 e 407 usam Int32.TryParse e limitam o texto a 1–20, com 1 para falha. | Preservar o bruto, inclusive 0 e 255. Normalizar apenas entradas editadas. A implementação aceita sinais decimais simples e não emula particularidades regionais do Windows. |
| P04 | O identificador e a chave l129 mantêm Sportmanship nos dois idiomas. | Conservar a grafia para compatibilidade. O sentido em português é desportividade. |
| P05 | 673 descarta os oito retornos de gravação, conforme A10. | Edição local imutável. A API não declara sucesso de persistência. |
| P06 | A reconstrução anterior expunha somente um mapa sem ponteiro. | Personality preserva o acesso por chave, iteração e items(). Acrescenta raw, pointer e leitura independente de comissão. A igualdade de mapas compara valores. Para identidade de bloco compare pointer explicitamente. |

## Uso e verificação

Exemplo de simulação com dois campos na ficha detalhada de um jogador ou jogador-técnico.

```sh
python -m src.fm2008 --player 12345 --personalidade Ambition 18 --personalidade Pressure 16
```

Para campos repetidos prevalece a última entrada. A escala 100 dos atributos não afeta a personalidade. A leitura de comissão está disponível pela API Python com uma entidade do mesmo índice.

```python
from src.fm2008 import Personality

origem = jogador.personality
destino = Personality.from_staff(mem, indice, entidade_comissao)
if origem is not None and destino is not None:
    copia = destino.clone_from(origem)
    previa = copia.with_values({"Loyalty": 19})
```

[Regressões](../tests/test_personality.py) usam memória sintética nas quatro builds. Para regenerar os índices, seguir a [auditoria](auditoria.md). A homologação exige comparar os oito valores em ambas as telas por build e, em cópia descartável da partida, conferir origem e destino após clonagem, salvamento e recarga pelo editor original. O estado implementado na matriz cobre leitura e simulação.
