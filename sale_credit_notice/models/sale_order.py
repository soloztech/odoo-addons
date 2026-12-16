# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import api, fields, models


class SaleOrder(models.Model):
    _inherit = "sale.order"

    partner_has_outstanding_credit = fields.Boolean(
        string="Cliente tem creditos pendentes",
        compute="_compute_partner_outstanding_credit",
    )
    partner_outstanding_credit_amount = fields.Monetary(
        string="Creditos pendentes do cliente",
        compute="_compute_partner_outstanding_credit",
        currency_field="currency_id",
    )
    partner_outstanding_credit_count = fields.Integer(
        string="Qtd. creditos pendentes",
        compute="_compute_partner_outstanding_credit",
    )

    @api.depends("partner_id", "company_id", "currency_id")
    def _compute_partner_outstanding_credit(self):
        for order in self:
            amount, count = order._get_partner_outstanding_credit_values()
            order.partner_outstanding_credit_amount = amount
            order.partner_outstanding_credit_count = count
            order.partner_has_outstanding_credit = bool(count)

    def _get_partner_outstanding_credit_values(self):
        self.ensure_one()
        if not self.partner_id or not self.company_id or not self.currency_id:
            return 0.0, 0

        partner = self.partner_id.commercial_partner_id
        lines = self.env["account.move.line"].search(
            [
                ("account_id.account_type", "=", "asset_receivable"),
                ("amount_residual", "<", 0.0),
                ("company_id", "=", self.company_id.id),
                ("parent_state", "=", "posted"),
                ("partner_id", "=", partner.id),
                ("reconciled", "=", False),
            ]
        )

        total = 0.0
        for line in lines:
            total += self._get_outstanding_credit_line_amount(line)
        return total, len(lines)

    def _get_outstanding_credit_line_amount(self, line):
        self.ensure_one()
        if line.currency_id == self.currency_id and line.amount_residual_currency:
            return abs(line.amount_residual_currency)
        return line.company_currency_id._convert(
            abs(line.amount_residual),
            self.currency_id,
            self.company_id,
            line.date or fields.Date.context_today(self),
        )
