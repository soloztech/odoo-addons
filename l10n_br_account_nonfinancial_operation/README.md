# Operação fiscal sem novo financeiro

`l10n_br_account_nonfinancial_operation` · Odoo 16 · [Versão e manifesto](__manifest__.py)

**Objetivo:** Calcular o saldo por item de uma fatura mista, sem transformar uma bonificação ou
uma remessa sem efeito financeiro em cobrança.

**Por que existe:** Uma venda de R$ 100 e uma bonificação de R$ 200 podem somar R$ 300 em
mercadorias e gerar apenas R$ 100 a receber. O valor fiscal e o título não precisam coincidir.

**Sem o módulo (Odoo/OCA):** Na revisão 8e5702b da OCA Brasil 16, o mapeamento dos impostos usa
a operação do item, mas a sincronização contábil consulta a dedutibilidade no cabeçalho. Além
disso, alguns cálculos verificam o CFOP sem considerar a opção financeira da linha de operação.

## Com o módulo

A sincronização consulta a operação do item na empresa da fatura e recorre ao cabeçalho na
ausência dela. A regra `add_to_amount` pode excluir uma linha que o CFOP permitiria. Na prévia
de vencimentos, a extensão desconta somente esse caso adicional. Após salvar, a localização já
considera o total financeiro.

Em faturas mistas contabilizadas, a edição de uma referência não deve refazer os saldos dos
produtos segundo a política atual. A alteração da opção financeira é bloqueada quando a regra já
foi usada em uma fatura contabilizada ou em documento fiscal autorizado.

## Configuração e uso

Confira a operação do cabeçalho, a operação e a regra do item, o CFOP e a condição de pagamento.
Antes de emitir, compare o total financeiro com os títulos. Para uma política diferente, crie
outra regra sem modificar o histórico da anterior.

## Limites

A [sincronização do cabeçalho](../l10n_br_account_operation_sync/README.md) é independente.
Esta extensão não substitui duplicatas
importadas e não corrige lançamentos antigos. Não reabre faturas, não transmite documentos e não
altera XML autorizado.

## Dependências e integrações

Dependência direta: [l10n_br_account](https://github.com/OCA/l10n-brazil/tree/16.0/l10n_br_account).

A OCA continua responsável pelos impostos, conversão de moeda, débitos, créditos e distribuição
dos vencimentos. Pontos de revisão: [sincronização da linha](models/account_move_line.py),
[totais e previsão das parcelas](models/account_move.py) e
[proteção da regra](models/operation_line.py).

## Como validar

Simule a venda com bonificação do exemplo em homologação. Sem condição explícita, confira R$ 100
a receber. Com 30% e saldo, confira R$ 30 e R$ 70, lançamento equilibrado e mercadorias de R$
300 no XML sem assinatura. Inverta a operação do cabeçalho preservando as operações dos itens e
repita. Inclua compra com retorno, frete, desconto, duas moedas e releitura de fatura já
contabilizada.

[Testes automatizados](tests/) · Filtro do Odoo em base de teste: `--test-tags /l10n_br_account_nonfinancial_operation`.

## Quando retirar

Ao atualizar a OCA, compare `_sync_invoice`, `_compute_amount` e `_compute_needed_terms`. Remova
cada intervenção assim que a localização tratar o mesmo caso, para evitar dedução em
duplicidade. Só retire o módulo inteiro se a opção por linha e a proteção do histórico também
estiverem cobertas.
