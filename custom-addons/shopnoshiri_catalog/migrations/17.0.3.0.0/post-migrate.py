from odoo import SUPERUSER_ID, api
from odoo.addons.shopnoshiri_catalog.catalogue import load_bangla, sync, translate_menu


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    sync(env)
    translate_menu(env)
    load_bangla(env)
