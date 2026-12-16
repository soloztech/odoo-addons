# Créditos pendentes do cliente na venda

`sale_credit_notice` · Odoo 16 · [Versão e manifesto](__manifest__.py)

**Objetivo:** Avisar o vendedor, na cotação ou no pedido, sobre créditos ainda disponíveis no
contas a receber.

**Por que existe:** O vendedor precisa saber que há valores pendentes de alocação sem
interromper a venda para procurar os lançamentos.

**Sem o módulo (Odoo/OCA):** A contabilidade trata os créditos e a conciliação nas faturas. O
aviso adicional no pedido antecipa essa informação para Vendas.

## Com o módulo

Ao selecionar um cliente, o módulo procura lançamentos contabilizados de contas a receber do
parceiro comercial, na empresa do pedido, com saldo residual negativo e ainda não conciliados.
Mostra a soma em valor positivo na moeda do pedido. Com mais de uma linha, mostra também a
quantidade de lançamentos.

Exemplo: dois créditos em aberto de R$ 100 e R$ 50 geram um aviso de R$ 150 num pedido em reais.

## Configuração e uso

Abra uma cotação, escolha o cliente e confira o aviso logo abaixo do cabeçalho. Sem créditos
elegíveis, o aviso não aparece. A alocação continua sendo feita pela fatura.

## Limites

É um aviso, não um bloqueio, um limite de crédito nem um desconto. Não altera o total do pedido,
não cria lançamentos e não concilia pagamentos.

## Dependências e integrações

Dependências diretas: `account`, `sale`. Não exige a localização brasileira.
A consulta respeita os acessos e as regras de registros do usuário.

Consulta `account.move.line` pelos dados do parceiro comercial. Usa o residual na moeda da linha
quando coincide com a do pedido e há valor nessa moeda; nos demais casos converte o residual da
empresa pela data do lançamento ou, na ausência dela, pela data atual.

## Como validar

Em homologação, selecione o cliente do exemplo, confira valor e quantidade e troque para um
cliente sem saldo. Reabra a cotação após conciliar o primeiro crédito em uma fatura de teste:
deve restar R$ 50. Confira também que outra empresa não entra no total.

[Testes automatizados](tests/) · Filtro do Odoo em base de teste: `--test-tags /sale_credit_notice`.

## Quando retirar

Quando Vendas apresentar o saldo por parceiro comercial e empresa na moeda do pedido com os
mesmos critérios, sem lançar ou alocar valores.
