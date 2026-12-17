# -*- coding: utf-8 -*-
from odoo import fields, models


class PosOrder(models.Model):
    _inherit = 'pos.order'

    is_merged = fields.Boolean(string='Merged receipt', readonly=True)
    merged_order_ids = fields.Many2many(
        comodel_name='pos.order',
        relation='pos_order_merge_rel',
        column1='merge_id',
        column2='order_id',
        string='Source orders',
        readonly=True,
    )
    merged_into_order_id = fields.Many2one(
        comodel_name='pos.order',
        string='Merged into',
        readonly=True,
        ondelete='restrict',
    )