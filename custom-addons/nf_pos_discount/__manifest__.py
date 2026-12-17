# -*- coding: utf-8 -*-
# Copyright (C) 2021-Today: Part of NextFlowIT.
# @author:  Part of NextFlowIT.

{
    'name': 'Point Of Sale Discount || Point of sale Amount/Percentage discount ',
    'summary': """ point of sale global discount line discount apply discount base on amount pos discount amount discount global discount price discount line price discount remove discount global auto calculate discount pos global discount pos line discount pos discount """,
    'author': 'Technocastles',
    "license": "OPL-1",
    'description': """ apply disocunt base on amount also apply global disocunt in point of sale. """,
    'category': "Point of sale",
    'website': '',
    'depends': ['point_of_sale', 'pos_discount'],
    'version': '17.0.1.1.0',
    'data': [
        'views/res_pos_config.xml',
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            'nf_pos_discount/static/src/global_discount.js',
            'nf_pos_discount/static/src/global_discount.xml',
        ],
    },
    "images": ["static/description/background.gif", ],
    'installable': True,
    'application': True,
     "price": 25.42,
    'auto_install': False,
    "currency": "EUR"
}
