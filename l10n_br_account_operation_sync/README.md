# Sincronização de operações fiscais na fatura

`l10n_br_account_operation_sync` · Odoo 16 · [Versão e manifesto](__manifest__.py)

**Objetivo:** manter a operação, o parceiro fiscal e os impostos dos itens de uma
fatura em rascunho coerentes com a edição do cabeçalho, inclusive antes de salvar.

**Por que existe:** ao trocar uma venda por bonificação, a descrição da operação
podia mudar sem mudar a regra nos itens. A fatura ainda gerava cobrança. Trocar
o cliente por outro de uma UF diferente também podia manter o parceiro e o CFOP
anteriores na linha fiscal.

**Sem o módulo (Odoo/OCA):** a localização fornece o cálculo, mas o formulário de
fatura não propaga todas as alterações para o detalhe fiscal de cada item. O
módulo anterior da ATS propagava a operação inclusive sobre exceções manuais e
não cobria a troca isolada de cliente.

## Com o módulo

- **Troca da operação:** se os itens seguem o cabeçalho anterior, passam a usar
  a nova operação. O formulário lembra a última seleção apenas durante a edição.
- **Operações próprias:** se há operações diferentes entre os produtos ou uma
  operação específica que não seguia o cabeçalho, a troca não uniformiza a
  fatura. O formulário avisa quando ainda há divergência. Revise os itens.
- **Troca do parceiro:** atualiza o parceiro fiscal de cada produto sem substituir
  sua operação específica. A OCA seleciona a regra, o CFOP e os impostos conforme
  os dados do documento, do cliente ou fornecedor e do produto.

Exemplo: uma venda interna pode passar de 5101 para 6101 com a mudança de UF.
Se também existir uma bonificação, ela continua sendo bonificação. Esses códigos
são exemplos: a seleção depende das regras fiscais da empresa, não de valores
fixados no módulo.

## Configuração e uso

Se estiver migrando de `l10n_br_account_operation` da ATS, esta extensão o substitui. Não mantenha os dois ativos: o
evento antigo pode substituir operações que deveriam ser preservadas. Planeje
a troca em uma cópia, confira as dependências e use o fluxo nativo de módulos.

Em uma base nova, inclua a raiz do repositório no `addons_path`, disponibilize
a localização brasileira da OCA e instale `l10n_br_account_operation_sync`.
Não há menu ou parâmetro novo. Abra uma fatura em rascunho e altere a operação
ou o parceiro. Confira os itens, os impostos e os títulos antes de emitir.
Se a mudança deve alcançar também as exceções, ajuste esses itens explicitamente.

## Limites

Não interfere em lançamentos avulsos, notas e seções de texto ou em documentos
importados, autorizados ou contabilizados. Não escolhe série, não cria regras
fiscais ausentes e não trata divergências antigas. A seleção de série permanece
com a OCA. Não é uma trava de pedido de venda nem um validador geral de CFOP.

## Dependências e integrações

Dependência direta: [l10n_br_account_nfe](https://github.com/OCA/l10n-brazil/tree/16.0/l10n_br_account_nfe),
que integra contabilidade e NF-e na OCA. O [modelo](models/account_move.py)
recompõe o detalhe fiscal virtual durante a edição e deixa a localização calcular
os tributos. Ao gravar alterações de cabeçalho pelo ORM, complementa a gravação
das linhas existentes, respeitando comandos explícitos de edição e remoção.
Não substitui a preparação fiscal das linhas novas por uma integração.

Na NF-e de saída própria (modelo 55) em digitação, o módulo solicita à OCA que
atualize as duplicatas do XML mesmo quando os valores dos títulos mudam sem
troca de registro. Quando o documento deixa de exigir duplicatas, por exemplo
depois de converter uma venda a prazo em bonificação, o
[complemento da NF-e](models/document.py) retira as antigas duplicatas do
rascunho. Não exclui lançamentos contábeis. Não intervém na sincronização de
documentos compostos nem durante a importação.

O cálculo do efeito financeiro de cada item é independente desta extensão.
Este módulo não calcula parcelas nem muda configurações fiscais.

## Como validar

1. Em homologação, inclua dois produtos em Venda. Mude para Bonificação antes
   do primeiro salvamento, confira a regra e o CFOP, salve e reabra. Se a
   bonificação for sem financeiro, o valor a receber deve ser zero.
2. Volte para Venda e compare com uma venda criada diretamente nessa operação.
3. Misture venda e bonificação, troque o parceiro para outra UF e compare com
   uma fatura iniciada nesse destino. Verifique também a troca de operação em
   seguida, descontos, parcelas e o XML sem transmissão.
4. Salve uma venda a prazo com duas parcelas, troque para bonificação sem
   financeiro e confira a ausência de duplicatas no XML. Ao voltar para venda,
   confira a recomposição dos dois vencimentos.
5. Confira uma compra, uma linha de texto e uma alteração via ORM. Verifique
   que uma série selecionada manualmente não é redefinida por este módulo.

[Testes automatizados](tests/) · Filtro do Odoo em base de teste:
`--test-tags /l10n_br_account_operation_sync`.

## Quando retirar

Quando a localização atender às trocas de parceiro e de operação antes e
depois de salvar, mantendo exceções por item. Compare formulário e ORM em
cópias com e sem a extensão. Confirme que os mesmos dados de destino geram
itens, impostos, vencimentos e duplicatas equivalentes. Reavalie a extensão de
NF-e se a OCA já atualizar e retirar duplicatas ao mudar o efeito financeiro.
Confirme que o histórico não é regravado.
