# Copyright (C) 2009 - TODAY Renato Lima - Akretion
# Copyright (C) 2019 - TODAY Raphaël Valyi - Akretion
# Copyright 2026 Soloz Industrial
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html
from contextlib import ExitStack, contextmanager

from odoo import models


class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    def _excluded_by_operation(self):
        """Only the extra exclusion: OCA already handles nonfinancial CFOPs."""
        return (
            (not self.cfop_id or self.cfop_id.finance_move)
            and bool(self.fiscal_operation_line_id)
            and not self.fiscal_operation_line_id.add_to_amount
        )

    def _operation_amount_currency(self):
        """Return None when l10n_br_account already applies the correct policy."""
        header = self.move_id.fiscal_operation_id
        operation = self.fiscal_operation_id or header
        excluded = self._excluded_by_operation()
        if not excluded and operation == header:
            return None
        deductible = operation.with_company(self.company_id).deductible_taxes
        if not excluded and (
            deductible == header.with_company(self.company_id).deductible_taxes
        ):
            return None

        # Same tax split as OCA, using the item's operation just like account_taxes.
        if excluded or (self.cfop_id and not self.cfop_id.finance_move):
            amount = 0.0
            if not deductible:
                amount = (
                    self.amount_tax_withholding
                    - self.amount_tax_included
                    - self.amount_tax_not_included
                )
        else:
            amount = self.fiscal_amount_total + self.amount_tax_withholding
            if not deductible and self.tax_ids:
                amount = self.currency_id.round(
                    amount - self.amount_tax_included - self.amount_tax_not_included
                )
        return amount * self.move_id.direction_sign

    @contextmanager
    def _sync_invoice(self, container):
        if container["records"].env.context.get("skip_invoice_line_sync"):
            yield
            return

        # Protect just our exceptions while OCA finishes its normal sync (including
        # currency conversion, debit and credit). Respect explicitly edited amounts.
        field = self._fields["amount_currency"]
        with ExitStack() as stack, super()._sync_invoice(container):
            before = {
                line.id: line.amount_currency
                for line in container["records"]
                if line.display_type == "product"
            }
            yield
            lines = container["records"].with_context(skip_invoice_line_sync=True)
            protected = []
            posted = set()
            for line in lines:
                if (
                    line.display_type != "product"
                    or not line.move_id.is_invoice(True)
                    or not line.move_id.fiscal_operation_id
                    or self.env.is_protected(field, line)
                    or (
                        line.id in before
                        and line.currency_id.compare_amounts(
                            before[line.id], line.amount_currency
                        )
                    )
                ):
                    continue
                amount = line._operation_amount_currency()
                if amount is None:
                    continue
                if line.move_id.state != "draft":
                    posted.add(line.move_id.id)
                    continue
                protected.append(line.id)
                if line.amount_currency != amount:
                    line.amount_currency = amount

            # Never rebuild a posted mixed invoice piecemeal on an unrelated edit.
            if posted:
                moves = self.env["account.move"].browse(posted)
                protected.extend(moves.invoice_line_ids.ids)
            if protected:
                records = self.browse(protected)
                stack.enter_context(self.env.protecting([field], records))
