# Fase 10 · Sessão do editor

A API de uso sequencial reúne pesquisa, elenco, fichas e edição durante uma conexão. No Windows, abra uma cópia descartável da partida e mantenha o jogo pausado. O exemplo usa a conexão padrão de leitura.

```python
from src.fm2008.windows import editor_game

with editor_game() as session:
    hits = session.search("João", "jogador")
    if hits:
        session.add(0)
        ficha = session.open_item(0)
        print(session.active.entity.id, session.active.nodes)
        session.section("playerAttributes")
        print(session.card().skills)
        if "clube" in session.links():
            session.follow("clube")
            print(session.links().keys())
            session.back()
```

## Evidência do original

O teste opcional em [test_session.py](../tests/test_session.py) lê o CIL do executável de referência identificado na [auditoria global](auditoria-global.md). Compara a sequência dos nomes de seções no RID 110, o conjunto no 116 e as chamadas indicativas nos demais métodos abaixo. A análise estática não confirma a aparência nem a ordem dos eventos em execução.

| Cenário | RIDs | Comportamento na sessão |
| --- | --- | --- |
| FM-017 | 108, 166, 167 | O original ignora índice negativo e tipo 122. A API só lista entidades. Adicionar conserva repetições. Abrir usa a posição na lista acumulada. Limpar esvazia as duas listas e preserva a ficha. |
| FM-019 | 169 e resolução existente | Abrir a tela atual usa a identidade do índice. Destino nulo retorna None e mantém a ficha. |
| FM-020 | 109, 110, 116, 170, 171 | Conserva a seção pelo nome quando possível. Caso contrário abre a primeira. Anterior e próximo percorrem irmãos e param nos extremos. Técnico, híbrido e treinador humano têm respectivamente 4, 7 e 3 nós. |
| FM-021 | 1090–1092 e 110 | A API expõe destinos de contexto resolvidos. O cabeçalho visual continua pendente. |
| FM-052 | 1142, 1143 | Duplo clique e inclusão coletiva usam a mesma lista da pesquisa. A linha corresponde à grade de jogadores resolvidos. |

## Uso e extensões

- Os índices começam em zero. `search` substitui apenas os resultados. `add(0, 2)` valida o lote inteiro. `open_item(0)` abre a primeira entrada acumulada. O seletor auxiliar `Selection` permanece independente.
- `step(-1)` e `step(1)` percorrem as seções. A extensão `back()` e `forward()` percorre visitas a fichas e seções. Uma visita nova após voltar elimina o caminho futuro. Cada abertura relê a ficha antes de mudar o cursor. `cloneCenter` representa somente o nó original.
- `links()` lista as chaves disponíveis. O empréstimo fica separado do empregador. Em clube ou país, `equipe:501` e `liga:501` usam o ID da equipe. Na classificação, `equipe:0` usa a linha física. Equipes abrem a ficha do proprietário mantendo a equipe escolhida.
- Para selecionar jogadores, siga uma chave de equipe, abra `section("clubPlayers")` e consulte `roster()`. O retorno inclui alertas por posição física no elenco do clube ou nos registros da seleção. Use `add_roster(0)` para o primeiro jogador válido ou `add_roster()` para todos. Se a grade exibida mudar, atualize-a antes de repetir. A inclusão coletiva apenas organiza a lista.
- `prepare("jogador", fitness=9000)` usa a identidade de `playerDetails` ou `playerAndStaffDetails`. A tabela PANELS em [session.py](../src/fm2008/session.py) enumera os nove painéis. A classificação exige `slot` e a edição de equipe exige seleção explícita. Um plano pendente impede navegação e recarga até `cancel(plan)` ou `save(plan)`. Só `editor_game(writable=True)` permite gravar. Consulte os [limites da edição](edicao.md) antes de usar restauração ou recibos.
- `reload()` refaz o índice da mesma partida e descarta listas, visitas e restauração. Trocas detectadas de cabeçalho encerram a sessão. Ao trocar de partida, abra outra conexão mesmo se os cabeçalhos coincidirem. Os recibos não identificam o arquivo salvo.

## Validação

Execute `python -m unittest discover -s tests -p test_session.py -v` na raiz. Defina FMRTE_EXE para incluir o confronto estático. As quatro builds usam memória simulada. A matriz registra 14 consultas, 36 prévias, 3 cenários parciais e 6 ausentes.

Em cada build real, selecione dois homônimos, alterne preservando a seção, edite somente o primeiro e confira os dois após reabrir a cópia. Repita com equipe principal e reserva, seleção nacional, técnico híbrido e linha de classificação. Registre IDs, seção, revisão, recibo e valores antes e depois. A interface gráfica e a persistência real seguem sem homologação.

## Fase 10.1 · Auditoria da sessão

A revisão reproduziu três falhas em memória simulada antes da correção.

| Caso | Comportamento corrigido | Teste em cada build |
| --- | --- | --- |
| FM-019 | Quando a tela do jogo aponta para uma equipe, a visita conserva a equipe junto ao clube ou país. A consulta isolada continua retornando o proprietário por padrão. | test_current_team_context |
| FM-021 | Se outra equipe ocupa a linha da classificação após a exibição, o clique é recusado e a visita não muda. Consulte novamente links() antes de escolher o destino. | test_changed_standing_before_click |
| FM-016 e FM-056 | A sessão compara liga, equipe e proprietário exibidos com a identidade capturada pelo plano. Se houver divergência, cancela o plano antes de disponibilizá-lo. | test_changed_standing_before_plan e test_change_during_prepare |

A sessão mantém a última ficha exibida separada das releituras internas. Abrir uma visita, navegar no histórico, solicitar card() ou listar links() atualiza a referência. Depois de preparar, a conferência de bytes pelo serviço de edição continua obrigatória. Uma consulta à pesquisa ou uma limpeza das listas não transfere a edição para outro registro.

A suíte também cobre recarga com falha, invalidação da restauração após recarga e troca de linha entre preparação e gravação. Esses testes não garantem atomicidade contra alterações simultâneas do jogo. A validação em processo real e a reabertura de partidas continuam pendentes.
