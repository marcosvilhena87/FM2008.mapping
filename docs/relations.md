# Fase 03.7.3 — Relations e Relation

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

## Auditoria de consolidação

Referência SHA-256 `e7ba25394eb1f69fc73814a4cbe198a45a5681670f7472a07d9ba9f2a0b3fb07`.
Os testes opcionais de evidência usam o executável sem executá-lo.

### Como a interface chega à gravação

1. O RID 122 cria o painel, define personType e chama load virtual. O RID 1154
   monta os controles individuais. O RID 553 interpreta cada registro.
2. O RID 131 invoca save do controle base (RID 5). O painel sobrescreve esse
   método no RID 1155 e chama o RID 1152. Este seleciona controles relation
   e despacha novamente pelo RID 5. O método individual é o RID 557.
3. O RID 557 substitui type3, type1 e value e chama o RID 1332. A busca nos
   1375 corpos encontrou duas chamadas diretas ao RID 1332 (557 e 1321)
   e nenhuma ao 1321. O RID 749 não salva a coleção por esse caminho.
   A ausência de chamada direta não exclui reflexão.
4. Os quatro retornos de gravação são descartados. A mensagem de sucesso do
   RID 131 não comprova que cada campo foi persistido. O RID 1085 atribui a
   coleção do jogador de destino ao objeto de trabalho em IL_00F0–00F7.
   Essa atribuição isolada não comprova cópia de relações para o jogo.

### O que os códigos permitem concluir

No RID 553, IL_0242–0247 consulta os RIDs 1003 e 1004. A busca percorre os
slots anteriores ao último e retorna -1 na falha. O chamador passa o resultado
diretamente ao teste de nacionalidade, que não valida o índice antes de ler.
A implementação evita essa consulta inválida e aceita apenas uma equipe
inequívoca. Nos testes dos dois ramos, 72 e 25 convergem para a opção 5
em IL_026E ou 4 em IL_029D. O jogo pode distinguir esses códigos em outros
contextos. A prévia conserva a codificação observada.

Os RIDs 754–756 configuram o deslocamento pessoal 236 usado no RID 781.
Os RIDs 991–994 configuram o deslocamento 56 usado pelo RID 1000 para obter
o proprietário da equipe. A seleção de uma pessoa exige um ponteiro final
sem colisão com outra entidade compatível.

Os RIDs 1331 e 1332 usam quatro bytes a partir de +0 e um byte em cada posição
+4, +6 e +7. O passo 8 no RID 1320 delimita os registros. Não há evidência
para classificar +5 como preenchimento ou como outro campo. O teste percorre
os 256 valores de +5 e reaplica os planos em uma cópia local.

### Diferenças previstas ao salvar sem editar

original_changes calcula as diferenças de uma linha nova após carga normal,
sem validação por foco nem interação. As chaves mapeiam valor antigo e novo.
Um dicionário vazio indica equivalência nessa simulação. None indica equipe
indeterminada para os códigos 25 ou 72. O console exibe esse diagnóstico.

| Registro inicial (type1, type3, value) | Condição | Resultado simulado |
| --- | --- | --- |
| 4, 25, 91 | equipe de clube | 0, 0, 0 |
| 4, 72, 91 | equipe nacional | 2, 70, 0 |
| 2, 9, 8 | outra nacionalidade | 2, 9, 0 |
| 3, 2, 255 | pessoa, sem evento de validação | 3, 2, 255 |

O RID 553 preenche a intensidade nos ramos 1 e 3, deixa o texto inicial
no ramo 2 e limpa o texto no ramo 4. O RID 556 transforma texto vazio em zero.
A referência não é corrigida automaticamente quando o tipo muda, o que pode
deixar um ponteiro de equipe associado ao código de país.

### Plano diferencial em cópia

Para um vínculo de pessoa ou clube com intensidade editável, use o jogador
detalhado e o mesmo índice da captura.

```python
edited = player.preview_relation(index, 0, value=85)
changes = edited.relations.changed_writes(player.relations)
```

A prévia rejeita identidade de outra captura. O plano exige quantidade,
endereços contíguos na mesma ordem e byte +5 preservados. Compara os bytes
dos campos mesmo quando a igualdade lógica da classe ignora endereço e +5.
As leituras repetem o bloco de dados e o cabeçalho para detectar mudanças,
sem garantia de atomicidade. O plano não revalida o processo em tempo real.

A homologação no Windows deve comparar uma cópia da partida antes e depois
de abrir e salvar cada categoria, com e sem mudança de foco. Registrar o vetor,
os oito bytes por posição, as referências e o resultado da releitura por build.
