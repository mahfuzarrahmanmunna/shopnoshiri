{
    'name': 'POS Load Order Extension',
    'version': '1.0',
    'author': 'TCS',
    'category': 'Point of Sale',
    'summary': 'Handle click events and restrict load order button for basic-rights users',
    'depends': ['point_of_sale'],
    'data': [],
    'assets': {
        'point_of_sale._assets_pos': [
            'pos_order_extension/static/src/xml/ticket_screen_inherit.xml',
            'pos_order_extension/static/src/js/orders_screen_inherit.js',
            'pos_order_extension/static/src/js/order_model.js',
            'pos_order_extension/static/src/js/print_bill_patch.js',
            'pos_order_extension/static/src/js/actionpad_widget_patch.js',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
}