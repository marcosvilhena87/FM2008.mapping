# Fase 03.4.1 — Auditoria do FMRTE 2008

[Executável e revisão](referencia.md) · [Métodos por RID](indices/metodos.csv) · [Comparação por campo](indices/auditoria.csv) · [Matriz funcional](matriz.csv)

A comparação cobre as 262 instruções que chamam diretamente ScanFunctions.save* em 16 métodos do executável. Há 259 coincidências simbólicas de campo e largura, duas trocas de campos e uma releitura destrutiva. As 262 chamadas descartam o retorno com pop. As 22 linhas adicionais identificam leituras selecionadas sem par direto no mesmo deslocamento. Incluem IDs, vínculos e ponteiros que podem ser deliberadamente protegidos.

O gerador agrupa leituras pelo símbolo do deslocamento dentro de cada par de métodos. Usa os auxiliares 761–763 para nomes e resolve o getter 359 para o preço acordado. Leituras repetidas podem convergir. A classificação simetrico não verifica base, condição, valor efetivo, permissões ou persistência. Por exemplo, as cinco gravações de Coach existem no método, mas o tipo 1 não passa por elas. Os casos abaixo complementam a comparação automática com inspeção de fluxo.

## Registro de divergências

| ID | Evidência no original | Tratamento e limite |
|---|---|---|
| A01 | 844 lê centro em +48 e direita em +49 de Skills. 845 grava os dois NewPosAtcMid invertidos nas quatro builds. 792–795 e 394 mantêm a associação correta. | [Positions](positions.md) preserva a ordem. Apenas preview_original_save reproduz a troca para comparação. |
| A02 | 749 chama 845 com posições presentes. Caminhos como 20, 423, 1085 e 1144–1146 podem salvar posições mesmo sem edição intencional delas. | As prévias de elenco e perfil preservam o objeto Positions. Uma ação isolada não deve regravar a ficha inteira. |
| A03 | 747 lê nomes e nação do híbrido em +44/+48/+52/+80. 749 usa +280/+284/+288/+316 do comum. Há diferença de 236 bytes nas quatro builds. | A leitura e a revalidação usam a base pessoal. Gravação de identidade pendente. Não extrapolar os endereços do comum. |
| A04 | 747 consulta +48 para estados, sobreposto ao sobrenome do híbrido. Mesmo os marcadores podem coincidir. | Player agora retorna None para ambos no híbrido, sem percorrer o sobrenome como bloco médico. Perde-se a indicação eventual do original. Endereço real ainda desconhecido. |
| A05 | 577 e 1046–1047 expõem moral. Em 1054 uma nova leitura substitui Club._morale antes da gravação de 16 bits. | ClubValues.with_changes conserva o novo valor na cópia. Não há releitura. |
| A06 | 1024 lê WageUsed, 578 encaminha o valor convertido a 1009, mas 1023 só grava cinco outros campos. | A cópia mantém inclusive zero. Não foi demonstrado se o jogo recalcula a folha ou se o controle aceita edição em todas as configurações. Nenhuma gravação proposta no processo. |
| A07 | 1078 percorre i menor que count. 1144–1146 usam i menor que Length menos um. Um último atleta válido fica de fora, inclusive em elenco unitário. | preview_squad percorre todos os slots. Não estender a conclusão a vetores globais que podem conter sentinelas. |
| A08 | 1078 pode deixar lacunas após a filtragem. 747 pode ficar sem contrato quando 356 falha. 1146 usa o contrato sem conferir sua presença. | Slot vazio gera aviso. Sem contrato, a inspiração aplica somente os dados esportivos e informa o resultado parcial. Estados desconhecidos permanecem desconhecidos. |
| A09 | 1232, tipo 1, entra em IL_0027 e lê CA, PA e três reputações. Após as operações comuns, o switch de 1233 envia esse tipo a IL_02C4, ret. | Omissão confirmada nesse ramo. O RID 716 usa os campos esportivos distintos. Ver [dupla carreira](player-staff.md). Nenhuma extensão automática de escrita. |
| A10 | 602–605 retornam um resultado que os chamadores descartam. A indicação de sucesso de 131 não comprova a gravação de cada campo. | As prévias são locais. Para homologar escrita será necessário conferir o resultado de cada operação e reler as alterações. |
| A11 | 584 dimensiona a lista pelo total de processos, preenche correspondências e 585 testa o comprimento. Pode sobrar PID zero. 960 admite seleção de contingência de versão. | [Carregamento](carregamento.md) filtra candidatos e recusa ambiguidade e build desconhecida. |
| A12 | 1146 atribui moral 100, enquanto a interface individual 397, 407 e 422 trabalha com 1–20. | A inspiração conserva 100 na simulação. Não há prova de que reduzir para 20 seja equivalente. |
| A13 | 1124 define CA e PA temporariamente. 1134 salva atributos, sem demonstrar persistência das capacidades. | preview_profile mantém CA e PA por padrão. include_ability=True é uma extensão explícita que aplica os dois alvos na cópia. |
| A14 | 846–953 usam escala inteira. Um byte 99 pode aparecer como 19 e voltar como 95 se reeditado. | [Atributos](player-attributes.md) preservam bytes intocados. Arredondamento original mantido. |
| A15 | 110 e 1141 calculam idade a partir da duração em ticks. Pode divergir do aniversário civil. | [PlayerInfo](player-info.md) distingue as duas regras. Conversões de moeda permanecem separadas dos valores brutos. |
| A16 | 1319 impõe limite de 200 às relações. Uma lista fora do limite pode parecer vazia. | A leitura recusa a contagem inválida. Não ampliar o limite sem evidência. |
| A17 | Chave 0034, despacho 94–95, seletores 485–486 e diferenças entre traduções exigem distinguir legenda e ação. | [Inventário](inventario.md) conserva os recursos e vínculos originais. Uma divergência textual isolada não justifica remover ou renomear uma ação. |

## Uso e reprodução

Em Python, com uma sequência de jogadores detalhados já lidos, use as funções de [edits.py](../src/fm2008/edits.py).

```python
from src.fm2008.edits import ClubValues, preview_profile, preview_squad

clube = ClubValues(morale=8, wage_used=456)
alterado = clube.with_changes(morale=14, wage_used=0)
# Com jogadores carregados, cada resultado informa slot, player e warning.
resultados = preview_squad(jogadores, "inspire")  # também heal e unban
perfil = preview_profile(jogador, "legend", include_ability=True)
```

ClubValues recebe dois inteiros brutos fornecidos pelo chamador e verifica largura assinada. Não lê um clube nem determina os limites esportivos. As prévias não alteram o executável, o índice, a partida ou a interface de linha de comando.

Com as dependências do [inventário](inventario.md) e uma cópia da referência, execute na raiz do projeto.

```sh
python tools/inventario.py /caminho/FMRTE2008 /tmp/indices-fm
diff -qr docs/indices /tmp/indices-fm
python tools/validar.py
python -m unittest discover -s tests
```

[Regressões](../tests/test_audit.py) cobrem o catálogo, alterações independentes de clube, último slot válido, lacunas, contrato ausente, perfis e colisões de marcadores nas builds 44497, 48774, 52395 e 52512. A matriz mantém os 59 itens originais. Isso mede rastreabilidade, não paridade funcional. Para homologação, comparar antes e depois em partidas descartáveis de cada build, repetir após recarregar e verificar também os campos que deveriam permanecer intactos.
