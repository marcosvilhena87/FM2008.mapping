# Validação

Execute `python3 tools/validar.py` com Python 3.9 ou posterior. A verificação estrutural cobre IDs, origem, estado e vínculos locais. Não mede paridade com o jogo.

Para FM-003, prepare dois jogadores homônimos, um clube e uma nação. Registre os resultados da referência para nome completo, ID individual e consulta sem resultado. Compare conjuntos de IDs, ordem e contagem. Repita após trocar de partida para detectar índices obsoletos.

Separe testes unitários com dados sintéticos, integração por versão e comparação manual com o editor. Vincule cada teste ao ID correspondente.

## Reproduzir a auditoria estática da Fase 00.2

Use uma cópia da [revisão de referência](https://github.com/marcosvilhena87/FMRTE2008/tree/cac57cad924126c40d4a7afdcc79fb1e4ffe22de) em local/FMRTE2008. O extrator confere os identificadores Git do executável, dos dois XML de idioma e de config.xml. Para a barra compara apenas nomes de arquivos. A contagem de registros em validar.py corresponde a esta revisão.

```sh
python3 -m pip install dnfile==0.18.0 dncil==1.0.2
python3 tools/inventario.py local/FMRTE2008 local/indices
diff -ru docs/indices local/indices
python3 tools/validar.py
```

A extração lê metadados e instruções sem iniciar o aplicativo. O validador da matriz usa somente a biblioteca padrão. Ele confere os índices, os vínculos e os estados. Não valida a semântica dos manipuladores.

Execute `python3 -m unittest discover -s tests` para testar a rejeição de referências ausentes, duplicação de IDs e promoção prematura de estado em cópias temporárias.

## Carregamento

[Guia e critérios por build](../docs/carregamento.md). Os testes de integração nativa são executados somente no Windows.

## Pesquisa

[Consulta e API](../docs/pesquisa.md). test_search.py percorre a carga, decodificação, indexação e consulta sobre dados sintéticos nas quatro builds. Inclui homônimos, perfis híbridos, dados parciais, troca de captura e CLI.

## Player

[Guia da classe e perfis](../docs/player.md). test_player.py compara os campos com o mapa extraído de FMRTE.exe e exercita jogador e jogador-técnico nas quatro builds. A reprodução do inventário também gera player.csv. A suíte não exige o binário original.

## PlayerInfo

[Conversores e mapa de leitura](../docs/player-info.md). test_player_info.py verifica cada campo a partir de player.csv nos perfis comum e híbrido e testa o calendário das quatro builds.

## PlayerAttributes

[Mapa e conversões](../docs/player-attributes.md). O extrator gera atributos.csv a partir do executável. test_player_attributes.py usa esse índice para conferir os 54 atributos. As alterações simuladas são restritas a cópias locais.

## Positions

[Posições e atalhos](../docs/positions.md). O extrator gera posicoes.csv com colunas distintas para leitura e gravação. test_positions.py confere os 25 campos, a divergência entre MAC e MAD e os 15 botões sem gravar em partidas.
