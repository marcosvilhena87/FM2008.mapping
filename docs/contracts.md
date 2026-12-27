# Fase 03.6 — Contract e LoanContract

[Referência original](referencia.md) · [Métodos](indices/metodos.csv) · [Mapa de campos](indices/contratos.csv) · [64 motivos](indices/insatisfacao.csv) · [Implementação](../src/fm2008/contracts.py) · [Regressões](../tests/test_contracts.py)

## Vínculos e builds

O despacho 366 chama o mesmo inicializador 365 nas quatro opções. A tabela indica o deslocamento do ponteiro para o descritor a partir do endereço da entidade. No descritor, +0 aponta para o contrato principal e +4 para o empréstimo do jogador comum. Cada ponteiro ocupa quatro bytes.

| Build | Jogador | Jogador-técnico e comissão | Tipo aceito em +4 pelo RID 368 |
|---|---:|---:|---:|
| 44497 · 8.0.0 | +396 | +160 | 22335388 |
| 48774 · 8.0.1 | +396 | +160 | 22335388 |
| 52395 · 8.0.2 v1 | +396 | +160 | 22335388 |
| 52512 · 8.0.2 v2 | +396 | +160 | 22335388 |

747 usa 367 e 368 para jogador comum. O híbrido usa 1181 e deixa Loan nulo. 1232 também usa 1181. Os deslocamentos de comissão vêm dos inicializadores 1170–1173. O marcador de empréstimo é uma constante do editor, sem confirmação independente no jogo em cada versão.

O objeto de empréstimo é criado por 362. As chamadas virtuais de 747, 749 e 281 referenciam métodos de Contract. Os metadados de 363 e 364 indicam reutilização das entradas virtuais de 356 e 357. Por isso o empréstimo carrega apenas seus oito campos e grava seis. 749 trata o empréstimo antes do principal, 281 faz a ordem inversa e 1233 trata o contrato da comissão.

## Estrutura e interface

Deslocamentos decimais a partir do contrato individual. Os 14 pares de acessores 328–353 e 359–360 usam campos internos correspondentes. Nenhuma inversão ou sobreposição foi encontrada nos 12 campos gravados do principal e nos seis do empréstimo.

| Offset | Bytes | Campo | Interface e alcance |
|---|---:|---|---|
| +4 / +8 | 4 cada | Pessoa e clube | Ambos, somente leitura. txtContrClubID e txtLoanClubID recebem o nome curto do clube |
| +16 | 4 | Salário | txtContrWage e txtLoanWage |
| +24 / +26 | 2 cada | Dia do ano e ano inicial | txtContrDataInic e txtLoanDataInic |
| +32 / +34 | 2 cada | Dia do ano e ano final | txtContrDataFim e txtLoanDataFim |
| +37 | 1 | Papel no elenco | cmbContrSquadStatus, índice mais um, XML 9606–9612 |
| +39 | 1 | Transferência e empréstimo | cmbContrTransfStatus e cmbContrLoanStatus |
| +40 | 8 | Insatisfação | cksUnhappy, bits 0–63 |
| +48 / +49 | 1 cada | Felicidade e número | txtContrHappiness e txtContrSquadNum, Byte.Parse |
| +56 | 4 | Preço acordado | Somente txtLoanAgreedPrice |
| +72 / +80 | 4 cada | Presença e partida sem sofrer gol | txtContrApBonus e txtContrCleanBonus; acessos em 356/357 |
| +76 | 4 (janela candidata) | Possível bônus por gol, não comprovado | txtContrGoalBonus; constante em 365, sem acesso em 356/357 |

279 converte datas para os controles. 281 armazena DayOfYear menos um e o ano. A API mantém as partes brutas, retorna None para data inválida e permite alterar apenas uma extremidade. Não há evidência de periodicidade salarial, renovação automática, multa rescisória ou outras cláusulas nestes campos.

283 define quatro valores de transferência (1 listado, 4 nenhum, 8 a pedido, 16 indisponível) e três de empréstimo (0 nenhum, 2 listado, 64 indisponível). 266 liga as duas listas a 284, que soma os códigos. As 12 combinações retornam às mesmas listas em 282. Listar um jogador não cria contrato nem movimenta o atleta.

269 monta a lista em ordem de 2000 a 2063. 271, 272 e 274 convertem entre caixas e bits, começando pelo menos significativo. 275 limpa tudo e 276 marca tudo. A API usa inteiro sem sinal para preservar o bit 63 do Int64 e expõe índices de 0 a 63, não chaves XML.

## Registro de divergências

| ID | Evidência original | Tratamento na reconstrução |
|---|---|---|
| C01 | 279 e 281 chamam os mesmos conversores 1093 e 1094 nos seis valores monetários. Ao salvar sem editar, 100 GBP exibidas como 145 EUR voltam como 210 GBP. Em USD, 193 voltam como 372 GBP. | with_amounts aplica a operação inversa de 1095 e 1096 nos campos informados. preview_original_save reproduz o erro em cópia. GBP mantém os valores. |
| C02 | Para comissão tipo 2, 279 pula bônus e controles esportivos e 280 os oculta. 281 tenta interpretar e salvar esses campos mesmo assim. Risco de falha de conversão ou substituição por valores residuais. | Atualizações parciais preservam os campos omitidos. Efeito em uma sessão real ainda indeterminado. |
| C03 | 358 getClubPointer retorna Zero incondicionalmente. A interface 279 usa cPointer diretamente. Não se identificou chamada direta a 358. | clubs usa o ponteiro +8 e o índice da captura. Retorna todos os candidatos. A CLI prefere o nome completo quando há um único clube, senão mostra o ponteiro. |
| C04 | 368 soma quatro ao descritor mesmo se for nulo. O marcador divergente resulta em ausência de empréstimo. | Interromper a cadeia no nulo. Conferir novamente descritor, vínculos, pessoa, clube e tipo antes de aceitar a leitura. A conferência não garante uma captura atômica. |
| C05 | 282 começa com 4 e 0. Valores isolados 0, 2 ou 64 terminam na mesma seleção padrão. O evento 284 pode substituir o byte durante a troca da seleção. | statuses retorna None para combinações não canônicas. Preservar o byte até edição explícita. preview_original_statuses expõe a seleção antiga. |
| C06 | 357 e 364 descartam os resultados das gravações, conforme A10 da auditoria geral. | A API de contratos trabalha com cópias imutáveis, sem escrita no processo. |
| C07 | 39 das 64 entradas têm texto idêntico nos XML inglês e português. Há também traduções parciais. | Preservar ambos no índice. A CLI identifica os motivos pelas chaves originais. |
| C08 | A reconstrução anterior exibia somente presença dos contratos. | Ficha detalhada apresenta valores, vigência, clube, estados e motivos. A API compartilha somente os campos comuns, evitando aplicar bônus do principal ao empréstimo. |

| C09 | Fase 14.4: OffsetGoalBonus é inicializado em 365, mas nenhum método consome seu token. 350/351 manipulam apenas o campo gerenciado. | Manter a leitura candidata opcional e prévia local; CLI sinaliza endereço não confirmado; não liberar gravação. Ver [evidência e diagnóstico](fase14-4.md). |

## Uso e validação

Na partida aberta, consultar a ficha com `py -3 -m src.fm2008 --player 12345 --moeda EUR`. Substituir o ID pelo do jogador. A opção resumida omite as dependências.

```python
from src.fm2008 import Contract

if jogador.contract:
    original = jogador.contract
    previa = original.with_amounts("EUR", salary=1450, goal_bonus=145)
    previa = previa.with_squad(number=9, squad_status=2).with_statuses(4, 2)
    previa = previa.with_reasons([0, 63])
    sem_motivos = previa.with_reasons([])
    todos = previa.with_reasons(range(64))
if jogador.loan:
    emprestimo = jogador.loan.with_amounts("GBP", agreed_price=50000)
# Para uma entidade da comissão pertencente ao mesmo índice
contrato_tecnico = Contract.from_staff(mem, indice, entidade_comissao)
```

Para reproduzir os índices, seguir a [auditoria geral](auditoria.md). O bônus por gol permanece uma prévia local mesmo quando o candidato +76 é ilegível; nesse caso a captura retorna None. A matriz marca FM-007, 014 e 039–042 como implementados na camada de leitura e simulação. Os testes usam memória sintética. A homologação requer confrontar em cada build uma partida descartável com jogador livre, contratado, emprestado, híbrido e técnico, incluindo salvar e recarregar pelo editor original com cada moeda e verificar campos ocultos. Nenhum executável foi modificado.
