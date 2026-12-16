# Copyright 2026 SOLOZ
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from copy import deepcopy

from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestSaleOrderLineRedundantQuantity(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))
        precision = cls.env["decimal.precision"].search(
            [("name", "=", "Product Unit of Measure")], limit=1
        )
        precision.write({"digits": 5})
        cls.company = cls.env.company
        state = cls.env.ref("base.state_br_sp")
        cls.company.write(
            {"country_id": state.country_id.id, "state_id": state.id}
        )
        cls.partner = cls.env["res.partner"].create(
            {
                "name": "Test quantity regression customer",
                "country_id": state.country_id.id,
                "state_id": state.id,
                "ind_ie_dest": "9",
                "ind_final": "1",
            }
        )
        cls.pricelist = cls.env["product.pricelist"].create(
            {
                "name": "Test quantity regression pricelist",
                "currency_id": cls.company.currency_id.id,
            }
        )
        cls.unit = cls.env["uom.uom"].create(
            {
                "name": "Test quantity regression unit",
                "category_id": cls.env.ref("uom.product_uom_categ_unit").id,
                "uom_type": "bigger",
                "factor": 1.0,
                "rounding": 0.01,
            }
        )
        cls.product = cls.env["product.product"].create(
            {
                "name": "Test quantity regression service",
                "type": "service",
                "list_price": 1.0,
                "uom_id": cls.unit.id,
                "uom_po_id": cls.unit.id,
                "taxes_id": [(5, 0, 0)],
            }
        )
        cls.fiscal_operation = cls.env.ref("l10n_br_fiscal.fo_venda")
        cls.fiscal_operation_line = cls.env.ref("l10n_br_fiscal.fo_venda_venda")

    def setUp(self):
        super().setUp()
        self.order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "partner_invoice_id": self.partner.id,
                "partner_shipping_id": self.partner.id,
                "company_id": self.company.id,
                "pricelist_id": self.pricelist.id,
                "fiscal_operation_id": self.fiscal_operation.id,
                "commitment_date": "2026-09-18 12:00:00",
            }
        )

    def _new_line(self, quantity=119.0, price=139.0, **extra):
        values = {
            "order_id": self.order.id,
            "name": self.product.name,
            "product_id": self.product.id,
            "product_uom": self.product.uom_id.id,
            "product_uom_qty": quantity,
            "fiscal_operation_id": self.fiscal_operation.id,
            "fiscal_operation_line_id": self.fiscal_operation_line.id,
        }
        if price is not None:
            values["price_unit"] = price
        values.update(extra)
        line = self.env["sale.order.line"].create(values)
        self._reload(line)
        return line

    def _reload(self, lines):
        # The reported error starts with a stored exact quantity being loaded,
        # then sent back by the web client with a floating-point tail.
        self.env.flush_all()
        lines.invalidate_recordset()

    def _assert_quantities(self, line, commercial, fiscal=None):
        self.assertAlmostEqual(line.product_uom_qty, commercial, places=5)
        self.assertAlmostEqual(
            line.fiscal_quantity, commercial if fiscal is None else fiscal, places=5
        )

    def test_serialized_quantities_keep_negotiated_price(self):
        for quantity, serialized in (
            (119.0, 119.00000000000001),
            (12.0, 12.000000000000002),
        ):
            for names in (
                ("product_uom_qty",),
                ("fiscal_quantity",),
                ("product_uom_qty", "fiscal_quantity"),
            ):
                with self.subTest(quantity=quantity, fields=names):
                    line = self._new_line(quantity=quantity)
                    self.assertEqual(line.price_unit, 139.0)
                    vals = {name: serialized for name in names}
                    original = deepcopy(vals)
                    line.write(vals)
                    self._reload(line)
                    self.assertEqual(vals, original)
                    self.assertEqual(line.price_unit, 139.0)
                    self._assert_quantities(line, quantity)

    def test_exact_redundant_quantities_keep_negotiated_price(self):
        line = self._new_line()
        line.write({"product_uom_qty": 119.0, "fiscal_quantity": 119.0})
        self._reload(line)
        self.assertEqual(line.price_unit, 139.0)
        self._assert_quantities(line, 119.0)

    def test_field_precision_keeps_a_real_fifth_decimal_change(self):
        line = self._new_line()
        self.assertEqual(line._fields["product_uom_qty"].get_digits(self.env)[1], 5)
        self.assertGreater(self.product.uom_id.rounding, 0.00001)
        line.write({"product_uom_qty": 119.00001})
        self._reload(line)
        self._assert_quantities(line, 119.00001)
        self.assertEqual(line.price_unit, 1.0)

    def test_real_commercial_quantity_change_recomputes_catalog_price(self):
        line = self._new_line()
        line.write({"product_uom_qty": 120.0})
        self._reload(line)
        self._assert_quantities(line, 120.0)
        self.assertEqual(line.price_unit, 1.0)

    def test_real_fiscal_quantity_override_is_written(self):
        line = self._new_line()
        line.write({"fiscal_quantity": 120.0})
        self._reload(line)
        self._assert_quantities(line, 119.0, fiscal=120.0)

    def test_real_fiscal_fifth_decimal_change_is_written(self):
        line = self._new_line()
        self.assertEqual(line._fields["fiscal_quantity"].get_digits(self.env)[1], 5)
        line.write({"fiscal_quantity": 119.00001})
        self._reload(line)
        self._assert_quantities(line, 119.0, fiscal=119.00001)

    def test_commercial_change_keeps_explicit_old_fiscal_quantity(self):
        line = self._new_line()
        vals = {"product_uom_qty": 120.0, "fiscal_quantity": 119.0}
        self.assertIs(line._l10n_br_without_redundant_quantities(vals), vals)
        line.write(vals)
        self._reload(line)
        self._assert_quantities(line, 120.0, fiscal=119.0)
        self.assertEqual(line.price_unit, 1.0)

    def test_fiscal_change_keeps_explicit_old_commercial_quantity(self):
        line = self._new_line()
        vals = {"product_uom_qty": 119.0, "fiscal_quantity": 120.0}
        self.assertIs(line._l10n_br_without_redundant_quantities(vals), vals)
        line.write(vals)
        self._reload(line)
        self._assert_quantities(line, 119.0, fiscal=120.0)
        # Keeping the complete payload preserves the standard recompute here.
        self.assertEqual(line.price_unit, 1.0)

    def test_equal_quantity_batch_keeps_each_negotiated_price(self):
        first = self._new_line(price=139.0)
        second = self._new_line(price=149.0)
        lines = first | second
        lines.write(
            {
                "product_uom_qty": 119.00000000000001,
                "fiscal_quantity": 119.00000000000001,
            }
        )
        self._reload(lines)
        self.assertEqual(lines.mapped("price_unit"), [139.0, 149.0])
        for line in lines:
            self._assert_quantities(line, 119.0)

    def test_heterogeneous_batch_keeps_standard_batch_semantics(self):
        first = self._new_line(quantity=119.0, price=139.0)
        second = self._new_line(quantity=120.0, price=149.0)
        lines = first | second
        vals = {
            "product_uom_qty": 119.00000000000001,
            "fiscal_quantity": 119.00000000000001,
        }
        self.assertIs(lines._l10n_br_without_redundant_quantities(vals), vals)
        lines.write(vals)
        self._reload(lines)
        self.assertEqual(lines.mapped("price_unit"), [1.0, 1.0])
        for line in lines:
            self._assert_quantities(line, 119.0)

    def test_repeated_parent_commands_compare_with_current_quantity(self):
        line = self._new_line()
        self.order.write(
            {
                "order_line": [
                    (1, line.id, {"product_uom_qty": 120.0}),
                    (1, line.id, {"product_uom_qty": 119.0}),
                ]
            }
        )
        self._reload(line)
        self._assert_quantities(line, 119.0)
        self.assertEqual(line.price_unit, 1.0)

    def test_parent_date_with_serialized_quantities_keeps_price(self):
        line = self._new_line()
        self.order.write(
            {
                "commitment_date": "2026-09-19 12:00:00",
                "order_line": [
                    (
                        1,
                        line.id,
                        {
                            "product_uom_qty": 119.00000000000001,
                            "fiscal_quantity": 119.00000000000001,
                        },
                    )
                ],
            }
        )
        self._reload(line)
        self.assertEqual(line.price_unit, 139.0)
        self._assert_quantities(line, 119.0)

    def test_explicit_price_is_respected(self):
        line = self._new_line()
        line.write(
            {
                "product_uom_qty": 119.00000000000001,
                "fiscal_quantity": 119.00000000000001,
                "price_unit": 155.0,
            }
        )
        self._reload(line)
        self.assertEqual(line.price_unit, 155.0)
        self._assert_quantities(line, 119.0)

    def test_create_keeps_explicit_price_and_computes_missing_price(self):
        negotiated = self._new_line()
        catalog = self._new_line(price=None)
        self.assertEqual(negotiated.price_unit, 139.0)
        self.assertEqual(catalog.price_unit, 1.0)

    def test_context_changes_are_passed_through_intact(self):
        line = self._new_line()
        # Each key can change the meaning of a quantity or an explicit price.
        # Values are deliberately not written: this tests the guard contract.
        for name in (
            "product_id",
            "product_template_id",
            "product_no_variant_attribute_value_ids",
            "product_custom_attribute_value_ids",
            "product_uom",
            "uom_id",
            "uot_id",
            "product_packaging_id",
            "product_packaging_qty",
            "price_unit",
            "fiscal_price",
            "quantity",
            "order_id",
            "display_type",
            "state",
        ):
            with self.subTest(field=name):
                vals = {
                    "product_uom_qty": 119.00000000000001,
                    "fiscal_quantity": 119.00000000000001,
                    name: False,
                }
                before = deepcopy(vals)
                self.assertIs(line._l10n_br_without_redundant_quantities(vals), vals)
                self.assertEqual(vals, before)

    def test_only_quotation_states_normalize_quantities(self):
        line = self._new_line()
        for state in ("draft", "sent", "sale", "done", "cancel"):
            with self.subTest(state=state):
                # Set up each state without confirming an order for a dummy
                # customer.
                self.order.with_context(check_exception=False).write({"state": state})
                vals = {"product_uom_qty": 119.00000000000001}
                normalized = line._l10n_br_without_redundant_quantities(vals)
                if state in ("draft", "sent"):
                    self.assertEqual(normalized, {})
                else:
                    self.assertIs(normalized, vals)

    def test_normalizing_preserves_input_and_other_updates(self):
        line = self._new_line()
        vals = {
            "product_uom_qty": 119.00000000000001,
            "fiscal_quantity": 119.00000000000001,
            "name": "Revised commercial description",
        }
        before = deepcopy(vals)
        normalized = line._l10n_br_without_redundant_quantities(vals)
        self.assertEqual(normalized, {"name": vals["name"]})
        self.assertIsNot(normalized, vals)
        self.assertEqual(vals, before)
        line.write(vals)
        self._reload(line)
        self.assertEqual(line.name, before["name"])
        self.assertEqual(line.price_unit, 139.0)
        self.assertEqual(vals, before)

    def test_empty_and_virtual_recordsets_are_passed_through(self):
        vals = {"product_uom_qty": 119.00000000000001}
        lines = self.env["sale.order.line"]
        self.assertIs(lines._l10n_br_without_redundant_quantities(vals), vals)
        virtual = lines.new({"product_uom_qty": 119.0})
        self.assertIs(virtual._l10n_br_without_redundant_quantities(vals), vals)

    def test_non_quantity_and_unsupported_values_are_passed_through(self):
        line = self._new_line()
        no_quantity = {"name": "Ordinary description change"}
        self.assertIs(
            line._l10n_br_without_redundant_quantities(no_quantity), no_quantity
        )
        for value in ("119", None, float("inf"), float("-inf"), float("nan")):
            with self.subTest(value=value):
                vals = {"product_uom_qty": value}
                self.assertIs(line._l10n_br_without_redundant_quantities(vals), vals)

    def test_section_line_is_passed_through(self):
        section = self.env["sale.order.line"].create(
            {
                "order_id": self.order.id,
                "name": "Section",
                "display_type": "line_section",
            }
        )
        vals = {"product_uom_qty": 0.0}
        self.assertIs(section._l10n_br_without_redundant_quantities(vals), vals)
