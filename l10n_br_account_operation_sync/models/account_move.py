# Copyright 2026 Soloz Industrial
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import Command, _, api, fields, models


class AccountMove(models.Model):
    _inherit = "account.move"

    # _origin cannot track consecutive header edits before a save.
    l10n_br_sync_last_operation_id = fields.Many2one(
        "l10n_br_fiscal.operation",
        string="Previous Fiscal Operation",
        store=False,
        readonly=True,
        copy=False,
    )

    def _br_operation_sync_allowed(self):
        return (
            self.state == "draft"
            and self.is_invoice(include_receipts=True)
            and self.fiscal_operation_id
            and not self.imported_document
            and self.state_edoc in (False, "em_digitacao")
            and not self.env.context.get("force_fiscal_amount_recompute")
            and len(self._origin.fiscal_document_ids) <= 1
        )

    def _br_operation_sync_lines(self):
        return self.invoice_line_ids.filtered(
            lambda line: line.display_type == "product" and line.product_id
        )

    def _br_operation_sync_line(self, line, operation):
        # Nested onchange does not rebuild the delegated fiscal detail as
        # BaseModel.onchange does for a top-level form. Restore the form inputs
        # on the virtual detail, not the database row, before OCA maps taxes.
        detail = line.fiscal_document_line_id
        if line.id or detail.id:
            return
        values = {
            key: value
            for key, value in line._cache.items()
            if line._fields[key].inherited
            and line._fields[key].related.startswith("fiscal_document_line_id.")
        }
        if detail:
            detail._update_cache(values)
        else:
            values["document_id"] = self.fiscal_document_id
            line.fiscal_document_line_id = self.env["l10n_br_fiscal.document.line"].new(
                values
            )
        line.proxy_partner_id = self.partner_id
        line.ind_final = self.ind_final
        line.fiscal_operation_id = operation
        line._compute_tax_ids()

    @api.onchange("fiscal_operation_id")
    def _onchange_br_sync_operation(self):
        if not self._br_operation_sync_allowed():
            return
        previous = self.l10n_br_sync_last_operation_id or self._origin.fiscal_operation_id
        self.l10n_br_sync_last_operation_id = self.fiscal_operation_id
        lines = self._br_operation_sync_lines()
        if not self.partner_id or not lines:
            return
        operations = lines.fiscal_operation_id
        if operations and operations != previous:
            # Never flatten a mixed invoice, even if the new header coincides
            # with one item and the user changes the header back afterwards.
            if operations != self.fiscal_operation_id:
                return {
                    "warning": {
                        "title": _("Operações dos itens preservadas"),
                        "message": _(
                            "Há itens com operação própria. Confira as operações "
                            "e os CFOPs de cada item antes de emitir."
                        ),
                        "type": "notification",
                    }
                }
            return
        for line in lines:
            self._br_operation_sync_line(line, self.fiscal_operation_id)

    @api.onchange("partner_id")
    def _onchange_br_sync_partner(self):
        if self._br_operation_sync_allowed() and self.partner_id:
            self.l10n_br_sync_last_operation_id = self.fiscal_operation_id
            for line in self._br_operation_sync_lines():
                self._br_operation_sync_line(
                    line, line.fiscal_operation_id or self.fiscal_operation_id
                )

    def _br_operation_sync_values(self, vals):
        """Prepare one balanced write, or return None to keep the standard path."""
        operation = vals.get("fiscal_operation_id")
        partner = vals.get("partner_id")
        if not self._br_operation_sync_allowed():
            return None
        lines = self._br_operation_sync_lines()
        changes = {}
        if (
            operation
            and operation != self.fiscal_operation_id.id
            and lines.fiscal_operation_id == self.fiscal_operation_id
        ):
            changes["fiscal_operation_id"] = operation
        if partner and partner != self.partner_id.id:
            changes["proxy_partner_id"] = partner
        if not changes or not lines:
            return None

        # Do not reinsert removed lines or supersede explicit item commands.
        updates = {line.id: changes.copy() for line in lines}
        for key in ("invoice_line_ids", "line_ids"):
            for cmd in vals.get(key) or ():
                if cmd[0] == Command.CLEAR:
                    return None
                if cmd[0] == Command.SET:
                    updates = {i: updates[i] for i in cmd[2] if i in updates}
                if cmd[0] in (Command.DELETE, Command.UNLINK):
                    updates.pop(cmd[1], None)
                if cmd[0] == Command.UPDATE and cmd[1] in updates:
                    for field in cmd[2]:
                        updates[cmd[1]].pop(field, None)
        key = "line_ids" if vals.get("line_ids") else "invoice_line_ids"
        extra = [Command.update(i, data) for i, data in updates.items() if data]
        if not extra:
            return vals.copy()
        return dict(vals, **{key: list(vals.get(key) or ()) + extra})

    def write(self, vals):
        if (
            not (vals.get("partner_id") or vals.get("fiscal_operation_id"))
            or vals.get("state", "draft") != "draft"
            or vals.get("imported_document")
            or vals.get("state_edoc") not in (None, False, "em_digitacao")
        ):
            return super().write(vals)
        regular = self
        for move in self:
            prepared = move._br_operation_sync_values(vals)
            if prepared is not None:
                super(AccountMove, move).write(prepared)
                doc = move.fiscal_document_id
                if doc and doc._br_operation_sync_outgoing_draft():
                    # OCA only watches links to installments. A remap can
                    # change their amounts without replacing any lines.
                    self.env.add_to_compute(doc._fields["nfe40_dup"], doc)
                regular -= move
        return super(AccountMove, regular).write(vals) if regular else True
