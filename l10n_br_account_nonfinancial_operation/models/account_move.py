# Copyright 2026 Soloz Industrial
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html
from odoo import api, models


class AccountMove(models.Model):
    _inherit = "account.move"

    @api.depends("fiscal_line_ids.fiscal_operation_line_id.add_to_amount")
    def _compute_amount(self):
        result = super()._compute_amount()
        for move in self.filtered("fiscal_operation_id"):
            excluded = move.line_ids.filtered(
                lambda line: line.display_type == "product"
                and line._excluded_by_operation()
            )
            if excluded:
                untaxed = sum(excluded.mapped("fiscal_amount_untaxed"))
                tax = sum(excluded.mapped("fiscal_amount_tax"))
                move.amount_untaxed -= untaxed
                move.amount_tax -= tax
                move.amount_untaxed_signed += move.direction_sign * untaxed
                move.amount_tax_signed += move.direction_sign * tax
                move.amount_total -= sum(excluded.mapped("fiscal_amount_total"))
        return result

    @api.depends("invoice_line_ids.fiscal_operation_line_id.add_to_amount")
    def _compute_needed_terms(self):
        # Saved moves use OCA's amount_financial_total. Only onchanges still
        # sum raw subtotals, ignoring the operation line's financial policy.
        regular = self
        for move in self:
            if (
                move.id
                or not move.fiscal_operation_id
                or not move.invoice_payment_term_id
                or move.imported_document
            ):
                continue
            excluded = move.invoice_line_ids.filtered(
                lambda line: line._excluded_by_operation()
            )
            if excluded:
                preview = move.with_context(_l10n_br_nonfinancial_lines=excluded)
                super(AccountMove, preview)._compute_needed_terms()
                regular -= move
        if regular:
            return super(AccountMove, regular)._compute_needed_terms()
        return None


class AccountPaymentTerm(models.Model):
    _inherit = "account.payment.term"

    def _compute_terms(self, *args, **kwargs):
        # Let OCA handle the schedule, aggregation and rounding in both currencies.
        lines = self.env.context.get("_l10n_br_nonfinancial_lines")
        if isinstance(lines, models.BaseModel):
            for line in lines:
                kwargs["untaxed_amount_currency"] -= line.price_subtotal
                kwargs["untaxed_amount"] -= kwargs["company"].currency_id.round(
                    line.price_subtotal / line.currency_rate
                )
        return super()._compute_terms(*args, **kwargs)
