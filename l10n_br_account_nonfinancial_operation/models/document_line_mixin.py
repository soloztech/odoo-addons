from odoo import api, models


class DocumentLineMixin(models.AbstractModel):
    _inherit = "l10n_br_fiscal.document.line.mixin"

    @api.depends("fiscal_operation_line_id.add_to_amount", "cfop_id.finance_move")
    def _compute_fiscal_amounts(self):
        return super()._compute_fiscal_amounts()
