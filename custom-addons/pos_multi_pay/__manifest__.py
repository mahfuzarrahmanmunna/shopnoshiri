# -*- coding: utf-8 -*-
{
    'name': 'POS Multi Pay & Merge Receipt',
    'version': '17.0.1.0.0',
    'category': 'Point of Sale',
    'summary': 'Pay several POS orders at once and print one merged receipt',
    'description': """
        Back-office:
        – tick any number of paid POS orders
        – Action → “Pay selected orders”
        – choose journal / reference
        – module creates ONE payment and ONE merged pos.order
        – prints ONE receipt covering all tickets

        Front-end (POS):
        - Select multiple ongoing orders in TicketScreen
        - Merge them into one order and proceed to payment
        - Merged receipt is generated after payment
    """,
    'author': 'TCS',
    'website': '',
    'license': 'LGPL-3',
    'depends': ['point_of_sale', 'account'],
    'data': [
        'security/ir.model.access.csv',
        'views/multi_pay_wizard.xml',
        'views/pos_order.xml',
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            'pos_multi_pay/static/src/js/ticket_screen.js',
            'pos_multi_pay/static/src/xml/ticket_screen.xml',
        ],
    },
    'installable': True,
    'application': False,
}