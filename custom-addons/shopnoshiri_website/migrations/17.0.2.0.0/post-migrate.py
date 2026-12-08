from odoo import SUPERUSER_ID, api
from odoo.addons.shopnoshiri_website import set_views


def migrate(cr, version):
    set_views(api.Environment(cr, SUPERUSER_ID, {}))
