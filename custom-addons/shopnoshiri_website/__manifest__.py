{
    'name': 'Shopnoshiri Storefront',
    'version': '17.0.3.0.0',
    'summary': 'The saree storefront on top of Odoo eCommerce',
    'category': 'Website',
    'license': 'LGPL-3',
    'author': 'Shopnoshiri',
    'depends': ['shopnoshiri_suite'],
    'data': ['views/layout.xml', 'views/home.xml', 'views/shop.xml', 'views/product_backend.xml', 'data/data.xml'],
    'post_init_hook': 'post_init',
}
