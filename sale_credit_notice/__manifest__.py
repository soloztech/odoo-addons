# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
{
    "name": "Aviso de créditos pendentes na venda",
    "summary": "Mostra créditos pendentes do cliente em cotações e pedidos sem fazer a conciliação",
    "description": "Mostra no pedido os créditos a receber ainda não conciliados do parceiro comercial na empresa e moeda da venda. Não altera o preço, não bloqueia o pedido nem concilia pagamentos.",
    "version": "16.0.1.0.0",
    "category": "Sales",
    "author": "Soloz",
    "website": "https://github.com/soloztech/odoo-addons",
    "license": "AGPL-3",
    "depends": [
        "account",
        "sale",
    ],
    "data": [
        "views/sale_order_views.xml",
    ],
    "installable": True,
    "application": False,
}
