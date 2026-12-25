# Investigação e preservação

1. Fixe a revisão do editor, versão do jogo, idioma e identificação da partida de teste. Use uma cópia descartável e mantenha o original intacto.
2. Localize o controle e registre a chave. Use interface para rótulos isolados e estatica para ações sustentadas por métodos do binário. Use original para comportamentos observados e extensao para propostas próprias, com IDs EXT separados.
3. Repita o cenário com uma única variável alterada. Registre entradas, saída, mensagens, valores ausentes e efeitos colaterais. Compare outra entidade e repita após recarregar a partida.
4. Para cada campo candidato registre versão, tipo, unidade, conversão e evidência contrária. Descarte hipóteses que falhem na segunda amostra. Não extrapole entre versões.
5. Compare o resultado da reconstrução com o editor de referência nas mesmas condições. Registre divergências por versão. Preserve o comportamento padrão e mantenha extensões opcionais.

## Registro por cenário

Crie docs/evidencias/ID-versao.md com revisão, ambiente, pré-condições, passos, resultado original, resultado obtido, diferenças e conclusão. Use dados sintéticos nos testes. Não publique partidas ou arquivos de memória.

Na matriz, avance de pendente para observado após documentar a reprodução. Use implementado ao vincular código e teste. Reserve homologado para comparação aprovada e repetida na versão indicada no registro. Em regressões, reabra o item e conserve o histórico.

Uma implementação derivada do binário pode passar de pendente a implementado com origem estatica, código e testes vinculados. A homologação ainda requer evidência no jogo.
