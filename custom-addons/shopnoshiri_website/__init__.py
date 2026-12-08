from . import controllers, models


def post_init(env):
    w = env['website'].search([], limit=1)
    w.homepage_url = '/welcome'
    for key, active in (('website.header_visibility_standard', False), ('website.footer_no_copyright', True), ('website_sale.products_thumb_4_5', True),
                        ('website_sale.add_grid_or_list_option', False), ('website_sale.filter_products_price', False),
                        ('website_sale.product_custom_text', False)):  # its stock text promises a 30-day guarantee nobody agreed to
        env['ir.ui.view'].with_context(active_test=False, website_id=w.id).search([('key', '=', key)]).write({'active': active})
    Menu = env['website.menu']
    top = w.menu_id
    top.child_id.filtered(lambda m: m.url == '/').unlink()
    Menu.search([('url', '=', '/shop'), ('website_id', '=', w.id)])[1:].unlink()
    if not top.child_id.filtered(lambda m: m.url == '/delivery'):
        Menu.create({'name': 'Delivery', 'url': '/delivery', 'parent_id': top.id, 'website_id': w.id, 'sequence': 45})
    top.child_id.filtered(lambda m: m.url == '/shop').sequence = 5
