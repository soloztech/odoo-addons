# Odoo Addons — Brasil

Módulos para Odoo 16 com a localização brasileira da OCA. Cada branch segue
a versão principal do Odoo. Este repositório é independente da OCA.

## Módulos

| Módulo | Finalidade | Dependência direta |
| --- | --- | --- |
| [l10n_br_account_operation_sync](l10n_br_account_operation_sync/README.md) | Sincroniza a operação e o parceiro fiscal ao editar faturas em rascunho, preservando operações específicas dos itens. | [l10n_br_account_nfe](https://github.com/OCA/l10n-brazil/tree/16.0/l10n_br_account_nfe) |

## Instalação e testes

1. Disponibilize o Odoo 16 e as dependências da localização brasileira.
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
