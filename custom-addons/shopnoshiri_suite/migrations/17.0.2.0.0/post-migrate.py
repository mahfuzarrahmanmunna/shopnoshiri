import base64

from odoo import SUPERUSER_ID, api
from odoo.tools import file_open


def migrate(cr, version):
    """New logo and brand colours, and the saree shop's own words."""
    env = api.Environment(cr, SUPERUSER_ID, {})
    logo, icon = (base64.b64encode(file_open('shopnoshiri_suite/static/description/%s.png' % n, 'rb').read()) for n in ('logo', 'icon'))
    env['res.company'].search([], limit=1).write({'logo': logo, 'primary_color': '#B82339', 'secondary_color': '#1A1315'})
    w = env['website'].search([], limit=1)
    w.write({'logo': logo, 'favicon': icon, 'shop_ppg': 24, 'shop_ppr': 4, 'social_facebook': 'https://www.facebook.com/Shopnoshiribd01',
             'product_page_image_layout': 'grid', 'product_page_grid_columns': 2, 'product_page_image_width': '66_pc',
             'sn_hero_text': w._fields['sn_hero_text'].default(w)})
