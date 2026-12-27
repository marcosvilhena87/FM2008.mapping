# Fase 03.8.4 · Jogador e técnico simultaneamente

FM-047 usa uma só entidade da lista de pessoas. A consulta por ID reúne
jogadores e membros da comissão com papel jogador-tecnico. Se houver
mais de um candidato, a consulta falha. Não se combinam registros por nome
ou ID coincidente.

## Uso

Substitua 14 pelo ID do híbrido na partida aberta no Windows.

```powershell
py -3 -m src.fm2008 --player 14
py -3 -m src.fm2008 --player 14 --atributo-tecnico CoachTechnical 18
py -3 -m src.fm2008 --player 14 --escala 100 --atributo-tecnico CoachTechnical 90
```

A ficha mostra primeiro o jogador. A seção de carreira técnica tem CA, PA,
três reputações e até 40 atributos. As duas últimas linhas de comando
simulam o mesmo byte 90. Nenhuma opção grava na partida.

```python
from src.fm2008 import PlayerSnapshot

shot = PlayerSnapshot.from_id(mem, index, player_id)
if shot.coach and shot.coach.attributes:
    print(shot.player.info.ca, shot.coach.ca)
    preview = shot.preview_coach({"CoachTechnical": 18, "CoachTechnique": 12})
    assert preview.player is shot.player
    assert preview.coach.attributes["CoachTechnical"] == 90
```

## Identidade e bases de leitura

P é o ponteiro do slot de Persons. O RID 1177 classifica Staff como 0,
PlayerStaff como 1 e Gamer como 2. Os RIDs 110 e 116 organizam a navegação.
O RID 1124 cria Coach a partir desse slot e usa Coach.pointer ao criar
Player. A capacidade que ele modifica em objeto temporário é a esportiva.

| Build | Marcador em P | Ponteiro esportivo | Ponteiro técnico |
| --- | ---: | ---: | ---: |
| 8.0.0 · 44497 | 22721572 | P−92 | P−16 |
| 8.0.1 · 48774 | 22882132 | P−88 | P−16 |
| 8.0.2 v1 · 52395 | 22977756 | P−88 | P−16 |
| 8.0.2 v2 · 52512 | 22977772 | P−88 | P−16 |

Os ponteiros têm 32 bits. No RID 1232 o tipo 1 subtrai 16 diretamente
em IL_0029–002C. O auxiliar 1179 usa P−8 no ramo do técnico comum.
O tipo 2 possui outro layout. Para o jogador híbrido, P−292 é uma origem
de cálculo esportiva. Aplicá-la a todos os campos deslocaria a identidade.

> A tabela registra o layout original do editor. Para o híbrido vinculado
> na [build 52395](player-hybrid-52395.md), a leitura técnica usa P−52,
> P−50, P−48, P−46 e P−44 para reputações local, atual, mundial, CA e PA.
> A ordem local/atual ainda requer uma amostra com valores distintos.

| Campo Int16 relativo a P | Jogador, RIDs 715/716 | Comissão, RID 1232 |
| --- | ---: | ---: |
| Reputação local | −278 | −44 |
| Reputação atual | −276 | −42 |
| Reputação mundial | −274 | −40 |
| CA | −272 | −38 |
| PA | −270 | −36 |

Há uma única identidade com ID +20, nomes +44/+48/+52, nascimento +72/+74,
nação +80, contrato +160, personalidade +204 e relações +208. Os símbolos
PlayerCoachAnoNasc e PlayerCoachDiaNasc em −278 do [índice](indices/player.csv)
coincidem com a reputação local. A leitura segue os acessos efetivos do
[PlayerInfo](player-info.md). O conflito do sobrenome com o bloco de
[lesões e suspensões](player-status.md) permanece sem endereço substituto
comprovado. A identidade do híbrido também exige cautela na gravação
pelo RID 749, conforme A03 na [auditoria](auditoria.md).

## Atributos e limites do salvamento

O RID 205 vincula 40 propriedades. Os RIDs 1315 e 1316 percorrem os
mesmos campos do bloco técnico T, de T+28 a T+67. Os acessores 1234–1313
definem duas conversões. Na escala 20, a leitura convertida usa divisão
inteira por cinco e o setter multiplica por cinco. Na escala 100 o fator é
um. Os campos diretos mantêm o byte em ambas as escalas. A prévia limita
os 25 campos diretos a 1–20 (RID 210) e os 15 convertidos a 1–20 ou 1–100 (RID 189).
Preserva os bytes sem edição, inclusive restos de divisão e valores zero.

| Propriedade | Deslocamento em T | Conversão | Getter / setter |
| --- | ---: | --- | --- |
| CoachAttackTrend | +28 | Direta | 1234 / 1235 |
| CoachBusiness | +29 | Direta | 1236 / 1237 |
| CoachTechnique | +30 | Direta | 1238 / 1239 |
| CoachDirectness | +31 | Direta | 1240 / 1241 |
| CoachDiscipline | +32 | Direta | 1242 / 1243 |
| CoachFreeRoles | +33 | Direta | 1244 / 1245 |
| CoachInterference | +34 | Direta | 1246 / 1247 |
| CoachMarking | +35 | Direta | 1248 / 1249 |
| CoachOffside | +36 | Direta | 1250 / 1251 |
| CoachPatience | +37 | Direta | 1252 / 1253 |
| CoachPressing | +38 | Direta | 1254 / 1255 |
| CoachResources | +39 | Direta | 1256 / 1257 |
| CoachYoungsters | +40 | Direta | 1258 / 1259 |
| CoachDetermination | +41 | Escala | 1260 / 1261 |
| CoachBuyingPlayer | +42 | Direta | 1262 / 1263 |
| CoachMindGames | +43 | Direta | 1264 / 1265 |
| CoachSittingBack | +44 | Direta | 1266 / 1267 |
| CoachPlaymaker | +45 | Direta | 1268 / 1269 |
| CoachUseOfSubs | +46 | Direta | 1270 / 1271 |
| CoachDepth | +47 | Direta | 1272 / 1273 |
| CoachFlamboyancy | +48 | Direta | 1274 / 1275 |
| CoachFlexibility | +49 | Direta | 1276 / 1277 |
| CoachTrainHard | +50 | Direta | 1278 / 1279 |
| CoachRotation | +51 | Direta | 1280 / 1281 |
| CoachTempo | +52 | Direta | 1282 / 1283 |
| CoachWidth | +53 | Direta | 1284 / 1285 |
| CoachOutfield | +54 | Escala | 1286 / 1287 |
| CoachGoalkeepers | +55 | Escala | 1288 / 1289 |
| CoachJudgingCA | +56 | Escala | 1290 / 1291 |
| CoachJudgingPA | +57 | Escala | 1292 / 1293 |
| CoachManHandle | +58 | Escala | 1294 / 1295 |
| CoachMotivating | +59 | Escala | 1296 / 1297 |
| CoachPhysio | +60 | Escala | 1298 / 1299 |
| CoachTactics | +61 | Escala | 1300 / 1301 |
| CoachAttacking | +62 | Escala | 1302 / 1303 |
| CoachDefending | +63 | Escala | 1304 / 1305 |
| CoachFitness | +64 | Escala | 1306 / 1307 |
| CoachMental | +65 | Escala | 1308 / 1309 |
| CoachTechnical | +66 | Escala | 1310 / 1311 |
| CoachTactical | +67 | Escala | 1312 / 1313 |

CoachTechnique e CoachTechnical são independentes. CoachJudgingCA e
CoachJudgingPA medem avaliação de capacidade e potencial. São distintos
dos dois pares de CA e PA da pessoa.

O RID 206 chama 1233. Este chama 1316 quando há atributos e também
processa personalidade, contrato e identidade. O switch em IL_0131
envia o tipo 1 ao retorno em IL_02C4, omitindo os cinco Int16 técnicos.
A09 foi corrigida quanto aos destinos dos saltos. A captura trata esses
campos como leitura. A prévia de atributos é local. A rotina original
pode gravar campos além daquele editado.

## Verificação

A captura detalhada relê os intervalos observados. Um ponteiro técnico
nulo preserva CA, PA e reputações. Um endereço inválido ou bloco de dados
sobreposto à estrutura pessoal/esportiva, habilidades ou personalidade
interrompe a captura. O modo resumido omite a carreira técnica. A releitura
detecta mudanças durante a operação, sem garantir atomicidade.

```powershell
$env:FMRTE_EXE = 'C:\FMRTE\FMRTE.exe'
py -3 -m unittest discover -s tests -p test_hybrid.py -v
py -3 -m tools.cil $env:FMRTE_EXE 189 205 206 715 716 784 1124 1177 1179 1232 1233 1315 1316
```

Os testes comparam a interface, offsets das quatro builds, acessores e
leitura/gravação no CIL. A memória simulada separa as capacidades e usa
valores distintos em todos os atributos. Para homologar em jogo, conferir
a mesma pessoa nas duas telas do editor por build, inclusive PA negativa,
e comparar os blocos depois de editar um campo em cópia da partida.
A [fase 04](staff.md) integra FM-044 a FM-046 para a comissão e seus perfis.
