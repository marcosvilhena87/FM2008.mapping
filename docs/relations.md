# Fase 03.7.2 — Relations e Relation

A consulta detalhada com `py -3 -m src.fm2008 --player 12345` mostra posição,
rótulo, nomes candidatos, ponteiro, códigos e intensidade bruta. Substitua o ID
pelo resultado da pesquisa. O modo resumido mantém relations=None. A leitura
detalhada sem vínculos retorna uma coleção vazia compatível com tuple.

## Evidência estática e endereçamento

Os RIDs são de MethodDef do [executável de referência](binary-reader.md).
Para repetir a análise, use o [desassemblador](cil.md) com os RIDs abaixo.

- 747, 741–742 e 1154. O jogador comum usa p+444 e o jogador-técnico p+208.
  No primeiro caso a base da pessoa é p+236. Ambos leem pessoa+208.
- 1232. O técnico usa pessoa+208. O ramo de treinador humano deixa Relations
  nulo. Relations.from_staff verifica a identidade pela captura da comissão.
- 1319–1321. O descritor aponta para o vetor em +4 e contém a quantidade em +8.
  O construtor original desativa a coleção para contagem assinada >=200.
  O projeto mantém LoadError para contagens inválidas, inclusive negativas
  representadas como uint32. Descritor nulo produz lista vazia. A releitura
  do descritor e do cabeçalho detecta troca de vetor durante a captura.
- 1330–1332. Registro i em vetor + 8 × i. reference é o padrão de 32 bits de
  referencePtr, exposto sem sinal. O byte +5 não tem significado confirmado.
  A [auditoria](indices/auditoria.csv) confirma simetria dos quatro campos.
  O RID 1321 ignora lista nula, ponteiro -1 e itens nulos. O RID 1332 descarta
  os resultados das gravações. A implementação trabalha com registros densos.

Os quatro perfis v8_0_0, v8_0_1, v8_0_2v1 e v8_0_2v2 usam o mesmo cálculo
nos ramos examinados. Os testes simulam os quatro layouts. A validação em
partidas reais permanece pendente.

## Tela e conversões

RIDs 546, 548, 549, 553–557 e 559. Os textos vêm das chaves 6004–6011 do
[XML português](https://github.com/marcosvilhena87/FMRTE2008/blob/cac57cad924126c40d4a7afdcc79fb1e4ffe22de/Languages/portugues.xml).

| Opção | Texto | type1 / type3 na leitura | Saída original |
| --- | --- | --- | --- |
| 0 | Pessoa favorita | 3 / 1 | 3 / 1 |
| 1 | Não gosta da Pessoa | 3 / 2 | 3 / 2 |
| 2 | Clube Favorito | 1 / 3 | 1 / 3 |
| 3 | Não gosta do Clube | 1 / 4 | 1 / 4 |
| 4 | País Favorito | 2 / 70 ou 4 / 25 ou 72 para seleção nacional | 2 / 70 |
| 5 | Favoured Team | 4 / 25 ou 72 para equipe de clube | 0 / 0 |
| 6 | Outra Nacionalidade | 2 / 9 | 2 / 9 |
| 7 | Desconhecido | demais pares | 0 / 0 |

A tela mostra intensidade para pessoas e clubes. O RID 559 limita o texto
validado a 1–100. Já o RID 556 tenta converter o texto final para Byte e
retorna zero em caso de falha ou campo vazio. No RID 557 a troca de códigos
pode ocorrer mesmo sem nova seleção. O RID 1152 chama save nos controles
por despacho virtual. O caminho não equivale a chamar o RID 1321 diretamente.

Os RIDs 489–490, 495, 550 e 781 usam o endereço da pessoa. Os RIDs 551–552
passam pelo proprietário da equipe. A API aceita diretamente entidades do
índice, preserva candidatos múltiplos e não escolhe por nome. A opção 5 ou 7
não permite pesquisar um novo destino na tela original. Para equipe ambígua
ou ausente, a extensão apresenta Desconhecido e conserva a referência bruta.

## Prévias em cópias

Exemplo com player detalhado e index da mesma captura, para um vínculo de clube.

```python
club = index.resolve(0x61000, "clube")[0]  # endereço ilustrativo
edited = player.relations.preview(0, index, choice=2, target=club, value=85)
plan = edited[0].writes()
raw = edited.to_bytes()
```

preview mantém campos não editados e exige destino ao mudar de categoria.
preview_original_save(opção, texto) simula separadamente a conversão com perda
do editor. writes retorna pares de endereço e bytes na ordem +4, +6, +7, +0.
Não emite operação em +5. to_bytes reconstrói a cópia integral, inclusive +5.
Nenhum desses métodos altera a partida. Não há criação ou remoção de slots.

[Implementação](../src/fm2008/relations.py) · [Testes FM-008 e FM-043](../tests/test_relations.py).
Defina FMRTE_EXE para incluir a comparação dos dois switches com o original.
