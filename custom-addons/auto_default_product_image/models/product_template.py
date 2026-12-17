import base64
from pathlib import Path

from odoo import api, models


def _get_default_product_image():
    image_path = Path(__file__).resolve().parents[1] / "static" / "img" / "default_product.webp"
    return base64.b64encode(image_path.read_bytes())


class ProductTemplate(models.Model):
    _inherit = "product.template"

    @api.model_create_multi
    def create(self, vals_list):
        default_image = _get_default_product_image()
        for vals in vals_list:
            # Keep any image explicitly supplied during product creation.
            if not vals.get("image_1920"):
                vals["image_1920"] = default_image
        return super().create(vals_list)

    def write(self, vals):
        vals = dict(vals)
        if "image_1920" in vals and not vals["image_1920"]:
            vals["image_1920"] = _get_default_product_image()
        return super().write(vals)
