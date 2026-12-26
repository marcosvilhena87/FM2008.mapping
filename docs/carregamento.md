# Carregamento do FM 2008

A implementação de FM-001, FM-002 e FM-015 usa Python 3.9+ e a biblioteca padrão do Windows. A interface é de linha de comando. O resultado contém vetores de endereços e índices, sem decodificar fichas de jogadores. O programa não escreve na partida.

## Uso

1. No Windows, abra uma única instância do FM 2008. Carregue uma partida, pause o jogo e mantenha a janela disponível.
2. Na raiz do projeto, execute `py -3 -m src.fm2008`.
3. Confira os quatro passos, o perfil e os tamanhos das listas. Os totais contam posições, inclusive nulas. A contagem da comissão inclui perfis híbridos e o treinador humano segundo o filtro original.

A busca inicial pode levar algum tempo antes do primeiro passo. Em caso de erro, a execução termina com código diferente de zero. Se houver mais de uma instância, mantenha apenas uma. Se uma lista mudar ou estiver ausente, espere a partida estabilizar e repita. Guarde a versão e a mensagem se a falha persistir.

Na API Python, `from src.fm2008.windows import load_game` e `snapshot = load_game()` produzem uma captura imutável. O identificador de processo aberto é fechado inclusive em falhas. Para nova leitura, refaça a carga. Endereços são específicos de uma sessão e podem ficar obsoletos. Não há cache global da partida.

## Correspondência com o original

A numeração abaixo segue [MethodDef da revisão cac57ca](indices/metodos.csv).

| Etapa | RIDs | Reconstrução |
| --- | --- | --- |
| Descoberta | 584–585 | Prefixo do título da janela, versão de arquivo e componente privado numérico |
| Perfis | 960, 293, 758, 996, 1170–1175 | Seleção pelo par versão e build, com tabelas em [loader.py](../src/fm2008/loader.py) |
| Contratos | 365–366 | As quatro rotas compartilham o mapa de campos. O vínculo na pessoa fica separado dos campos contratuais. |
| Jogadores | 587, 757–758, 780 | Cabeçalho direto com vetor e quantidade de entradas |
| Equipes, ligas, pessoas | 586, 590–591, 607–609, 614, 1345 | Uma passagem pelas regiões legíveis no intervalo original, com três marcadores. O campo seguinte ao marcador aponta para um descritor. Conferir seu tipo antes de ler o cabeçalho. |
| Estruturas | 292, 995, 1174 | Depois do tipo vêm endereço do vetor e quantidade. Cada entrada ocupa quatro bytes em ordem little-endian. |
| Comissão técnica | 1176 | Filtrar os três tipos de pessoa e manter o índice do vetor original. O laço termina antes da última entrada. Não há prova de que ela seja sempre sentinela. |
| Progresso | 583, 611 | Quatro grupos. A quarta notificação exige que os cabeçalhos continuem iguais. |

| FileVersion | FilePrivatePart | Perfil |
| --- | ---: | --- |
| 8.0 ou 8.0.0 | 44497 | v8_0_0 |
| 8.0.1 | 48774 | v8_0_1 |
| 8.0.2 | 52395 | v8_0_2v1 |
| 8.0.2 | 52512 | v8_0_2v2 |

As duas versões 8.0.2 compartilham os quatro localizadores. Os três identificadores para classificação da comissão diferem. O adaptador consulta FileVersion e usa o componente numérico fixo quando a tradução está ausente.

## Diferenças deliberadas e limites

- O original pode assumir um perfil após aviso. Aqui uma combinação desconhecida interrompe a operação. A grafia 8.0.0 é aceita como equivalente de 8.0.
- O adaptador aceita somente uma instância visível. A carga comum solicita apenas consulta e leitura. A [sessão de edição](edicao.md) permite optar pela gravação. Nenhum caminho usa privilégios de depuração.
- A busca é síncrona. As regiões são processadas em blocos de até 1 MiB, preservando marcadores entre blocos contíguos. Dois descritores válidos distintos para o mesmo grupo interrompem a carga.
- O limite defensivo de dois milhões de posições por grupo é uma escolha desta implementação. Vetores vazios, inteiramente nulos ou truncados falham. A releitura dos cabeçalhos detecta troca de vetor ou tamanho, mas não alterações internas que conservem ambos.
- A versão original inclui rotinas independentes de clubes e nações sem chamada direta em 585. Elas não são tratadas como grupos adicionais.

## Validação

Na raiz, execute `python -m unittest discover -s tests -v` e `python tools/validar.py`. Os dados sintéticos exercitam os quatro perfis, incluindo uma assinatura dividida entre blocos e um candidato inválido. Dois testes Windows usam o recurso de versão do próprio Python e um buffer local. Nenhum requer o jogo.

Para homologar cada build, comparar a identificação e os totais com uma partida conhecida, repetir após trocar de partida e verificar os três tipos de comissão e a última posição. Registrar também partida ausente e encerramento durante a leitura. A validação sintética não substitui essa etapa.
