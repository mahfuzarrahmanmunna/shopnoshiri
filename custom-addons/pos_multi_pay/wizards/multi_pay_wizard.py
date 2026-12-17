# -*- coding: utf-8 -*-
from collections import defaultdict

from odoo import api, fields, models, _
from odoo.exceptions import UserError
from odoo.tools import float_compare
from odoo import Command


class PosMultiPayWizard(models.TransientModel):
    _name = 'pos.multi.pay.wizard'
    _description = 'Pay several POS orders at once'

    order_ids = fields.Many2many(
        'pos.order',
        string='Orders',
        domain=[('state', '=', 'paid'), ('merged_into_order_id', '=', False)],
    )
    currency_id = fields.Many2one(related='order_ids.currency_id', readonly=True)
    amount_total = fields.Monetary(string='Total to pay', compute='_compute_totals')
    journal_id = fields.Many2one(
        'account.journal',
        string='Payment journal',
        domain=[('type', 'in', ('cash', 'bank'))],
        required=True,
    )
    ref = fields.Char('Payment reference')

    @api.depends('order_ids')
    def _compute_totals(self):
        for w in self:
            w.amount_total = sum(w.order_ids.mapped('amount_total'))

    def action_pay(self):
        self.ensure_one()
        if not self.order_ids:
            raise UserError(_('Please select at least one order.'))

        # basic validation
        if len(self.order_ids.mapped('session_id')) > 1:
            raise UserError(_('All orders must belong to the same POS session.'))
        if len(self.order_ids.mapped('company_id')) > 1:
            raise UserError(_('All orders must belong to the same company.'))
        if any(o.merged_into_order_id for o in self.order_ids):
            raise UserError(_('One of the selected orders is already merged.'))

        session = self.order_ids[0].session_id
        currency = self.order_ids[0].currency_id

        # prepare merged lines
        def _key(line):
            return (line.product_id.id, tuple(line.tax_ids.ids), line.price_unit, line.discount)

        bucket = defaultdict(lambda: {'qty': 0, 'price_subtotal': 0})
        for order in self.order_ids:
            for line in order.lines:
                k = _key(line)
                bucket[k]['qty'] += line.qty
                bucket[k]['price_subtotal'] += line.price_subtotal

        merged_lines = []
        for (product_id, tax_ids, price_unit, discount), vals in bucket.items():
            merged_lines.append(Command.create({
                'product_id': product_id,
                'qty': vals['qty'],
                'price_unit': price_unit,
                'discount': discount,
                'tax_ids': [(6, 0, list(tax_ids))],
                'price_subtotal': vals['price_subtotal'],
                'price_subtotal_incl': vals['price_subtotal'],  # will be recomputed by onchange
            }))

        # create merged pos.order
        merged_order = self.env['pos.order'].create({
            'session_id': session.id,
            'is_merged': True,
            'merged_order_ids': [Command.set(self.order_ids.ids)],
            'lines': merged_lines,
            'amount_tax': sum(self.order_ids.mapped('amount_tax')),
            'amount_total': self.amount_total,
            'amount_paid': self.amount_total,
            'state': 'paid',
        })

        # create one account.payment
        partner = self.env['res.partner']._find_accounting_partner(self.order_ids[0].partner_id) \
                  if self.order_ids[0].partner_id else self.env.ref('base.public_partner')
        payment = self.env['account.payment'].create({
            'amount': self.amount_total,
            'journal_id': self.journal_id.id,
            'payment_type': 'inbound',
            'partner_type': 'customer',
            'partner_id': partner.id,
            'ref': self.ref or _('Merged payment for orders %s', ', '.join(self.order_ids.mapped('name'))),
        })
        payment.action_post()

        # reconcile receivable lines
        receivable_account = merged_order.account_move.line_ids.filtered(lambda l: l.account_id.user_type_id.type == 'receivable')
        for order in self.order_ids:
            receivable_account += order.account_move.line_ids.filtered(lambda l: l.account_id.user_type_id.type == 'receivable')
        receivable_account.reconcile()

        # mark source orders
        self.order_ids.write({'merged_into_order_id': merged_order.id})

        # open the merged receipt
        return merged_order.action_receipt()