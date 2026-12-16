# Copyright 2026 SOLOZ
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from math import isfinite

from odoo import models
from odoo.tools.float_utils import float_compare


_QUANTITY_FIELDS = ("product_uom_qty", "fiscal_quantity")
_QUANTITY_CONTEXT_FIELDS = frozenset(
    (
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
    )
)


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    def _l10n_br_without_redundant_quantities(self, vals):
        """Ignore only a complete group of unchanged quotation quantities.

        Float serialization can resend 119 as 119.00000000000001. Even though
        the stored quantity is unchanged, writing it schedules price_unit's
        compute and can replace a negotiated price with the catalog price.
        Fiscal quantity must be considered too because it feeds fiscal totals.
        """
        quantities = [name for name in _QUANTITY_FIELDS if name in vals]
        if (
            not self
            or not quantities
            or _QUANTITY_CONTEXT_FIELDS.intersection(vals)
            or any(
                not isinstance(line.id, int)
                or line.display_type
                or line.order_id.state not in ("draft", "sent")
                for line in self
            )
        ):
            return vals

        for name in quantities:
            value = vals[name]
            digits = self._fields[name].get_digits(self.env)
            # Leave unsupported/invalid input to the usual ORM validation.
            if not digits or not isinstance(value, (int, float)) or not isfinite(value):
                return vals
            if any(
                float_compare(line[name], value, precision_digits=digits[1]) != 0
                for line in self
            ):
                # Keep explicit fiscal overrides when another quantity changes,
                # and preserve normal batch semantics for heterogeneous lines.
                return vals

        return {name: value for name, value in vals.items() if name not in quantities}

    def write(self, vals):
        # Normalize each actual write, after preceding x2many commands have run.
        # Even an empty payload goes through super() and its access checks.
        return super().write(self._l10n_br_without_redundant_quantities(vals))
