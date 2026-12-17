{
    'name': 'POS Keyboard Shortcut',
    'version': '1.0',
    'category': 'Point of Sale',
    "author": "TCS",
    'summary': 'Trigger POS Pay button on Enter key press',
    'description': """
        This module adds functionality to trigger the POS Pay button when the Enter key is pressed.
    """,
    'depends': ['point_of_sale'],
    'data': [],
    'assets': {
        'point_of_sale._assets_pos': [
            'pos_keyboard_shortcut/static/src/js/enter_payment.js',
            'pos_keyboard_shortcut/static/src/xml/enter_payment.xml',
        ],
    },
    'installable': True,
    'auto_install': False,
}