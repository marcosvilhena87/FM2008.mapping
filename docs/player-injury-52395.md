# Fase 14.5.8 — PLAYER_INJURY

## Escopo e reprodução

Amostra PE32 do FM 8.0.2 v1, build privada 52395, base 0x00400000.
SHA-256 `157f484be2ead4ab27006d1002c2c666a7228197b88b14c8d026e76f31b1d62d`.
`py -3 -m tools.injury_rtti "C:\caminho\fm.exe"` confere o hash e lê RTTI
sem executar a imagem. As tabelas e os endereços abaixo pertencem a essa imagem.
As builds 44497, 48774 e 52512 conservam seus leitores existentes. A nova
API rejeita essas três antes da leitura. Faltam imagens e amostras equivalentes.

## Ciclo de vida

O localizador completo MSVC em vftable−4 aponta para PLAYER_INJURY nas
duas vistas. A hierarquia inclui STREAMABLE, WRITEABLE e READABLE.
0x5297C0 constrói a instância vazia com referências nulas, +20 igual a
0xFF e +23/+24 zerados. 0xC897C0 cria a instância com dados de entrada.
0x5298BE passa 0x68 ao alocador de objetos. O último SI_SHORT_DATE termina
em +103. 0x529830 corrige this em −4 e segue para 0x529840. Esse destrutor
chama 0xC89340 e condicionalmente devolve o objeto ao alocador via 0xF56250.
O encadeamento não autoriza remover entradas diretamente.

0xC893B0 e 0xC89480 leem e escrevem a referência ao tipo, SHORT_FIXTURE,
a data, os dois prazos, +21 a +24 e uma referência adicional. A leitura
de +12 depende da versão do fluxo em 0xC8944B. O campo +20 não aparece
nessa sequência. 0xC89610 resolve +8 e +12 por rotinas distintas.

## Layout em bytes

I é a base completa. O vetor da lista de lesões em [B+48]+16 contém
ponteiros de quatro bytes. Sua contagem fica em [B+48]+20. B é a base
esportiva. Person fica em B+236 para jogadores comuns e B+292 para
[híbridos vinculados](player-hybrid-52395.md). A associação decorre da
lista do jogador. A referência I+12 não foi assumida como proprietário.

| Offset em I | Leitura | Evidência |
| --- | --- | --- |
| 0 e 4 | 0x129ACC4 e 0x129ACB8 | Vistas primária e secundária, sempre verificadas juntas |
| 8 | INJURY* | Tipo de catálogo, independente do episódio |
| 12 | Referência opcional | API compara com Player e Person sem seguir referência desconhecida |
| 16 e 18 | Dois Int16 | Primeiro prazo e duração em dias |
| 20 a 24 | Cinco bytes | +23 seleciona um ramo de cálculo, demais significados pendentes |
| 25 a 27 | Não interpretados | Sem atribuição |
| 28 a 95 | SHORT_FIXTURE | Vistas 0x129ACAC e 0x129ACA0, inclui outra data em I+36 |
| 96 a 103 | SI_SHORT_DATE | 0x154E4C0, dia ordinal zero em +100 e ano em +102 |

O construtor de INJURY em 0xC29390 instala cinco tabelas em +0 até +16.
O método 0x1096C90 retorna a chave +20. 0xC8964B usa o índice +24.
Os dois STRING em +28 e +44 são lidos como textos candidatos. Confirmar
a ordem e o idioma na interface. Nenhum texto é inventado quando ausente.

## Datas, gravidade e opções de atendimento

0xC89937 calcula a diferença de datas armazenada em +18. A primeira data
pode ser ajustada durante a construção. 0xC89977 copia a data de referência
para +96. 0xC89790 e 0xC89760 somam respectivamente +16 e +18 à data via
0xF49020. A API informa marcos de calendário. O fim é uma projeção. Dias
restantes negativos sinalizam data passada. A disponibilidade para partida
ou treino depende de regras ainda não comprovadas.

Nesse construtor +16 deriva da duração multiplicada pelo byte assinado
INJURY+73 e por 0,01. Se a diferença exceder 30 dias, +16 recebe +18−30.
O leitor usa os prazos armazenados. 0xC89730 testa duração >= 30 e
0xC89AE0 compara a distância ao primeiro marco com três dias. 0x6616FF
e 0x661709 usam os dois predicados separadamente. São critérios observados,
sem classificação clínica ou autorização de atividade atribuída.

0xD07120 consulta I+23 em um dos caminhos. 0x658D03 a 0x658D47 pedem
quatro previsões com códigos 2, 1, 4, 8. Os pares brutos em type_ranges
estão em ordem de memória. Cada par contém base e acréscimo, antes de
ajustes como os fatores 0,7 e 1,3 em 0xD07249 e 0xD07263.

| Ramo | Base em INJURY | Acréscimo |
| --- | ---: | ---: |
| Padrão, inclusive 1 | +76 | +78 |
| 2 | +80 | +82 |
| 4 | +84 | +86 |
| 8 | +88 | +90 |

Não há correspondência comprovada entre esses códigos e nomes de tratamentos.
Para identificar cada um, confrontar as previsões e a decisão exibida no jogo
antes e depois da escolha. Para restrições, comparar permissão de treino e
escalação em datas próximas aos dois marcos, separando suspensões concomitantes.

## API e comparação dinâmica

```python
from src.fm2008.injury import PlayerInjurySnapshot
snapshot = PlayerInjurySnapshot.from_id(mem, index, 120517)
for injury in snapshot.injuries:
    print(injury.labels, injury.start, injury.first_date, injury.projected_end)
```

A captura é imutável, verifica limites, assinatura dupla, tipos, sobreposição
e releitura dos blocos. Uma falha estrutural rejeita a ficha inteira. Uma
lista válida vazia retorna tupla vazia. Não há escrita ou chamada nativa.

O reteste do operador em 05/03/2007 confirmou pela CLI uma lesão e uma
suspensão para 120517. A coleta anterior verificou tipos e contagens de
377 lesões, sem armazenar os detalhes de cada objeto. No mesmo save pausado:

```powershell
py -3 -m tools.injury_probe --all --save lesoes_2007-03-05.json
```

O arquivo é criado sem sobrescrever. O console limita a saída a cinco
erros e dois exemplos. O relatório completo guarda todas as fichas positivas
e os erros. Para casos individuais usar `--ids 352 838 120517 736495 20`.
A referência inclui 7.226 jogadores, 6.796 pares 0/0 incluindo híbridos,
374 pares 1/0, 53 pares 0/1 e três pares 1/1. baseline_totals_match compara
totais e integridade. example_mismatches compara os oito exemplos disponíveis.
Nenhum dos testes comprova equivalência individual dos 377 episódios.
Faltam os dados detalhados da execução no Windows e os controles visuais.
