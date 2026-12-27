# Fase 14.2 — Divergências estruturais e comportamentais

Base: main `98c4befd46b87f284c6c4c0608f45c6b9be1ac0b` (PR #14).
Original: FMRTE2008 `cac57cad924126c40d4a7afdcc79fb1e4ffe22de`,
SHA-256 do EXE `e7ba25394eb1f69fc73814a4cbe198a45a5681670f7472a07d9ba9f2a0b3fb07`.
Os 59 registros históricos permanecem intactos. Esta revisão restringe
gravações contraditórias, não habilita novos campos por inferência.

## RID 87: simulação de fluxo e pendência nativa

O [executor restrito](../tools/rid87.py) lê as instruções do RID 87 do
EXE verificado e percorre os saltos reais com pilha, locais e tokens.
Chamadas externas são stubs em memória, inclusive loadFMProcess,
getString, Stopwatch e MessageBox. Não carrega a assembly no CLR,
não abre processos, janelas, páginas nem escreve em partidas.
A simulação é comportamental, não execução do programa original.

| Retorno simulado do RID 585 | Efeito do RID 87 |
| --- | --- |
| 1 | Atualiza título com chave 0004 e versão. |
| -1 | Mensagem 0005, título 0006 e constantes 0/48. |
| -2 | Mensagem com chave 0001 repetida e versão. |
| -3 | Retorna sem mensagem adicional, ao contrário do RID 132. |
| 0 | Retorna sem mensagem adicional. |

Os cinco retornos foram exercitados com Debug ativo e inativo. O
cronômetro precede a carga apenas quando Debug está ativo. Os caminhos
observados encerram em 004D, 0094 ou 00B6. O método 132 permanece ligado
em 84, IL_199C; o 87 não possui referência de token direta. Não criar
botão ou requisito adicional. O ambiente Linux não dispõe de Windows,
Wine, Mono ou dotnet; a acessibilidade real do manipulador não foi
observada. Em Windows isolado, abrir o original com a partida fechada,
examinar a árvore de controles e verificar se existe um comando distinto
de Load Game; capturar estado, eventos e resultado, sem acionar gravação.
Registrar se o 87 é alcançado por evento ou reflexão. Repetir o fluxo
principal por build com partidas descartáveis. Não tomar a simulação
como comprovação de visibilidade.

## Correções de segurança de dados

### A04 — nome e marcadores médicos (FM-028, FM-032, FM-033)

O RID 747 usa +48 para resolver o bloco médico; no híbrido, esse mesmo
deslocamento é o sobrenome. A política anterior (estado desconhecido
para híbridos, sem leitura de marcador) permanece. A nova proteção
também recusa o jogador comum quando a faixa do bloco médico (0..32)
intersecta os objetos atuais de prenome, sobrenome ou apelido (0..39,
referência em +36), mesmo se os marcadores coincidirem. A captura
falha antes de interpretar o bloco. Não há novo endereço médico híbrido
confirmado nem escrita individual liberada por este PR.

### A03/A09 — duas carreiras e proteção em lotes (FM-047, FM-053–058)

A rotina de auditoria de propriedade de lotes considerava apenas
P..P+211 da comissão, sem toda região anterior de Staff/PlayerStaff/Gamer
nem o bloco técnico e objetos de nome. Um alvo médico ou de clonagem
poderia coincidir com bytes de outra carreira fora dessas regiões.
Agora a conferência usa CAREER_LAYOUT: técnico -44, híbrido -292,
humano -660; protege o intervalo até P+211, o bloco técnico de 0..67,
objetos de nome de 0..39 e cabeçalho da referência de texto (0..11),
em jogadores comuns e comissão. O tipo da comissão é revalidado.
Uma mudança de ponteiro após preparar o lote também pode invalidar a
gravação antes da primeira escrita. Permanecem as verificações anteriores
(de vetores, blocos, origem e destino) e a restrição a jogadores comuns.
As verificações não são atômicas e não constituem prova de propriedade de
todos os objetos possíveis, em especial buffers de texto e estruturas
ainda não mapeadas. A edição individual não ganha uma análise global de
aliases neste PR; essa ampliação deve ser tratada antes de liberar campos
novos. Não se alteram offsets conhecidos nem limites de campos existentes.

## Divergências reconfirmadas sem alteração de semântica

| Item | Evidência | Política atual e limite |
| --- | --- | --- |
| A01/A02, MAC/MAD | RID 845 IL_01E6–01F2 grava Right em Center; IL_01FE–020A grava Center em Right. RID 844 mantém leitura correta. | Painel posicoes e clonagem preservam +48/+49; somente a prévia explícita reproduz a troca. Teste roundtrip com valores distintos nas quatro builds; sem homologação real. |
| A03, híbridos | RIDs 715/716, 747/749, 1232/1233; base esportiva P−292, identidade P; capacidades técnicas P−38/P−36, esportivas P−272/P−270. | Separação mantida; não inferir endereço médico. RID 1233 IL_0131 salta tipo 1 para IL_02C4, omitindo cinco Int16 técnicos. Não habilitar gravação livre desses campos. |
| A13, CA/PA | RID 1124 IL_0020/002C e 006A/0076 altera CA/PA em objetos locais; 1134 IL_000E chama saveAttributes. | Perfis mantêm capacidades por padrão; include_ability=True é prévia explícita, não efeito legado confirmado. Painel individual esportivo existente conserva limite 1–200; PA bruta negativa permanece legível/restaurável, não é automaticamente normalizada. |
| A14, escala | RIDs 846–953, 1260–1261; multiplicadores 5 e 1; 25 atributos técnicos diretos e 15 escaláveis. | Não tocar nos resíduos não modificados; exibição de 99 como 19 não justifica escrever 95 sem edição explícita. Perfil e ajuste mantêm regras documentadas. |
| FM-059 | NationInformation contém seis campos de indicador; RID 541 tem cinco saveByteValue e um save16BitsValue, sem ranking/pontos FIFA; Nations não possui offsets correspondentes. | l302/l303 são rótulos, não prova de endereçamento. Manter esses campos fora da lista editável; códigos de seleção 1..n, zero observado pode ser ausência de seleção (-1). Não ampliar escrita para zero sem confirmar no jogo. |
| A05/A06 e campos não comprovados | 1054 relê moral; 1023 não grava WageUsed; lacuna +70 do bloco Skills sem significado confirmado. | Preservar correção de moral, proteção da folha usada e byte +70. Nenhum campo com endereço, largura ou proprietário incerto foi liberado. |

## Testes e próximos critérios

Quatro builds sintéticas: 44497, 48774, 52395 e 52512.
Regressões novas: alias médico com nome próprio, alias externo de nome
ou atributo técnico, alias na região esportiva anterior de híbrido,
alteração de vínculo técnico depois da preparação e dez caminhos
controlados do RID 87. A suíte anterior preserva testes de MAC/MAD,
capacidades, escala, seis indicadores nacionais e campos bloqueados.

```sh
python tools/validar.py
python -m tools.auditoria_global --original ../FMRTE2008
python -m tools.rid87 ../FMRTE2008/FMRTE.exe
FMRTE_EXE=../FMRTE2008/FMRTE.exe python -m unittest discover -s tests -v
```

Resultado local com EXE: 353 testes coletados, 350 aprovados, 3 ignorados
por exigirem Windows, zero falhas. Nenhum cenário real foi homologado.
A documentação e o teste histórico da Fase 14.1 não são reescritos.
A Fase 14.2 continua com pendências de evidência dinâmica; o PR consolida
a parte estática/simulada sem promover os 59 estados de cobertura.

## Consolidação do PR #15 — revisão cruzada e sobreposições residuais

A revisão confirmou a separação das bases Player/Staff, inclusive a região
negativa do jogador-técnico, os blocos de atributos técnicos e os objetos
de nome. Encontrou ainda uma lacuna: o endereço apontado por +8 da
referência de nome não era incluído na proteção. Um byte médico podia
coincidir com o conteúdo UTF-16 de um sobrenome da comissão.

A captura individual agora recusa coincidências do bloco médico do jogador
com seu próprio cabeçalho de referência ou texto; a análise coletiva
protege o texto de nomes dos jogadores e da comissão. O intervalo é
medido em bytes UTF-16LE, incluindo o terminador, não em caracteres
Python. A janela de 1024 bytes serve apenas para identificar candidatos
ao teste de interseção; não é inferida como tamanho de alocação. Texto
inacessível ou inválido quando necessário à verificação impede a operação.
Buffers terminados antes da escrita não são rejeitados por proximidade.

Três regressões adicionais nas quatro builds: colisão com texto externo
de Staff (e controle negativo sem interseção), alteração da referência
externa entre preparação e gravação e colisão com texto próprio de Player.
Resultado local com o EXE: 356 casos coletados, 353 aprovados, 3 ignorados
por exigirem Windows. Inventário: 59 funcionalidades, 316 RIDs mapeados,
1375 corpos CIL, 199 candidatos, 262 chamadas de escrita; distribuição de
cobertura inalterada (15 consulta, 33 prévia, 11 parcial).

Limites: a proteção coletiva verifica os blocos conhecidos antes da
primeira gravação, nas transições de jogador/bloco e ao fim; alterações
concorrentes entre escritas do mesmo bloco ainda não têm garantia atômica.
Não há prova de propriedade de toda a memória (por exemplo, estruturas
indiretas de relações e outros objetos ainda não mapeados). Não ampliar
gravações com base apenas em plausibilidade. O RID 87 continua validado
por execução CIL controlada, não por execução nativa do editor, e nenhuma
das 236 combinações de funcionalidade/build foi homologada em jogo real.
