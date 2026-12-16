# Copyright 2026 Soloz Industrial
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html
from odoo import _, models
from odoo.exceptions import UserError


class FiscalOperationLine(models.Model):
    _inherit = "l10n_br_fiscal.operation.line"

    def write(self, vals):
        if "add_to_amount" in vals:
            changed = self.filtered(
                lambda line: line.add_to_amount != vals["add_to_amount"]
            )
            fiscal_history = changed and self.env[
                "l10n_br_fiscal.document.line"
            ].search_count(
                [
                    ("fiscal_operation_line_id", "in", changed.ids),
                    ("document_id.state_edoc", "=", "autorizada"),
                ]
            )
            posted_history = changed and self.env["account.move.line"].search_count(
                [
                    ("fiscal_operation_line_id", "in", changed.ids),
                    ("parent_state", "=", "posted"),
                ]
            )
            if fiscal_history or posted_history:
                raise UserError(
                    _(
                        "This operation line is used by a posted invoice or an authorized fiscal document. "
                        "Duplicate the fiscal operation for future documents instead of "
                        "changing its financial policy retroactively."
                    )
                )
        return super().write(vals)
