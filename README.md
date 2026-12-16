# Odoo Addons

Módulos para Odoo 16, com e sem a localização brasileira. A branch corresponde à
versão principal do Odoo. Este repositório é independente da OCA.

## Módulos

| Módulo | Finalidade | Dependências diretas |
| --- | --- | --- |
| [l10n_br_account_operation_sync](l10n_br_account_operation_sync/README.md) | Sincroniza a operação e o parceiro fiscal ao editar faturas em rascunho, preservando operações específicas dos itens. | [l10n_br_account_nfe](https://github.com/OCA/l10n-brazil/tree/16.0/l10n_br_account_nfe) |
| [l10n_br_account_nonfinancial_operation](l10n_br_account_nonfinancial_operation/README.md) | Trata o efeito financeiro por item, como em uma venda com bonificação. | [l10n_br_account](https://github.com/OCA/l10n-brazil/tree/16.0/l10n_br_account) |
| [l10n_br_sale_preserve_negotiated_price](l10n_br_sale_preserve_negotiated_price/README.md) | Preserva o preço de cotação quando a quantidade comercial ou fiscal é reenviada sem mudança real. | [l10n_br_sale](https://github.com/OCA/l10n-brazil/tree/16.0/l10n_br_sale) |
| [product_variant_configurator_manual_creation](product_variant_configurator_manual_creation/README.rst) | Cria sob demanda as variantes escolhidas no cadastro do produto. | `product`, [product_variant_configurator](https://github.com/OCA/product-variant/tree/16.0/product_variant_configurator) |
| [sale_credit_notice](sale_credit_notice/README.md) | Avisa sobre créditos pendentes sem bloquear vendas nem efetuar baixas. | `sale`, `account` |

Os módulos são independentes entre si. Os de prefixo `l10n_br_` usam a
[localização brasileira da OCA](https://github.com/OCA/l10n-brazil/tree/16.0).
O aviso de créditos e a criação manual de variantes não exigem essa localização.

## Migração para o Odoo 18

Para `product_variant_configurator_manual_creation`, **use a
[versão oficial da OCA para o Odoo 18](https://github.com/OCA/product-variant/tree/18.0/product_variant_configurator_manual_creation)**.
Não porte esta adaptação do 16. Como o nome técnico é o mesmo, deixe apenas
a versão da OCA no `addons_path` do 18.

## Instalação e testes

1. Disponibilize o Odoo 16 e as dependências do módulo escolhido.
2. Inclua a raiz deste repositório no `addons_path` e reinicie os processos do ambiente de testes.
3. Atualize a lista de módulos e instale pelo nome técnico.
4. Siga os exemplos e os testes do README do módulo. Confira em particular as
   regras fiscais da empresa e os valores de cobrança antes de emitir documentos.

Se o módulo já estiver instalado a partir de outra origem, não exponha duas
cópias do mesmo nome técnico ao Odoo. Confira o caminho efetivo no ambiente
de teste antes de substituir o repositório de origem.

## Licença

[GNU AGPL v3](LICENSE). Consulte também o manifesto e os avisos nos arquivos
do módulo para autoria e licenciamento.
