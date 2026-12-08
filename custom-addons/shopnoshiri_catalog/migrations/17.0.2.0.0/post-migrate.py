from odoo import SUPERUSER_ID, api
from odoo.addons.shopnoshiri_catalog.catalogue import build_menu, retire_placeholders, sync


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    retire_placeholders(env)
    sync(env)
    build_menu(env)
