# Copyright 2026 Soloz Industrial
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import Command, models


class FiscalDocument(models.Model):
    _inherit = "l10n_br_fiscal.document"

    def _br_operation_sync_outgoing_draft(self):
        return (
            self.id
            and self.document_type_id.code == "55"
            and not self.imported_document
            and self._need_compute_nfe_tags()
            and len(self.move_ids) == 1
            and self.move_ids.move_type == "out_invoice"
            and self.move_ids._br_operation_sync_allowed()
        )

    def _compute_nfe40_dup(self):
        result = super()._compute_nfe40_dup()
        # OCA skips cash and zero totals. A saved sale changed to a gift
        # must not export installments left over from the previous operation.
        for doc in self:
            if (
                doc._br_operation_sync_outgoing_draft()
                and not doc._need_compute_nfe40_dup()
                and doc.nfe40_dup
            ):
                doc.nfe40_dup = [Command.delete(dup.id) for dup in doc.nfe40_dup]
        return result
