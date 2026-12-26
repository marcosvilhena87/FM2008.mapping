# Fase 11 · Elencos e central de clonagem

A API de [sessão](sessao.md) usa a conexão do editor. A CLI continua em leitura. O código prepara alterações em memória para jogadores comuns do índice da mesma partida. Não grava o arquivo salvo pelo jogo. A interface gráfica, o desempenho com bases grandes e a persistência real nas quatro builds aguardam homologação.

## Clonar dois destinos

Neste exemplo os IDs são ilustrativos e a conexão é somente de leitura. A lista compartilhada pode receber resultados da pesquisa ou da grade de jogadores.

```python
from src.fm2008.windows import editor_game

with editor_game() as s:
    for pid in (11, 12, 16):
        if len(s.search(pid, "jogador")) != 1:
            raise ValueError("Jogador ausente ou ambíguo")
        s.add(0)
    s.open_item(0)
    s.section("cloneCenter")
    s.select_source()
    s.add_targets(1, 2)
    print(s.clone_list)
    plan = s.prepare_clone(exclude={"names", "common", "nation", "birth"})
    print(plan.source, plan.rows, plan.changes)
    s.cancel(plan)
```

Os índices começam em zero. add_targets recebe posições na lista compartilhada. remove_target recebe a posição na lista de destinos. Uma inclusão repetida preserva a primeira posição. A origem não pode ser destino. Trocar a origem limpa os destinos. clear_clone limpa a central e clear limpa as duas listas de pesquisa. A recarga invalida todas elas.

## Evidência e escopo da cópia

A inspeção CIL dos RIDs 1080 e 1081 identifica a montagem das opções. O 1083 carrega currentP. O 1084 consulta Contains antes da inclusão e o 1086 remove pela posição. No 1085 o registrador local 3 recebe currentP em IL_0047 e o switch de IL_0127 percorre as opções marcadas para recuperar valores do alvo. O despacho termina em savePlayer (749). Reutilizar o objeto com ponteiros redirecionados cria risco de transportar estado entre alvos. A implementação usa capturas independentes e uma origem imutável.

A posição marcada **exclui** o grupo. O conjunto vazio copia os quinze grupos. Excluir todos sem opções adicionais não grava nada.

| Índice | Chave | Conteúdo bruto |
|---:|---|---|
| 0 | names | Referências ao nome e sobrenome |
| 1 | common | Referência ao apelido |
| 2 | nation | Nacionalidade resolvida |
| 3 | birth | Dia e ano de nascimento em conjunto |
| 4 | personality | Oito bytes de personalidade |
| 5 | attributes | 54 atributos mapeados, preservando o byte reservado |
| 6 | positions | 25 posições e funções, sem trocar MAC e MAD |
| 7 | value | Valor em libras |
| 8 | asking_price | Preço pedido em libras |
| 9 | caps | Jogos internacionais |
| 10 | goals | Gols internacionais |
| 11 | youth_caps | Jogos de base |
| 12 | youth_goals | Gols de base |
| 13 | height | Altura |
| 14 | weight | Peso |

O RID 749 também despacha informações (716), estados médicos, contratos e empréstimos. A cópia padrão restringe as gravações às opções acima. A extensão explícita extra_info=True inclui CA, PA, três reputações, desgaste, condição, ritmo, moral e máscara de movimentos preferidos. Esse bloco é independente das exclusões. Contratos, empréstimos, relações, estados médicos, IDs e ponteiros de blocos de habilidades e personalidade permanecem no destino. Os nomes reutilizam objetos existentes, sem alterar os textos compartilhados. Não há conversão monetária, reescala ou normalização de valores brutos. Mudanças em nome, apelido ou país refazem o índice e limpam a navegação, inclusive após restauração.

## Operar sobre uma equipe

```python
with editor_game() as s:
    if len(s.search(501, "equipe")) != 1:
        raise ValueError("Equipe ausente ou ambígua")
    s.add(0)
    s.open_item(0)
    s.section("clubPlayers")
    print(s.roster().warnings)
    plan = s.prepare_squad("recover")
    print(plan.team, plan.rows, plan.changes)
    s.cancel(plan)
```

| Ação | Evidência | Efeito |
|---|---|---|
| heal | RID 1144 | Zera lesão ativa com marcador reconhecido |
| unban | RID 1145 | Zera suspensão ativa com marcador reconhecido |
| recover | Extensão isolada do 1146 | Condição e ritmo em 10000 |
| inspire | RID 1146 | Condição e ritmo em 10000, moral e satisfação em 100, insatisfações em zero |

Os três laços originais subtraem um do comprimento antes do salto condicional. A sessão inclui o último jogador e trata elencos unitários. Cada posição física tem um registro em rows. Lacunas, repetições e marcadores desconhecidos geram avisos. Sem contrato, inspire altera apenas os dados esportivos e registra o motivo. O valor bruto 100 da moral diverge da escala individual de 1 a 20 e requer confirmação em jogo. Ações de elenco exigem equipe de clube. Convocados podem alimentar a lista de destinos pelo seletor.

## Gravação e restauração

Em cópia descartável e com a partida pausada, abra editor_game(writable=True) e confira o plano antes de substituir o cancelamento pelo fluxo abaixo, na mesma sessão.

```python
result = s.save(plan)
print(result.ok, result.confirmed, result.attempted, result.error)
if result.ok and result.confirmed:
    receipt = result.receipt()
    print(s.verify_batch(receipt))
```

O lote é sequencial, sem atomicidade. A primeira falha interrompe a execução. confirmed lista as mudanças relidas. attempted identifica uma gravação de efeito incerto. Examine os avisos mesmo quando ok for verdadeiro. Um lote sem mudanças não emite recibo. Para desfazer, prepare undo = s.restore_plan(result), examine o plano e use s.save(undo) ou s.cancel(undo). A inversão só alcança o prefixo confirmado se a imagem observada continuar compatível. Em caso de divergência, descarte a cópia. Uma falha na reconstrução do índice encerra a sessão.

A sessão compara leituras antes e depois de cada transferência, verifica a contagem e bloqueia sobreposições detectadas. A busca por blocos compartilhados verifica referências de jogadores e, conforme o tipo, da comissão na preparação e antes da aplicação. A varredura pode ser custosa. Não há bloqueio do processo, nem garantia contra mudanças simultâneas ou referências externas ao conjunto examinado.

Os recibos contêm IDs e valores lógicos, inclusive textos de nomes, sem endereços. Guarde-os localmente. Salve pelo jogo, reabra a mesma cópia e chame verify_batch em uma sessão nova. O retorno vazio indica correspondência dos campos registrados. O recibo não autentica a partida e não prova que campos omitidos permaneceram intactos.

## Validação

A [suíte de lotes](../tests/test_batch.py) usa as builds 44497, 48774, 52395 e 52512. Exercita as quinze exclusões, grupos isolados com comparação de bytes, duas ordens de destinos, restauração, mudança do doador, falhas parciais, interferência vizinha, referências compartilhadas e elencos vazios ou unitários. FMRTE_EXE habilita a conferência estática do executável original. Compare também a origem, uma equipe reserva e registros externos ao lote depois de reabrir cada partida real.

## Fase 11.1 · Auditoria de integridade

A auditoria reproduziu quatro falhas e acrescentou testes em cada build.

| Falha | Correção |
| --- | --- |
| Um bloco externo começava um byte depois do bloco do destino | A verificação compara intervalos escritos com as faixas conhecidas de jogadores, habilidades, personalidade, estados, contratos e comissão. |
| O vetor de jogadores mudou sem alterar seu tamanho ou endereço | A sessão compara o conteúdo dos vetores de jogadores e pessoas com a captura original. |
| Outra entidade passou a compartilhar o bloco do próximo jogador durante o lote | A varredura se repete na mudança de jogador ou de bloco e no encerramento. O editor interrompe o lote ao detectar o conflito. |
| Um recibo aceitava um valor anterior booleano ou fora da largura do campo | A comparação valida IDs, tipos e faixas brutas dos valores anteriores e posteriores. |

Os mesmos controles se aplicam à restauração. Uma escrita curta que modificou bytes deixa a imagem incompatível com a inversão do prefixo. A sessão recusa essa inversão. Uma falha sem efeito no destino seguinte permite restaurar os campos confirmados se as verificações ainda passarem.

A suíte compara as operações dos quinze ramos do switch do RID 1085. Nas 60 combinações de grupo isolado e build, confere os bytes, compara o recibo em uma nova sessão simulada, restaura e confere o recibo inverso. A referência é a mesma memória sintética, sem salvar ou recarregar arquivos do jogo. Os recibos de nomes comparam textos, sem exigir os mesmos ponteiros.

As varreduras adicionais priorizam a integridade. O custo cresce com o tamanho da base e o número de mudanças de bloco. Ponteiros ilegíveis podem impedir a aplicação. A varredura de referências externas não ocorre entre todos os bytes de um mesmo bloco. O jogo pode alterar a memória entre uma conferência e uma gravação. Use somente partidas descartáveis e pausadas até concluir a validação real.
