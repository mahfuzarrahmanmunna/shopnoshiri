from . import controllers, models


def set_views(env):
    """Switch Odoo's optional shop layouts to the ones the storefront is designed around."""
    w = env['website'].search([], limit=1)
    for key, active in (('website.header_visibility_standard', False), ('website.footer_no_copyright', True), ('website_sale.products_thumb_4_5', False),
                        ('website_sale.products_thumb_2_3', True), ('website_sale.add_grid_or_list_option', False), ('website_sale.filter_products_price', False),
                        ('website_sale.products_attributes', False), ('website_sale.products_categories_top', False), ('website_sale.search', False),
                        ('website_sale.alternative_products', False), ('website_sale_comparison.add_to_compare', False), ('website_sale_comparison.product_add_to_compare', False),
                        ('website_sale_comparison.product_attributes_body', False),
                        ('website_sale.product_custom_text', False)):  # its stock text promises a 30-day guarantee nobody agreed to
        env['ir.ui.view'].with_context(active_test=False, website_id=w.id).search([('key', '=', key)]).write({'active': active})


def post_init(env):
    w = env['website'].search([], limit=1)
    w.homepage_url = '/welcome'
    set_views(env)
