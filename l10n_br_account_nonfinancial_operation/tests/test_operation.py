# Copyright 2026 Soloz Industrial
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html
from odoo import Command, fields
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestNonfinancialOperation(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        ref = cls.env.ref
        cls.sale = ref("l10n_br_fiscal.fo_venda")
        cls.gift = ref("l10n_br_fiscal.fo_bonificacao")
        cls.sale.deductible_taxes = False
        cls.gift.deductible_taxes = True
        cls.cfop = ref("l10n_br_fiscal.cfop_5101")
        cls.free_cfop = ref("l10n_br_fiscal.cfop_5910")
        cls.rule = ref("l10n_br_fiscal.fo_venda_venda")
        cls.no_amount = cls.rule.copy(
            {"name": "Test: no financial effect", "add_to_amount": False}
        )

    def _move(self, header, **values):
        return self.env["account.move"].new(
            dict(
                company_id=self.env.company,
                currency_id=self.env.company.currency_id,
                move_type="out_invoice",
                direction_sign=-1,
                fiscal_operation_id=header,
                invoice_date=fields.Date.today(),
                state="draft",
                **values,
            )
        )

    def _sync(self, header, operation, cfop, rule=None):
        lines = self.env["account.move.line"]
        container = {"records": lines}
        with lines._sync_invoice(container):
            line = lines.new(
                {
                    "move_id": self._move(header),
                    "company_id": self.env.company,
                    "currency_id": self.env.company.currency_id,
                    "company_currency_id": self.env.company.currency_id,
                    "currency_rate": 1.0,
                    "display_type": "product",
                    "price_subtotal": 200.0,
                    "balance": 0.0,
                    "amount_currency": 0.0,
                    "fiscal_operation_id": operation,
                    "fiscal_operation_line_id": (rule or self.rule).id,
                    "cfop_id": cfop,
                    "amount_tax_included": 52.66,
                    "amount_tax_not_included": 0.0,
                    "amount_tax_withholding": 0.0,
                    "fiscal_amount_total": 200.0,
                    "tax_ids": [Command.create({"name": "Included tax"})],
                }
            )
            container["records"] = line
        self.assertEqual(line.balance, line.amount_currency)
        return line

    def test_gift_in_sale_has_no_receivable(self):
        line = self._sync(self.sale, self.gift, self.free_cfop)
        self.assertEqual(line.balance, 0)
        self.assertEqual(line.fiscal_amount_total, 200)

    def test_sale_in_gift_uses_sale_taxes(self):
        line = self._sync(self.gift, self.sale, self.cfop)
        self.assertEqual(line.balance, -147.34)

    def test_no_item_operation_falls_back_to_header(self):
        self.assertEqual(self._sync(self.sale, False, self.cfop).balance, -147.34)

    def test_operation_can_exclude_a_financial_cfop(self):
        line = self._sync(self.sale, self.sale, self.cfop, self.no_amount)
        # Non-deductible taxes still need a balancing counterpart.
        self.assertAlmostEqual(line.balance, 52.66, places=2)

    def test_explicit_currency_amount_is_preserved(self):
        line = self._sync(self.sale, self.gift, self.free_cfop)
        with line._sync_invoice({"records": line}):
            line.amount_currency = -11.0
        self.assertEqual(line.amount_currency, -11.0)

    def test_payment_preview_excludes_only_the_blocked_line(self):
        term = self.env["account.payment.term"].create(
            {
                "name": "30/70",
                "line_ids": [
                    Command.create({"value": "percent", "value_amount": 30, "days": 0}),
                    Command.create({"value": "balance", "days": 60}),
                ],
            }
        )
        move = self._move(
            self.sale,
            invoice_payment_term_id=term,
            imported_document=False,
            invoice_line_ids=[
                Command.create(
                    {
                        "display_type": "product",
                        "price_subtotal": price,
                        "cfop_id": self.cfop.id,
                        "fiscal_operation_line_id": rule.id,
                        "currency_rate": 1.0,
                        "company_currency_id": self.env.company.currency_id.id,
                    }
                )
                for price, rule in [(100, self.rule), (200, self.no_amount)]
            ],
        )
        move._compute_needed_terms()
        for key in ("amount_currency", "balance"):
            amounts = sorted(v[key] for v in move.needed_terms.values())
            self.assertEqual(amounts, [30, 70])
