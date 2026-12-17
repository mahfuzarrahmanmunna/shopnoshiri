{
    'name': 'Shopnoshiri Debrand',
    'version': '17.0.1.0.0',
    'summary': 'Shows "System" and the shop logo wherever the software would show its vendor name or logo; errors read "System Error"',
    'description': """
Every word "Odoo" a person can see is shown as "System": browser tab, dialogs,
settings, field labels and help, menus, website, portal, emails, POS.
"Powered by" lines and vendor links (documentation, support, account) are removed.
Technical names (the python package, URLs, module names) are not touched.
""",
    'category': 'Hidden',
    'license': 'LGPL-3',
    'author': 'Shopnoshiri',
    'depends': ['shopnoshiri_suite', 'mail_bot', 'auth_signup', 'portal', 'website', 'point_of_sale'],
    'data': [
        'views/templates.xml',
        'data/data.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'shopnoshiri_debrand/static/src/terms.js',
            'shopnoshiri_debrand/static/src/errors.js',
            'shopnoshiri_debrand/static/src/backend/*',
        ],
        'web.assets_frontend': [
            'shopnoshiri_debrand/static/src/terms.js',
            'shopnoshiri_debrand/static/src/errors.js',
        ],
        'point_of_sale._assets_pos': [
            'shopnoshiri_debrand/static/src/terms.js',
            'shopnoshiri_debrand/static/src/errors.js',
            'shopnoshiri_debrand/static/src/pos/*',
        ],
    },
    'auto_install': False,
}
