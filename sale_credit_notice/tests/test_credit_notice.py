# Copyright 2026 Soloz
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import Command, fields
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestSaleCreditNotice(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.currency = cls.company.currency_id
        cls.customer = cls.env["res.partner"].create(
            {"name": "Credit notice test", "is_company": True}
        )
        cls.contact = cls.env["res.partner"].create(
            {"name": "Test contact", "parent_id": cls.customer.id}
        )
        cls.journal = cls.env["account.journal"].create(
            {"type": "general", "code": "TCN16", "name": "Credit notice test"}
        )
        cls.receivable, cls.counterpart = cls.env["account.account"].create(
            [
                {
                    "name": "Test receivable",
                    "code": "TCN1601",
                    "account_type": "asset_receivable",
                    "reconcile": True,
                },
                {
                    "name": "Test counterpart",
                    "code": "TCN1602",
                    "account_type": "asset_current",
                },
            ]
        )

    def _order(self, partner):
        return self.env["sale.order"].new(
            {
                "partner_id": partner,
                "company_id": self.company,
                "currency_id": self.currency,
            }
        )

    def _entry(self, amount, posted=True):
        move = self.env["account.move"].create(
            {
                "move_type": "entry",
                "journal_id": self.journal.id,
                "date": fields.Date.today(),
                "line_ids": [
                    Command.create(
                        {
                            "account_id": self.receivable.id,
                            "partner_id": self.customer.id,
                            "balance": -amount,
                        }
                    ),
                    Command.create(
                        {"account_id": self.counterpart.id, "balance": amount}
                    ),
                ],
            }
        )
        if posted:
            move.action_post()
        return move.line_ids.filtered(lambda line: line.account_id == self.receivable)

    def test_unallocated_credits_of_commercial_partner(self):
        first = self._entry(100)
        second = self._entry(50)
        debit = self._entry(-100)
        self._entry(20, posted=False)
        order = self._order(self.contact)
        self.assertTrue(order.partner_has_outstanding_credit)
        self.assertEqual(order.partner_outstanding_credit_count, 2)
        self.assertEqual(order.partner_outstanding_credit_amount, 150)
        self.assertFalse(first.reconciled or second.reconciled)
        self.assertEqual(order.amount_total, 0)
        (first | debit).reconcile()
        reopened = self._order(self.customer)
        self.assertEqual(reopened.partner_outstanding_credit_count, 1)
        self.assertEqual(reopened.partner_outstanding_credit_amount, 50)

    def test_no_credit_or_missing_partner(self):
        self._entry(-25)
        for partner in (self.customer, False):
            order = self._order(partner)
            self.assertFalse(order.partner_has_outstanding_credit)
            self.assertEqual(order.partner_outstanding_credit_count, 0)
            self.assertEqual(order.partner_outstanding_credit_amount, 0)

    def test_same_currency_uses_residual_currency(self):
        order = self._order(self.customer)
        line = self.env["account.move.line"].new(
            {"currency_id": self.currency, "amount_residual_currency": -37.50}
        )
        self.assertEqual(order._get_outstanding_credit_line_amount(line), 37.50)
