
from collections import defaultdict

from odoo import models, _
from odoo.exceptions import ValidationError


def prepare_quantity_map(quantities):

    result = {}

    for product_id, qty in quantities.items():

        if qty <= 0:
            continue

        count = round(qty)

        if abs(qty - count) > 0.000001:
            raise ValidationError(_(
                "Fractional quantities require manual label printing."
            ))

        result[str(product_id)] = int(count)

    if not result:
        raise ValidationError(_("No positive quantities to print."))

    if sum(result.values()) > 2000:
        raise ValidationError(_("Maximum 2000 labels per print job."))

    return result


def print_quantity_labels(env, quantities):

    quantity_map = prepare_quantity_map(quantities)

    products = env["product.product"].browse(
        [int(pid) for pid in quantity_map]
    ).exists()

    products.check_access_rights("read")
    products.check_access_rule("read")

    wizard = env["rs.label.print.wizard"].create({
        "product_ids": [(6, 0, products.ids)],
        "quantity": 1,
        "quantity_map": quantity_map,
        **env["rs.global.print.settings"]._label_values(),
    })

    return wizard.action_print()


class PurchaseOrder(models.Model):

    _inherit = "purchase.order"

    def action_print_purchase_barcodes(self):

        self.check_access_rights("read")
        self.check_access_rule("read")

        quantities = defaultdict(float)

        for order in self:

            if order.state == "cancel":
                raise ValidationError(_(
                    "Cannot print labels for a cancelled purchase."
                ))

            for line in order.order_line:

                if (
                    line.display_type
                    or not line.product_id
                    or line.product_id.type == "service"
                    or line.product_qty <= 0
                ):
                    continue

                qty = line.product_uom._compute_quantity(
                    line.product_qty,
                    line.product_id.uom_id,
                    round=False,
                )

                quantities[line.product_id.id] += qty

        return print_quantity_labels(
            self.env,
            quantities
        )


class ProductLabelLayout(models.TransientModel):

    _inherit = "product.label.layout"

    def process(self):

        self.ensure_one()

        if self.move_ids:

            quantities = defaultdict(float)

            moves = self.move_ids.filtered(
                lambda m: m.state != "cancel"
            )

            moves.check_access_rights("read")
            moves.check_access_rule("read")

            for move in moves:

                qty = (
                    move.quantity
                    if move.state == "done"
                    else move.product_uom_qty
                )

                qty = move.product_uom._compute_quantity(
                    qty,
                    move.product_id.uom_id,
                    round=False,
                )

                if qty > 0:
                    quantities[move.product_id.id] += qty

            return print_quantity_labels(
                self.env,
                quantities
            )

        products = (
            self.product_ids
            or self.product_tmpl_ids.product_variant_ids
        )

        if not products:
            return super().process()

        wizard = self.env["rs.label.print.wizard"].create({
            "product_ids": [(6, 0, products.ids)],
            "quantity": self.custom_quantity,
            **self.env["rs.global.print.settings"]._label_values(),
        })

        return wizard.action_print()

