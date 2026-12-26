# Fase 09 · Edição verificada por painel

O serviço cobre a parte de FM-016 responsável por preparar, salvar, conferir e restaurar alterações. A interface gráfica, o despacho entre abas e a homologação em partidas reais continuam pendentes. A [auditoria da fase 08](auditoria-global.md) registra a situação anterior. A CLI e as funções de prévia continuam sem gravar. A API de edição exige escolha explícita para habilitar gravação no Windows.

**Limite da confirmação.** Um resultado positivo confirma bytes e valores na memória naquele momento. O editor não grava o arquivo de partida. Para avaliar persistência em disco, use uma cópia descartável, salve pelo próprio jogo, reabra essa cópia e compare o recibo em uma sessão nova. O recibo não identifica univocamente um arquivo de partida e não contém endereços.

## Exemplo de uso no Windows

O exemplo usa o ID ilustrativo 77. Escolha um clube presente na partida de teste e mantenha o jogo pausado. A sessão padrão permite examinar e cancelar um plano sem solicitar acesso de escrita.

```python
from src.fm2008.windows import edit_game

with edit_game() as session:
    plan = session.prepare("clube", 77, facilities=18, youth=16)
    print(plan.identity, plan.changes)
    session.cancel(plan)
```

Para efetivar uma edição em uma cópia, confira novamente a identidade, os valores anteriores e os novos. A confirmação aplica exclusivamente o plano mostrado.

```python
from pathlib import Path
from src.fm2008.windows import edit_game

with edit_game(writable=True) as session:
    plan = session.prepare("clube", 77, facilities=18, youth=16)
    print(plan.build, plan.identity, plan.changes)
    if input("Digite SALVAR para aplicar na memória. ") == "SALVAR":
        result = session.save(plan)
        if result.ok:
            Path("recibo.json").write_text(result.receipt(), encoding="utf-8")
        else:
            print(result.confirmed, result.attempted, result.error)
    else:
        session.cancel(plan)
```

Após salvar e reabrir pelo jogo, confira em modo de leitura. Uma tupla vazia indica coincidência de todos os campos do recibo. Cada divergência informa o campo, o esperado e o observado, nessa ordem. Erros de identidade ou de build tornam a comparação inconclusiva. Não reutilize um recibo antigo após uma falha.

```python
from pathlib import Path
from src.fm2008.windows import edit_game

with edit_game() as session:
    print(session.verify(Path("recibo.json").read_text(encoding="utf-8")))
```

## Escopo da primeira integração

O segundo argumento de prepare é o ID da entidade da tabela. Os campos aceitam inteiros brutos, inclusive os montantes em libras. Booleanos, nomes desconhecidos, entradas fora dos limites e planos sem mudança são recusados. A relação exata de campos está em [panels.py](../src/fm2008/panels.py).

| Painel | ID e evidência original | Campos | Limites desta fase |
|---|---|---:|---|
| jogador | Player, RIDs 715–716 | 11 | Condição, ritmo, desgaste, três reputações, CA, PA, moral, valor e preço pedido. Usa a base esportiva do híbrido. |
| atributos | Player, 958–959 | 54 | Bytes de 1 a 100. A lacuna do bloco é preservada. |
| posicoes | Player, 844–845 | 25 | De 1 a 20. Mantém MAC e MAD em +48 e +49 sem a inversão A01. |
| comissao | Staff, 1315–1316 | 40 | Atributos técnicos de técnico, híbrido e humano. Os 15 escaláveis aceitam 1 a 100 e os demais 1 a 20. |
| clube | Club, 1053–1054 | 8 | Instalações, base, academia, status, três públicos e moral. Mantém a alteração solicitada em vez da releitura destrutiva A05. |
| equipe | Team de clube, 1053–1054 | 2 | Reputação e última posição. Esta última não é a posição atual da liga. |
| financas | Club, 1023–1024 | 5 | Caixa, orçamento e saldo de transferências, percentual e verba salarial. A folha usada fica protegida conforme A06. |
| nacao | Nation, 541 | 6 | Desenvolvimento, UE, importância, padrão, economia e reputação. Corrigido o aceite de FM-059. Ranking e pontos FIFA aparecem como rótulos sem campo confirmado. |
| classificacao | League, 326–327 | 7 | Exige slot físico a partir de zero, por exemplo `session.prepare("classificacao", 11, slot=0, points=-3)`. Exige equipe única vinculada à liga. Não reordena nem calcula pontos. |

Alguns limites são físicos. A validação não garante coerência esportiva. Confira o balanço da classificação e os valores relacionados antes de salvar. A lista exclui nomes, ponteiros, marcadores médicos, contratos, relações, filiações, estádios, clonagem e operações coletivas. As leituras e prévias existentes continuam disponíveis. Editar uma estrutura compartilhada pode repercutir em todas as referências a ela.

## Garantias e falhas

1. A sessão vincula um índice a uma build reconhecida e mantém um único plano pendente. A API resolve ID, tipo e vínculos pelos leitores de domínio. Um plano consumido, cancelado, copiado ou vindo de outra sessão é recusado.
2. A preparação guarda os blocos lidos e elimina campos sem alteração. A cada gravação o serviço recaptura a entidade, confere a base e compara os blocos com a imagem esperada, incluindo mudanças já confirmadas. Um campo alheio alterado durante a captura também pode interromper a operação.
3. No Windows, a conexão de edição verifica a instância, o nome fm.exe e a versão. O adaptador só aceita campos de 1, 2 ou 4 bytes contidos em uma região privada de dados já gravável. Não muda proteções. A saída do contexto invalida planos e fecha o identificador.
4. Para cada campo, exige o total exato de bytes gravados, relê o intervalo e volta a capturar a entidade. Confere o valor lógico e todos os intervalos observados. Isto substitui o descarte de retornos do original em A10. Não há atomicidade entre a última conferência e a escrita, nem bloqueio do jogo ou de outra sessão.
5. Em falha, interrompe a sequência. `confirmed` contém os campos verificados até então. `attempted` identifica a tentativa com resultado incerto, quando houve. A falha pode ter alterado parte do campo. Não há nova tentativa automática.
6. Na mesma sessão, `undo = session.restore_plan(result)` prepara a inversão do último prefixo confirmado. Examine `undo.changes` e use `session.save(undo)` ou `session.cancel(undo)`. Se qualquer intervalo divergir, inclusive após uma escrita curta com efeitos, a restauração é recusada. Descarte a cópia afetada e recupere a partida de referência nesse caso. Valores legados fora da escala podem ser restaurados exatamente.
7. A comparação por recibo resolve os endereços de novo. Confere build, painel, ID, nome, papel e vínculos identificadores do painel. A classificação exige a mesma equipe no mesmo slot. O recibo é apenas evidência de comparação, sem autoridade para executar mudanças.

## Validação

[Os testes](../tests/test_editing.py) percorrem 158 campos em 44497, 48774, 52395 e 52512. As 632 combinações exercitam cada campo isoladamente em memória sintética com releitura e restauração. O teste exaustivo usa os limites declarados pelo serviço. Um segundo teste fixa endereços e bytes de forma independente para amostras dos nove painéis, incluindo híbridos e humanos. Também há falhas de retorno, contagem curta, alteração vizinha, troca de tabela, mudança de cabeçalho, cancelamento e restauração parcial.

```sh
python -m unittest discover -s tests -p test_editing.py -v
python tools/validar.py
python -m tools.auditoria_global --original ../FMRTE2008
```

O teste do contexto de edição substitui a conexão e a transferência Win32 por uma partida artificial. Mesmo no CI do Windows ele não grava em fm.exe. Para homologar, registrar por build a versão do jogo, a identificação da cópia, o recibo, o resultado imediato e o resultado após reabertura. Repetir o teste de cancelamento, a restauração e a conferência de outra entidade não selecionada. O total de 632 não substitui os 236 cenários funcionais da fase 08.

## Fase 09.1 · Auditoria de FM-016

A matriz registra a implementação da API e a cobertura classifica o cenário como parcial. Ainda é preciso alterar duas abas, salvar uma e conferir ambas após reabrir a partida. O balanço atual tem 12 consultas, 36 prévias, 3 cenários parciais e 8 ausentes.

Uma recusa antes de chamar o gravador preserva a restauração anterior, sujeita a nova conferência dos dados. A primeira tentativa de escrita invalida esse histórico mesmo se o gravador falhar. Não há reversão automática.

O verificador recusa chaves JSON repetidas, tipos divergentes na identidade e valores impossíveis para a largura do campo. Aceita valores brutos legados representáveis para permitir a conferência de restaurações. O recibo serve para comparação e não autentica a origem dos dados.

Para cada campo e build, a suíte rejeita os dois valores imediatamente fora da faixa e exercita cada extremo que altera o valor inicial. Confere a chamada única ao gravador, a imagem completa da memória simulada após editar, o recibo e a restauração. Os limites declarados ainda exigem confronto com o jogo real.
