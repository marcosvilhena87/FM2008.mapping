# Fase 14.6 — Piloto assistido MAC/MAD em 52395

Estado inicial dos cenários FM-005 e FM-016 na [matriz](fase14-5-1/homologacao.csv) — pendentes em partida. Os RIDs 844 e 845 do original divergem em MAC e MAD. A reconstrução usa o mesmo endereço na leitura e na escrita. No bloco de habilidades, MAC está em +48 e MAD em +49 (decimal). Os atalhos de posição também mexem em PosAtcMid, por isso o piloto usa o campo isolado.

## Execução no Windows

Use a revisão deste PR, Python 3.12 com Tk, uma instância do Football Manager 2008 e uma partida local que possa ser duplicada. Termine qualquer salvamento e feche a partida de origem. Execute na raiz do projeto e mantenha o terminal aberto até terminar as duas recargas.

~~~powershell
py -3 -m tools.mac_mad MAC
~~~

1. Escolha o arquivo .fm. Sem Tk, informe o caminho completo antes de MAC. A ferramenta cria Piloto-MAC-DATA-HORA.fm e o registro .jsonl ao lado da origem. Não sobrescreve arquivos existentes. Guarde uma cópia de segurança separada.
2. Carregue **a cópia indicada** no jogo. Pause, desative o salvamento automático e confira o nome antes de confirmar. O programa verifica arquivos e processo, mas não consegue provar qual partida está aberta. Não avance a data nem troque de partida durante o ciclo.
3. Pesquise por nome ou ID e escolha um jogador comum. Registre o ID, nome, data do jogo e tela de posições antes da edição. Confira a prévia. O alvo sobe um ponto ou passa de 20 para 19. O outro campo serve de controle. Um valor fora de 1 a 20 impede o teste. Para desistir, não confirme a alteração.
4. Depois da releitura, confira a ficha novamente. Salve pelo FM sobre a cópia indicada, feche o jogo e confirme no terminal. Reabra o FM, carregue a mesma cópia e pause. A verificação exige novo PID, mudança de hash do save e correspondência integral do bloco e recibo. Se o Windows reutilizar o PID, o piloto interrompe por precaução.
5. Confirme a restauração por novo plano e repita salvamento, fechamento, reabertura e recarga. O objetivo é restaurar os 80 bytes de habilidades do jogador. O FM pode reserializar outros dados e mudar o hash do arquivo.
6. Repita com **py -3 -m tools.mac_mad MAD** a partir da origem em outra cópia. Registre as mesmas telas. O controle visual pode exibir faixas em vez do valor bruto.

Em qualquer divergência ou interrupção, preserve o log e descarte a cópia de teste. Não repita uma escrita incerta nem salve sobre a origem. Não altere a sessão real para provocar conflitos.

## Evidências e critérios

- Arquivos reais disponíveis em quatro versões, duas distintas pelo SHA-256. A duplicação exclusiva e a igualdade byte a byte por hash foram exercitadas em ambas. Não se inferiu a versão privada pelo nome do arquivo.
- tests/test_mac_mad.py exercita cancelamento, conflito após prévia, perfil errado, identidade trocada, alteração em vizinho e dois ciclos de edição em memória sintética. A reabertura simulada reutiliza a memória do teste. Não demonstra persistência no disco.
- Em cada execução real, verificar no JSONL os eventos copia, inicial, cancelado, tentativa, retorno, releitura, salvo e recarga para as duas etapas, seguidos por ciclo_concluido. A janela +28 a +107 contém 25 posições e 55 bytes de atributos, inclusive o byte reservado. Cada transição deve mudar apenas o índice 20 ou 21. Os outros 79 bytes devem coincidir. Uma mudança legítima do jogo também interrompe a comparação e exige investigação.
- Antes de atualizar a matriz, revisar os dois logs e as observações em tela, sem publicar saves ou logs pessoais. Para FM-005 ainda comparar goleiro, zagueiro, lados e posição livre. Para FM-016 verificar seleção entre painéis e falhas parciais em simulação. Nenhum evento promove aprovação automática.

## Prévia isolada após recusa de tipo

Com a cópia já aberta e pausada, execute `py -3 -m tools.mac_mad MAC --verificar 8825510`. A sessão usa acesso somente leitura, prepara a alteração, cancela e compara os 80 bytes. Nenhum arquivo é criado. A etapa normal de gravação exige nova execução e nova cópia.

O índice da 52395 pode vincular uma base esportiva a uma identidade de comissão. A verificação global anterior exigia o tipo comum para todas as bases, inclusive as já vinculadas. A auditoria agora reconfirma slots, assinatura e identidade, protege o intervalo compartilhado e percorre a carreira técnica. A edição direta do híbrido continua bloqueada. Tipos desconhecidos, vínculo ausente e mudança de assinatura impedem o plano. A mensagem original sem slot não permite atribuir a falha da partida a uma entrada específica.
