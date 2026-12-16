# Copyright 2026 Soloz Industrial
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import Command, fields
from odoo.tests import TransactionCase, tagged
from odoo.tests.common import Form


@tagged("post_install", "-at_install")
class TestInvoiceOperationSync(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        br = cls.env.ref("base.br")
        sp = cls.env.ref("base.state_br_sp")
        rj = cls.env.ref("base.state_br_rj")
        if cls.company.country_id != br or not cls.company.state_id:
            cls.company.write({"country_id": br.id, "state_id": sp.id})
        other = rj if cls.company.state_id == sp else sp
        cls.customer, cls.remote = cls.env["res.partner"].create(
            [
                {
                    "name": "Sync / " + state.code,
                    "country_id": br.id,
                    "state_id": state.id,
                    "ind_ie_dest": "1",
                    "ind_final": "0",
                }
                for state in (cls.company.state_id, other)
            ]
        )
        cls.product = cls.env["product.product"].create(
            {
                "name": "Test fiscal sync",
                "type": "consu",
                "fiscal_type": "04",
                "tax_icms_or_issqn": "icms",
            }
        )
        cls.sale = cls.env.ref("l10n_br_fiscal.fo_venda")
        cls.gift = cls.env.ref("l10n_br_fiscal.fo_bonificacao")

    def _draft(self, **vals):
        return self.env["account.move"].new(
            {
                "company_id": self.company,
                "currency_id": self.company.currency_id,
                "move_type": "out_invoice",
                "invoice_date": fields.Date.today(),
                "state": "draft",
                "state_edoc": "em_digitacao",
                "partner_id": self.customer,
                "fiscal_operation_id": self.sale,
                "l10n_br_sync_last_operation_id": self.sale,
                "ind_final": "0",
                "invoice_line_ids": [self._item(self.sale)],
                **vals,
            }
        )

    def _item(self, operation):
        # A new nested line has no delegated fiscal record in the form payload.
        return Command.create(
            {
                "display_type": "product",
                "product_id": self.product.id,
                "quantity": 1,
                "price_unit": 100,
                "proxy_product_id": self.product.id,
                "proxy_quantity": 1,
                "proxy_price_unit": 100,
                "proxy_company_id": self.company.id,
                "proxy_partner_id": self.customer.id,
                "fiscal_document_line_id": False,
                "fiscal_operation_id": operation.id,
                "ind_final": "0",
            }
        )

    def test_round_trip_before_first_save(self):
        move = self._draft()
        line = move.invoice_line_ids
        for op in (self.gift, self.sale):
            move.fiscal_operation_id = op
            move._onchange_br_sync_operation()
            self.assertEqual(line.fiscal_operation_id, op)
            self.assertEqual(line.fiscal_operation_line_id.fiscal_operation_id, op)
            self.assertTrue(line.cfop_id)
            self.assertEqual(
                line.cfop_id, line.fiscal_operation_line_id.cfop_internal_id
            )
            self.assertEqual(line.price_unit, 100)

    def test_partner_change_preserves_item_operations(self):
        move = self._draft(
            invoice_line_ids=[self._item(self.sale), self._item(self.gift)]
        )
        move.partner_id = self.remote
        move._onchange_br_sync_partner()
        for item, op in zip(move.invoice_line_ids, (self.sale, self.gift)):
            self.assertEqual(item.fiscal_operation_id, op)
            self.assertEqual(item.fiscal_document_line_id.partner_id, self.remote)
            self.assertTrue(item.cfop_id)
            self.assertEqual(
                item.cfop_id, item.fiscal_operation_line_id.cfop_external_id
            )

    def test_mixed_header_does_not_flatten_lines(self):
        move = self._draft(
            invoice_line_ids=[self._item(self.sale), self._item(self.gift)]
        )
        for op in (self.gift, self.sale):
            move.fiscal_operation_id = op
            move._onchange_br_sync_operation()
            self.assertEqual(
                move.invoice_line_ids.fiscal_operation_id, self.sale | self.gift
            )

    def test_override_and_note(self):
        move = self._draft(
            invoice_line_ids=[
                self._item(self.gift),
                Command.create({"display_type": "line_note", "name": "Nota"}),
            ]
        )
        move.fiscal_operation_id = self.env.ref("l10n_br_fiscal.fo_simples_remessa")
        move._onchange_br_sync_operation()
        self.assertEqual(move.invoice_line_ids[0].fiscal_operation_id, self.gift)
        self.assertFalse(move.invoice_line_ids[1].fiscal_operation_id)

    def test_no_sync_during_import(self):
        move = self._draft().with_context(force_fiscal_amount_recompute=True)
        move.fiscal_operation_id = self.gift
        move._onchange_br_sync_operation()
        self.assertEqual(move.invoice_line_ids.fiscal_operation_id, self.sale)

    def test_partner_then_operation_uses_new_destination(self):
        move = self._draft()
        move.partner_id = self.remote
        move._onchange_br_sync_partner()
        move.fiscal_operation_id = self.gift
        move._onchange_br_sync_operation()
        item = move.invoice_line_ids
        self.assertEqual(item.fiscal_operation_line_id.fiscal_operation_id, self.gift)
        self.assertEqual(item.cfop_id, item.fiscal_operation_line_id.cfop_external_id)
        self.assertEqual(item.fiscal_document_line_id.partner_id, self.remote)

    def test_protected_documents(self):
        for values in (
            {"state": "posted"},
            {"state": "cancel"},
            {"state_edoc": "autorizada"},
            {"imported_document": True},
            {"move_type": "entry"},
        ):
            with self.subTest(**values):
                move = self._draft(**values)
                move.fiscal_operation_id = self.gift
                move.partner_id = self.remote
                move._onchange_br_sync_operation()
                move._onchange_br_sync_partner()
                self.assertEqual(move.invoice_line_ids.fiscal_operation_id, self.sale)
                self.assertEqual(move.invoice_line_ids.proxy_partner_id, self.customer)

    def test_saved_installments_do_not_survive_a_gift(self):
        doc_type = self.env.ref("l10n_br_fiscal.document_55")
        series = doc_type.get_document_serie(self.company, self.sale)
        if not series:
            self.skipTest("Requires a configured NF-e series for the test company")
        term = self.env["account.payment.term"].create(
            {
                "name": "Sync 30/70",
                "line_ids": [
                    Command.create({"value": "percent", "value_amount": 30, "days": 0}),
                    Command.create({"value": "balance", "days": 60}),
                ],
            }
        )
        form = Form(
            self.env["account.move"].with_context(default_move_type="out_invoice")
        )
        form.partner_id = self.customer
        form.document_type_id = doc_type
        form.fiscal_operation_id = self.sale
        form.document_serie_id = series
        form.invoice_date = fields.Date.today()
        form.invoice_payment_term_id = term
        with form.invoice_line_ids.new() as line:
            line.product_id = self.product
            line.quantity = 1
            line.price_unit = 100
        invoice = form.save()
        doc = invoice.fiscal_document_id
        self.assertEqual(len(doc.nfe40_dup), 2)
        invoice.write({"fiscal_operation_id": self.gift.id})
        self.env.flush_all()
        self.env.invalidate_all()
        self.assertEqual(invoice.invoice_line_ids.fiscal_operation_id, self.gift)
        self.assertEqual(invoice.amount_residual, 0)
        self.assertFalse(doc.nfe40_dup)
        invoice.write({"fiscal_operation_id": self.sale.id})
        self.assertEqual(len(doc.nfe40_dup), 2)
        self.assertEqual(invoice.state, "draft")
