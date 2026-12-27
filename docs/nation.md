# Fase 06 — Nation

O país contém a identidade e os seis indicadores nacionais. Cada seleção tem um ID próprio, uma categoria, um elenco e uma referência opcional a estádio. A reputação nacional está no país. A ficha não substitui esse valor pela reputação de uma equipe.

## Consultar uma partida

No Windows, com uma partida carregada, execute na raiz do repositório. Substitua os IDs ilustrativos pelos resultados das buscas. No segundo comando procure uma equipe com papel `nacao`.

```sh
py -3 -m src.fm2008 --buscar "Brasil" --tipo nacao
py -3 -m src.fm2008 --buscar "Brasil" --tipo equipe
py -3 -m src.fm2008 --nacao 11
py -3 -m src.fm2008 --selecao 503
```

A consulta por país não escolhe automaticamente a primeira equipe. A consulta por seleção destaca a equipe solicitada. Uma posição vazia ou repetida no elenco aparece no lugar de origem. As categorias são exibidas pelo código bruto. Os rótulos de categorias do painel de clubes não foram presumidos para seleções.

## Caminhos de leitura

| Ponto de entrada | Evidência no FMRTE 2008 | API |
|---|---|---|
| País | 506–515 percorrem o vetor nacional, com busca por prefixo ou ID | NationSnapshot.from_id |
| Seleção | 487–488 filtram equipes por 1004. 1161, 999 e 518 partem da equipe e seguem +56 até o país | NationSnapshot.from_team_id |
| Jogador | Base pessoal em jogador +236, país na base +80 | NationSnapshot.read com player.identity |
| Técnico, híbrido ou treinador humano | Base pessoal da comissão +80 | NationSnapshot.read com staff.identity |
| Clube | Clube +220, nomes por 975 e 1029 | NationSnapshot.read com club.club |
| Relação | 551 resolve o país via equipe. 553 distingue a seleção da equipe de clube | Passe o destino de tipo nacao ou equipe nacional a NationSnapshot.read |

A ligação pessoal representa a nacionalidade primária. Uma convocação não prova nacionalidade primária, e a nacionalidade não prova convocação. A leitura do elenco preserva essa distinção. Para carregar a ficha completa de um convocado, use a entidade do mesmo índice.

```python
from src.fm2008 import NationSnapshot, PlayerSnapshot

pais = NationSnapshot.from_team_id(mem, index, 503)
equipe = pais.selected
for vaga in equipe.roster:
    if vaga.player is not None:
        ficha = PlayerSnapshot.read(mem, index, vaga.player)
        print(ficha.player.identity.name)
if equipe.stadium:
    estadio = equipe.stadium.preview(seating=45000)
previa = pais.preview(reputation=8500, league_standard=18, economic_factor=15)
painel = pais.preview_panel(development=1, eu_member=0, importance=3)
```

Todos os exemplos de edição produzem cópias locais e independentes. A prévia do estádio usa a mesma classe de Club. Não existe propagação de uma cópia para outra equipe que compartilhe o estádio.

## Evidência e diferenças por versão

Fonte de referência [FMRTE.exe](https://github.com/marcosvilhena87/FMRTE2008/tree/cac57cad924126c40d4a7afdcc79fb1e4ffe22de) com SHA-256 `e7ba25394eb1f69fc73814a4cbe198a45a5681670f7472a07d9ba9f2a0b3fb07`. Os RIDs indicam linhas de MethodDef no executável. A análise usa o leitor estático de CIL do projeto. Os números da tabela são decimais.

| Versão | Build | RID de Team | Marcador da lista nacional | Tipo do descritor | Tipo da seleção |
|---|---:|---:|---:|---:|---:|
| 8.0.0 | 44497 | 993 | 22399928 | 22400792 | 22606716 |
| 8.0.1 | 48774 | 994 | 22558248 | 22559112 | 22767268 |
| 8.0.2 v1 | 52395 | 992 | 22638984 | 22639848 | 22848852 |
| 8.0.2 v2 | 52512 | 991 | 22638984 | 22639848 | 22848868 |

O despacho 505 e os quatro inicializadores 991–994 chamam 504. O nome do método menciona 8.0.2 v2, mas os deslocamentos nacionais são comuns às quatro versões. As duas revisões 8.0.2 compartilham o descritor e diferem em 16 no tipo da seleção. O carregador usa a versão e a build identificadas pelo jogo.

### Mapa de campos

Deslocamentos em bytes a partir do país. Os campos de múltiplos bytes seguem a ordem little-endian. Os RIDs 540 e 541 leem e salvam os seis indicadores nas mesmas posições e larguras. A identidade e os vetores ficam fora do salvamento 541.

| Offset | Campo | Tipo e tratamento |
|---:|---|---|
| +20 | ID | 32 bits, exposto sem sinal como no índice |
| +40 | Nome | Referência de 32 bits, depois ponteiro em +8 e texto UTF-16LE |
| +104 | Seleções | Ponteiro para vetor de ponteiros de 4 bytes |
| +108 | Quantidade de seleções | Byte sem sinal |
| +244 | development | Byte. 1 desenvolvido, 2 em desenvolvimento, 3 terceiro mundo, conforme XML 0025–0027 |
| +245 | eu_member | Byte. 1 fora da UE, 2 membro, conforme XML 0028–0029 |
| +246 | importance | Byte. Códigos 1 a 4, conforme XML 0030–0033 |
| +247 | league_standard | Byte sem sinal |
| +249 | economic_factor | Byte sem sinal |
| +268 | reputation | Int16 com sinal |

Os limites de 0 a 255 e de −32768 a 32767 são os limites físicos dos campos numéricos. Os RIDs 1157 e 1161 não demonstram uma escala esportiva mais estreita. A consulta FIFA usa +248 como filtro de participação na build 52395. O painel de indicadores mantém esse byte fora da edição. Nenhum campo de grupo, pontos ou classificação FIFA foi inferido a partir de textos do idioma.

Na seleção, +0 contém o tipo, +20 o ID, +56 o proprietário, +60 a categoria e +84 a ligação de liga no índice. O +108 da **seleção** é o ponteiro do estádio. O +108 do **país** é uma contagem. Os RIDs 1075–1076 usam nome em +36, capacidade, assentos, uso e expansão em +56/+60/+64/+68, comprimento em +78 e largura em +80. Consulte também [Club e Team](club.md).

O RID 519 percorre o vetor nacional pela contagem de um byte. O RID 1078 lê o elenco em seleção +180 e o total em +184, aceitando a carga de jogadores abaixo de 200. O RID 787 testa a assinatura de jogador comum. A implementação preserva as posições originais e mostra separadamente os casos sem jogador resolvido.

### Painel e divergências

| Registro | Comportamento do original | Decisão na reconstrução |
|---|---|---|
| EXT-NATION-01 | O controle txtNationID recebe o nome em 1161. O painel é aberto a partir da equipe. | Exibe nome e ID do país, além do ID da seleção. Os dois espaços de IDs são consultados separadamente. |
| EXT-NATION-02 | O seletor 514 retorna a primeira correspondência numérica. A busca auxiliar 487–488 filtra resultados de equipes. | A busca por ID exige resultado único. O filtro explícito de país também permite consultar países sem seleção. |
| EXT-NATION-03 | 1159 carrega as chaves 0032 e 0033 com o mesmo texto em português. O inglês as distingue. | Conserva o rótulo português e exibe o código. 1161 subtrai um e 1162 soma um. panel_indices e preview_panel reproduzem a conversão, inclusive índice −1 para código zero. |
| EXT-NATION-04 | 519 cria o estádio da seleção aberta se o ponteiro existir. 1161 oculta o grupo quando ausente e não o reexibe explicitamente nesse método. | Resolve o estádio por equipe em toda leitura. Sem ponteiro, retorna None. O possível efeito visual de reutilizar o painel não foi testado no Windows. |
| EXT-NATION-05 | 519 percorre as equipes internas e mantém a equipe de entrada separada. | Lista em ordem interna, depois as equipes adicionais do índice com slot interno None. Rejeita vetor inconsistente, duplicatas e vínculos incompatíveis. A equipe de entrada permanece em selected. |
| EXT-NATION-06 | 1078 não carrega jogadores quando o total alcança 200. | Avisa por posição vazia, duplicada ou sem jogador comum único. Contagem excessiva gera LoadError. Não altera jogadores nem aplica operações de clube à seleção. |
| EXT-NATION-07 | O RID 169 pode fornecer a posição do vetor nacional via 515. A abertura 1161 usa o vetor de equipes. | A resolução usa ponteiros e o tipo da entidade. Não presume equivalência entre posições das duas listas. A lista nacional é opcional. A ausência dela reduz a cobertura aos países descobertos pelos vínculos. |
| EXT-NATION-08 | 520 chama 541 e, havendo estádio, 1076. Os retornos individuais de escrita em 541 são descartados. | A API separa as prévias e valida os tipos. Conserva códigos desconhecidos na leitura e nos campos não alterados. Não escreve no processo nem simula confirmação de persistência. |

O leitor confere a posição no vetor nacional quando disponível, a versão da seleção, o proprietário, as identidades e os cabeçalhos. A releitura dos bytes detecta mudanças durante a captura, sem garantia de atomicidade. Em caso de alteração, refaça a pesquisa.

## Validação

```sh
FMRTE_EXE=/caminho/FMRTE.exe python3 -m unittest discover -s tests -p test_nation.py -v
FMRTE_EXE=/caminho/FMRTE.exe python3 -m unittest discover -s tests
python3 tools/validar.py
```

NationEvidence compara o despacho, os marcadores, os acessores e as chamadas de painel com o executável. Sem FMRTE_EXE os testes de CIL são omitidos. Os testes sintéticos incluem ID compartilhado entre jogador e país, seleções em ordem diferente da lista global, estádio compartilhado com clube, ausência de estádio, vínculos de comissão, relações, alteração concorrente e 60 combinações do painel.

A homologação no jogo permanece pendente. Em cada build, compare dois países e duas categorias do mesmo país, alterne seleções com e sem estádio e verifique a nacionalidade de um convocado e de um técnico. Em uma partida descartável, compare a prévia com a releitura após mudar um campo por vez no editor original. Registre as diferenças seguindo o [método](metodo.md).

## Auditoria 06.1 do PR #5

A revisão de 281bc7f reproduziu quatro inconsistências. A suíte de regressão cobre as correções abaixo.

| Caso | Comportamento consolidado |
|---|---|
| Convocado com nome antigo no índice | A captura confere os ponteiros e os textos de prenome, sobrenome e apelido com o mesmo leitor de Player e Staff. Confere também o nome longo e curto na abertura por clube. A verificação final inclui alterações de texto durante a leitura. |
| País sem lista nacional nem seleção | A consulta direta revalida o primeiro vínculo de origem do índice, seja com jogador, comissão ou clube. Se esse vínculo mudou, refaça a pesquisa. A nacionalidade primária pode ser diferente da seleção que convocou o atleta. |
| Mesmo ponteiro nacional em duas posições | O índice mantém a primeira posição, como o RID 515. Uma troca nessa posição invalida a captura. |
| EXT-NATION-09 — mesmo ID em uma equipe de clube e uma seleção | O RID 984 retorna o primeiro resultado antes do filtro de 487. A consulta por seleção filtra as equipes nacionais antes de exigir resultado único. Duas seleções com o mesmo ID continuam ambíguas. A busca genérica mantém todos os resultados. |

Para repetir o teste de compatibilidade, disponibilize a revisão 92ddf87 em ../base061 e defina FMRTE_EXE com o caminho absoluto do executável de referência. Execute `PYTHONPATH="$PWD" python3 -m unittest discover -s ../base061/tests` na raiz da versão candidata. A suíte antiga importa o pacote da candidata. O teste automatizado não substitui a conferência com partidas reais.


## Histórico FIFA da simulação (52395)

Na raiz do projeto, use o ID do país ou o da equipe nacional.
Os comandos consultam a memória em leitura, sem abrir Rankings Mundiais.

```powershell
py -3 -m src.fm2008 --nacao 1651 --historico-fifa
py -3 -m src.fm2008 --selecao $idSelecao --historico-fifa
```

Defina $idSelecao com o ID da equipe antes do segundo comando.
A consulta global --ranking-fifa continua dependente do painel.
Os demais comandos preservam seu comportamento.

A API pública NationFifaSnapshot.from_id(source, index, nation_id) aceita
o ID nacional. from_team_id(source, index, team_id) também verifica a
equipe e seu vínculo. Ambas retornam None para um país filtrado, ou
levantam LoadError em caso de estrutura inválida, mudança observada ou
build sem suporte. O último slot permanece fora do índice validado.
Os filtros +200 e +248 exigem valores diferentes de zero. A posição
fica em +376 e os pontos em +378. Pontuação zero é válida.

Por padrão history é None e só a última posição é consultada quando
existe. Com full_history=True, history contém uma tupla do registro
mais antigo ao mais recente, vazia se não houver entradas. previous_rank
e variation são None quando falta a posição anterior. Variação positiva
indica subida. O histórico contém posições, sem datas ou pontos históricos.

O descritor LOOP_ARRAY em +380 usa ponteiro +384, tamanho +388 e início
+392. O índice físico é (início + índice lógico) módulo 24. A releitura
verifica os campos acessados, sem garantia de atomicidade.

Em 05/03/2007 na build 52395 a sonda dab4ad4 encontrou duas entradas
por país. A mais recente coincidiu com 05/02 nos 208 casos, e o painel
coincidiu em posição, pontos e variação. A volta completa do vetor ainda aguarda validação em jogo.

Na execução Windows de b65b7c2 com --nacao 1651 --historico-fifa,
o Brasil retornou posição 1, 1648 pontos, variação zero e histórico
[1, 1]. A saída não informa a data. A primeira posição é compatível com
a referência brasileira de janeiro, sem atribuição automática de mês.
O índice registrou nove entradas de jogador não mapeadas. As equipes
1651 e 1394633609 exibiram 26 nomes cada.

Na execução Windows de 50e98b6 (52395), --selecao 1394633609 --historico-fifa
marcou apenas a equipe tipo 18 como selecionada (26 vagas) e resolveu
Brasil 1651, reputação 9550. Posição 1, 1648 pontos, variação zero e
histórico [1, 1] coincidiram com a consulta direta. Os IDs distintos
permitem verificar o vínculo sem a coincidência de IDs da equipe principal.
As nove entradas de jogador não mapeadas permanecem pendentes.
Nenhuma gravação foi habilitada.
