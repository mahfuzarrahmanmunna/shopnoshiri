import base64
from pathlib import Path

from odoo import SUPERUSER_ID, api


def _get_default_product_image():
    image_path = Path(__file__).resolve().parent / "static" / "img" / "default_product.webp"
    return base64.b64encode(image_path.read_bytes())


def post_init_hook(*args):
    """Backfill existing product templates without an image."""
    if len(args) == 1 and hasattr(args[0], "cr"):
        env = args[0]
    elif len(args) == 2:
        cr, _registry = args
        env = api.Environment(cr, SUPERUSER_ID, {})
    else:
        raise TypeError("Unsupported Odoo post_init_hook arguments")

    default_image = _get_default_product_image()
    products_without_image = env["product.template"].with_context(active_test=False).search([
        ("image_1920", "=", False),
    ])
    if products_without_image:
        products_without_image.write({"image_1920": default_image})
