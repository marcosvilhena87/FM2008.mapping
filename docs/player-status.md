# Fase 03.8.3 · Lesões e suspensões individuais

FM-032 e FM-033 cobrem leitura e prévia local. Para simular as duas remoções,
substitua 12345 pelo ID de um jogador da partida aberta no Windows.

```powershell
py -3 -m src.fm2008 --player 12345 --remover-lesao --remover-suspensao
```

Cada opção funciona isoladamente e com `--resumido`. A ficha exibe o estado
capturado. A prévia informa o byte de origem e o resultado ou o motivo pelo
qual nenhuma mudança foi proposta. A execução termina sem gravar no processo.

## Evidência estática

FMRTE.exe de SHA-256 `e7ba25394eb1f69fc73814a4cbe198a45a5681670f7472a07d9ba9f2a0b3fb07`.
Para reproduzir, execute na raiz com o caminho da cópia original.

```powershell
$env:FMRTE_EXE = 'C:\FMRTE\FMRTE.exe'
py -3 -m tools.cil $env:FMRTE_EXE 397 422 423 424 425 717 718 719 720 747 749 754 755 756 758 1144 1145
py -3 -m unittest discover -s tests -p test_player_status.py -v
```

No RID 747, B é o ponteiro de 32 bits lido em jogador +48. Os deslocamentos
abaixo são decimais, em bytes relativos a B. Cada comparação é independente.

| Estado | Marcador de 32 bits | Byte | Leitura em 747 | Gravação em 749 |
| --- | --- | --- | --- | --- |
| Suspensão | +24 | +32 | IL_0031 | IL_0034 |
| Lesão | +12 | +20 | IL_0058 | IL_005C |

| Build | Marcador de suspensão | Marcador de lesão |
| --- | ---: | ---: |
| 8.0.0 (44497) | 22720460 | 22720400 |
| 8.0.1 (48774) | 22881020 | 22880960 |
| 8.0.2 v1 (52395) | 22976660 | 22976600 |
| 8.0.2 v2 (52512) | 22976660 | 22976600 |

Os RIDs 754–756 e 758 e o [índice de Player](indices/player.csv) fundamentam
a seleção por versão. O RID 717 e o 719 (`IsBaned` no original) tratam
qualquer byte diferente de zero como ativo. O valor 2, por exemplo, não
comprova dois dias nem dois jogos. Tipo, gravidade, prazo e motivo permanecem
indeterminados. A propensão a lesões (`InjuryProne`) pertence aos atributos
e fica intacta.

O RID 397 conecta os eventos. O RID 422 consulta suspensão em IL_00B4 e
lesão em IL_00E7. Mostra a caixa marcada quando ativa e a oculta quando
inativa. Os eventos 424 e 425 passam Checked aos setters 720 e 718.
Desmarcar zera um byte ativo. Marcar de novo não restaura o byte.
Para descartar a simulação, reutilize a captura inicial. Os comandos
coletivos 1144 e 1145 também chamam esses setters e salvam cada jogador.

O RID 423 chama 749, que relê B e compara os marcadores antes de salvar,
primeiro a suspensão e depois a lesão. Pode reenviar bytes inalterados,
descarta os retornos de saveByteValue e salva outros grupos da ficha.
Se B mudar entre carga e gravação, o novo bloco pode passar nos mesmos
testes. Esse risco decorre do fluxo estático e ainda requer teste em jogo.

## Proteções da reconstrução

- `shot.status` preserva a evidência inicial. Cada campo contém offset,
  marcador esperado, marcador observado e byte bruto. Zero representa
  inatividade. Um marcador divergente deixa apenas aquele byte desconhecido.
- Ponteiro zero deixa ambos indisponíveis. Erros de endereço e leitura
  incompleta interrompem a captura. No híbrido, +48 aponta para o sobrenome.
  Mesmo que a memória imite os marcadores, a leitura de estados fica
  desabilitada até que se comprove o endereço correto.
- `preview_status` mantém a captura imutável. `status_plan` compara uma nova
  captura resumida com a identidade, versão, bloco, marcadores e bytes de
  origem. Qualquer divergência invalida o plano. A releitura não é atômica.
  Cada diferença contém endereço, byte anterior e zero, na ordem do RID 749.

```python
shot = PlayerSnapshot.from_id(mem, index, player_id)
preview = shot.preview_status(injured=False)
assert preview.player.suspension == shot.player.suspension
changes = preview.status_plan(mem, index)
```

## Homologação pendente

Em cópia de partida de cada build, comparar a ficha com o original nos
quatro pares de estados conhecidos. Ao implementar persistência, remover
um por vez, recarregar e conferir o outro byte, a propensão e os demais
campos. Repetir para ambos ativos e verificar no jogo após avançar a data.
Investigar o híbrido separadamente. Os testes atuais usam memória simulada
e análise do executável, sem validação de efeitos na partida.
