# Validação

Execute `python3 tools/validar.py` com Python 3.9 ou posterior. A verificação estrutural cobre IDs, origem, estado e vínculos locais. Não mede paridade com o jogo.

Para FM-003, prepare dois jogadores homônimos, um clube e uma nação. Registre os resultados da referência para nome completo, ID individual e consulta sem resultado. Compare conjuntos de IDs, ordem e contagem. Repita após trocar de partida para detectar índices obsoletos.

Separe testes unitários com dados sintéticos, integração por versão e comparação manual com o editor. Vincule cada teste ao ID correspondente.
