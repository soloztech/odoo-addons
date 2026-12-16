# Preservação do preço negociado em cotações

`l10n_br_sale_preserve_negotiated_price` · Odoo 16 · [Versão e manifesto](__manifest__.py)

**Objetivo:** Manter o preço negociado quando o formulário reenvia uma quantidade equivalente à
que já estava salva.

**Por que existe:** Alterar apenas a data de entrega não deveria trocar o preço acordado com o
cliente. Uma pequena diferença na representação decimal pode parecer uma nova quantidade.

**Sem o módulo (Odoo/OCA):** No Odoo 16, regravar a quantidade pode disparar a tabela de preços.
No caso reproduzido, `119` voltou como `119.00000000000001` e um preço negociado de R$ 139,00
foi substituído pelo preço de catálogo de R$ 1,00.

## Com o módulo

O módulo compara as quantidades comercial e fiscal na precisão de cada campo. Se todas as
quantidades enviadas forem equivalentes e não houver mudança de contexto, descarta apenas essas
quantidades e preserva os demais valores enviados. A data de entrega é um exemplo: a proteção
vale também quando outra origem envia a mesma atualização.

O tratamento segue estas condições:

- Aplica-se somente a linhas existentes de cotações em `draft` ou `sent`,
  excluindo seções e notas.
- Examina apenas `product_uom_qty` e `fiscal_quantity` presentes nos valores
  recebidos. Compara cada quantidade com o valor atual usando `float_compare` e
  a precisão configurada para o respectivo campo.
- Remove essas chaves somente quando **todas as quantidades recebidas são
  equivalentes em todos os registros da escrita**. Os demais valores continuam
  seguindo a cadeia normal do ORM.
- Se qualquer quantidade tiver uma alteração real, conserva integralmente os
  valores recebidos. O mesmo vale para uma escrita em lote com linhas que não
  atendam às condições: não divide o lote nem trata apenas parte das linhas.
- Conserva integralmente os valores quando a mesma escrita inclui qualquer um
  destes campos: `product_id`, `product_template_id`,
  `product_no_variant_attribute_value_ids`, `product_custom_attribute_value_ids`,
  `product_uom`, `uom_id`, `uot_id`,
  `product_packaging_id`, `product_packaging_qty`, `price_unit`, `fiscal_price`,
  `quantity`, `order_id`, `display_type` ou `state`. Esses contextos de produto,
  unidades, embalagem, preço e estado da linha podem exigir que a cadeia normal
  de cálculos receba também as quantidades, mesmo quando o valor enviado para
  algum desses campos já corresponde ao atual.
- Valores inválidos ou sem precisão configurada seguem para a validação normal
  do ORM. Mesmo uma atualização que fique vazia após a remoção das quantidades
  continua passando por `super().write()` e suas verificações de acesso.

Exemplos:

| Atualização recebida | Comportamento |
| --- | --- |
| Quantidade atual `119`; recebida `119.00000000000001`, equivalente na precisão do campo | Remove a quantidade redundante da escrita, atendidas as demais condições |
| Quantidade comercial equivalente e quantidade fiscal realmente diferente | Preserva integralmente os valores recebidos |
| Quantidade atual `119`; recebida `120` | Mantém a alteração e os recálculos padrão, inclusive eventual recálculo de preço |
| Quantidade equivalente enviada junto com preço ou produto | Preserva integralmente os valores recebidos |
| Escrita em lote em que uma das linhas tem quantidade realmente diferente | Preserva integralmente a escrita para todo o lote |

## Configuração e uso

O comportamento é automático em cotações já gravadas, nos estados rascunho ou enviada. Não há
parâmetro nem nova tela. Para instalação nova, localize o nome técnico em Aplicativos, removendo
o filtro de aplicativos se necessário.

## Limites

**Não fixa o preço.** Uma alteração real de quantidade, unidade, produto, embalagem ou preço
segue o fluxo normal. Não interfere na criação das linhas, em seções, notas ou em pedidos
confirmados. Não corrige pedidos antigos, não cria campos ou tabelas e não muda regras fiscais,
tabelas de preços, classificação dos produtos ou políticas de venda. Não é um módulo geral de
correções de Vendas.

## Dependências e integrações

Dependências diretas: `l10n_br_sale`.

A normalização acontece em `sale.order.line.write()` a cada gravação efetiva, inclusive quando o
pedido envia vários comandos para as mesmas linhas. A extensão também compara as quantidades fiscais da localização brasileira.

## Como validar

Em uma base isolada, salve 119 unidades com preço de catálogo de R$ 1,00 e negociado de R$
139,00. Reabra, altere só a entrega e salve. Confira data, quantidade, preço e totais comerciais
e fiscais. Em outra linha sem preço manual, mude a quantidade para outra faixa de preço e
confira o recálculo esperado.

Exemplo de instalação com testes em banco descartável, na raiz configurada para os módulos:

```bash
odoo -c /caminho/odoo.conf -d base_teste -i l10n_br_sale_preserve_negotiated_price \
  --test-enable --test-tags /l10n_br_sale_preserve_negotiated_price --stop-after-init \
  --no-http --workers=0 --max-cron-threads=0
```

[Testes automatizados](tests/).

## Quando retirar

**Odoo 18:** antes de portar, teste o fluxo sem esta extensão. O
[cálculo de Vendas no 18](https://github.com/odoo/odoo/blob/651142210cc09f84e73d5644837a74becae43ea6/addons/sale/models/sale_order_line.py#L563)
distingue preço manual e calculado e a versão inclui a
[correção de arredondamento](https://github.com/odoo/odoo/commit/c41b7f76611f05b193ee7739148267dacaaa138a).
Repita os dois controles sem a extensão, com a localização brasileira, antes de concluir a
migração.
