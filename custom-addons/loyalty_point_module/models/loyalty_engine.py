from odoo import api, fields, models, _
from odoo.exceptions import UserError
from odoo.tools.float_utils import float_compare


class LoyaltyProgram(models.Model):
    _inherit = 'loyalty.program'

    point_earning_enabled = fields.Boolean(string='Enable Custom Point Earning', default=False)
    point_amount_per_unit = fields.Monetary(
        string='Purchase Amount per Point', currency_field='currency_id', default=100.0,
        help='The customer earns one point for each complete amount of this value paid.')
    point_validity_days = fields.Integer(string='Point Validity (Days)', default=365)
    point_minimum_redeem = fields.Integer(string='Minimum Redemption Points', default=100)
    point_conversion_enabled = fields.Boolean(string='Allow Point-to-Wallet Conversion')
    point_conversion_rate = fields.Float(
        string='Wallet Value per Point', default=1.0, digits=(16, 6),
        help='Currency amount credited to the eWallet for each redeemed point.')
    point_wallet_program_id = fields.Many2one(
        'loyalty.program', string='Target eWallet Program',
        domain="[('program_type', '=', 'ewallet')]" )
    point_refund_reversal = fields.Boolean(string='Reverse Points on Refund', default=True)

    @api.constrains('point_amount_per_unit', 'point_validity_days', 'point_minimum_redeem', 'point_conversion_rate')
    def _check_point_settings(self):
        for program in self:
            if program.point_earning_enabled and program.point_amount_per_unit <= 0:
                raise UserError(_('Purchase amount per point must be greater than zero.'))
            if program.point_validity_days <= 0:
                raise UserError(_('Point validity must be greater than zero days.'))
            if program.point_minimum_redeem < 1:
                raise UserError(_('Minimum redemption points must be at least one.'))
            if program.point_conversion_enabled and program.point_conversion_rate <= 0:
                raise UserError(_('Wallet conversion rate must be greater than zero.'))


class LoyaltyPointLedger(models.Model):
    _name = 'loyalty.point.ledger'
    _description = 'Loyalty Point Ledger'
    _order = 'earned_at, id'
    _rec_name = 'reference'

    reference = fields.Char(required=True, index=True)
    event_type = fields.Selection([
        ('earn', 'Earned'),
        ('redeem', 'Redeemed'),
        ('expire', 'Expired'),
        ('refund', 'Refund Reversal'),
        ('adjustment', 'Manual Adjustment'),
    ], required=True, index=True)
    partner_id = fields.Many2one('res.partner', required=True, index=True, ondelete='restrict')
    company_id = fields.Many2one('res.company', required=True, index=True)
    program_id = fields.Many2one('loyalty.program', required=True, ondelete='restrict')
    card_id = fields.Many2one('loyalty.card', required=True, index=True, ondelete='restrict')
    source_model = fields.Char(index=True)
    source_res_id = fields.Integer(index=True)
    source_key = fields.Char(index=True)
    earned_at = fields.Datetime(default=fields.Datetime.now, required=True, index=True)
    expiry_date = fields.Date(index=True)
    points = fields.Integer(required=True, help='Positive for earned points; negative for reversals.')
    remaining_points = fields.Integer(default=0, help='Unspent points remaining in this earning batch.')
    amount = fields.Monetary(currency_field='currency_id')
    currency_id = fields.Many2one('res.currency', required=True)
    related_ledger_id = fields.Many2one('loyalty.point.ledger', ondelete='restrict')
    note = fields.Char()
    operator_id = fields.Many2one('res.users', default=lambda self: self.env.user)

    _sql_constraints = [
        ('source_key_unique', 'unique(source_key)', 'This loyalty source transaction has already been processed.'),
        ('remaining_nonnegative', 'check(remaining_points >= 0)', 'Remaining points cannot be negative.'),
    ]


class LoyaltyProgramPointMethods(models.Model):
    _inherit = 'loyalty.program'

    def _point_get_card(self, partner):
        self.ensure_one()
        card = self.env['loyalty.card'].search([
            ('program_id', '=', self.id), ('partner_id', '=', partner.id)
        ], order='id desc', limit=1)
        if not card:
            card = self.env['loyalty.card'].create({
                'program_id': self.id,
                'partner_id': partner.id,
                'points': 0,
            })
        return card

    def _point_award(self, partner, amount, currency, source_model, source_id, source_key, note=None):
        self.ensure_one()
        if not self.point_earning_enabled or not partner or amount <= 0:
            return 0
        company = self.company_id or self.env.company
        company_currency = company.currency_id
        if currency != company_currency:
            amount = currency._convert(amount, company_currency, company, fields.Date.context_today(self))
        points = int(amount // self.point_amount_per_unit)
        if points <= 0:
            return 0
        Ledger = self.env['loyalty.point.ledger'].sudo()
        if Ledger.search_count([('source_key', '=', source_key)]):
            return 0
        # Serialize first-card creation and point issuance for a customer/program.
        self.env.cr.execute('SELECT pg_advisory_xact_lock(%s, %s)', (self.id, partner.id))
        if Ledger.search_count([('source_key', '=', source_key)]):
            return 0
        card = self._point_get_card(partner)
        today = fields.Date.context_today(self)
        expiry = fields.Date.add(today, days=self.point_validity_days)
        card.with_context(skip_point_ledger_sync=True).write({'points': card.points + points})
        Ledger.create({
            'reference': source_key,
            'event_type': 'earn',
            'partner_id': partner.id,
            'company_id': company.id,
            'program_id': self.id,
            'card_id': card.id,
            'source_model': source_model,
            'source_res_id': source_id,
            'source_key': source_key,
            'earned_at': fields.Datetime.now(),
            'expiry_date': expiry,
            'points': points,
            'remaining_points': points,
            'amount': amount,
            'currency_id': company_currency.id,
            'note': note or _('Points earned from a paid purchase.'),
        })
        return points

    def _point_reverse_source(self, source_model, source_id, refund_amount, refund_currency, refund_key, note=None):
        self.ensure_one()
        if not self.point_refund_reversal or refund_amount <= 0:
            return 0
        company = self.company_id or self.env.company
        company_currency = company.currency_id
        if refund_currency != company_currency:
            refund_amount = refund_currency._convert(refund_amount, company_currency, company, fields.Date.context_today(self))
        original = self.env['loyalty.point.ledger'].sudo().search([
            ('source_model', '=', source_model), ('source_res_id', '=', source_id),
            ('event_type', '=', 'earn'), ('program_id', '=', self.id)
        ], order='id asc', limit=1)
        if not original:
            return 0
        if self.env['loyalty.point.ledger'].sudo().search_count([('source_key', '=', refund_key)]):
            return 0
        if original.amount <= 0:
            return 0
        prior_refunds = self.env['loyalty.point.ledger'].sudo().search([
            ('related_ledger_id', '=', original.id), ('event_type', '=', 'refund')
        ])
        cumulative_refund_amount = sum(prior_refunds.mapped('amount')) + refund_amount
        target_reversed = min(original.points, int((cumulative_refund_amount / original.amount) * original.points))
        already_reversed = -sum(prior_refunds.mapped('points'))
        requested = max(0, target_reversed - already_reversed)
        if requested <= 0:
            return 0
        self.env.cr.execute('SELECT pg_advisory_xact_lock(%s, %s)', (self.id, original.partner_id.id))
        # Reverse the unspent part of the original batch first. Points already spent are recorded
        # as an unrecovered refund reversal and do not create a negative native loyalty-card balance.
        available = original.remaining_points
        to_remove = min(available, requested)
        if to_remove:
            original.write({'remaining_points': available - to_remove})
            original.card_id.with_context(skip_point_ledger_sync=True).write({
                'points': max(0, original.card_id.points - to_remove)
            })
        self.env['loyalty.point.ledger'].sudo().create({
            'reference': refund_key,
            'event_type': 'refund',
            'partner_id': original.partner_id.id,
            'company_id': company.id,
            'program_id': self.id,
            'card_id': original.card_id.id,
            'source_model': 'refund:' + source_model,
            'source_res_id': source_id,
            'source_key': refund_key,
            'points': -requested,
            'remaining_points': 0,
            'amount': refund_amount,
            'currency_id': company_currency.id,
            'related_ledger_id': original.id,
            'note': note or _('Points reversed for a customer refund. Requested: %s; removed from unspent balance: %s') % (requested, to_remove),
        })
        return requested


class LoyaltyCard(models.Model):
    _inherit = 'loyalty.card'

    def write(self, vals):
        if 'points' not in vals or self.env.context.get('skip_point_ledger_sync'):
            return super().write(vals)
        for card in self:
            new_points = vals['points']
            if float_compare(new_points, card.points, precision_digits=6) < 0:
                reduction = int(round(card.points - new_points))
                minimum = card.program_id.point_minimum_redeem if 'point_minimum_redeem' in card.program_id._fields else 1
                if reduction < minimum:
                    raise UserError(_('A minimum of %s points is required for redemption.') % minimum)
                self.env.cr.execute('SELECT pg_advisory_xact_lock(%s, %s)', (card.program_id.id, card.partner_id.id or 0))
                batches = self.env['loyalty.point.ledger'].sudo().search([
                    ('card_id', '=', card.id), ('event_type', '=', 'earn'),
                    ('remaining_points', '>', 0), ('expiry_date', '>=', fields.Date.context_today(self))
                ], order='expiry_date asc, earned_at asc, id asc')
                available = sum(batches.mapped('remaining_points'))
                # Legacy/native points without a corresponding ledger are not blocked; only track
                # the portion represented by our managed earning batches.
                consume = min(reduction, available)
                remaining = consume
                for batch in batches:
                    if not remaining:
                        break
                    take = min(batch.remaining_points, remaining)
                    batch.write({'remaining_points': batch.remaining_points - take})
                    remaining -= take
                if consume:
                    self.env['loyalty.point.ledger'].sudo().create({
                        'reference': _('Redemption on card %s') % card.code,
                        'event_type': 'redeem', 'partner_id': card.partner_id.id,
                        'company_id': card.program_id.company_id.id or self.env.company.id,
                        'program_id': card.program_id.id, 'card_id': card.id,
                        'source_key': False, 'points': -consume, 'remaining_points': 0,
                        'amount': 0, 'currency_id': card.program_id.currency_id.id or self.env.company.currency_id.id,
                        'note': _('FIFO point consumption from native loyalty redemption.'),
                    })
        return super().write(vals)


class AccountMove(models.Model):
    _inherit = 'account.move'

    def action_post(self):
        result = super().action_post()
        refunds = self.filtered(lambda m: m.move_type == 'out_refund' and m.state == 'posted')
        for refund in refunds:
            original = refund.reversed_entry_id
            if not original or not original.invoice_line_ids.sale_line_ids.order_id:
                continue
            program = self.env['loyalty.program'].search([
                ('point_earning_enabled', '=', True), ('program_type', '=', 'loyalty'),
                ('active', '=', True), '|', ('company_id', '=', refund.company_id.id), ('company_id', '=', False)
            ], limit=1)
            if program:
                program._point_reverse_source(
                    'account.move', original.id, refund.amount_total, refund.currency_id,
                    'sale_invoice_refund_%s' % refund.id,
                    _('Posted customer credit note %s') % refund.name,
                )
        return result


class PosOrder(models.Model):
    _inherit = 'pos.order'

    @api.model_create_multi
    def create(self, vals_list):
        orders = super().create(vals_list)
        orders._point_process_paid_orders()
        return orders

    def write(self, vals):
        result = super().write(vals)
        self._point_process_paid_orders()
        return result

    def _point_process_paid_orders(self):
        paid_orders = self.filtered(lambda o: o.state in ('paid', 'done', 'invoiced') and o.partner_id)
        for order in paid_orders:
            program = self.env['loyalty.program'].search([
                ('point_earning_enabled', '=', True), ('program_type', '=', 'loyalty'),
                ('active', '=', True), '|', ('company_id', '=', order.company_id.id), ('company_id', '=', False)
            ], limit=1)
            if not program:
                continue
            refund_lines = order.lines.filtered(lambda line: getattr(line, 'refunded_orderline_id', False))
            if refund_lines:
                by_original = {}
                for line in refund_lines:
                    original_order = line.refunded_orderline_id.order_id
                    by_original[original_order] = by_original.get(original_order, 0.0) + abs(line.price_subtotal_incl)
                for original_order, refund_amount in by_original.items():
                    currency = original_order.currency_id if 'currency_id' in original_order._fields else original_order.company_id.currency_id
                    program._point_reverse_source(
                        'pos.order', original_order.id, refund_amount, currency,
                        'pos_order_refund_%s_%s' % (order.id, original_order.id),
                        _('POS refund %s against %s') % (order.name, original_order.name),
                    )
                continue
            amount = order.amount_total
            currency = order.currency_id if 'currency_id' in order._fields else order.company_id.currency_id
            program._point_award(
                order.partner_id.commercial_partner_id, amount, currency,
                'pos.order', order.id, 'pos_order_%s_earn' % order.id,
                _('Paid POS order %s') % order.name,
            )


class LoyaltyPointLedgerCron(models.Model):
    _inherit = 'loyalty.point.ledger'

    @api.model
    def _cron_process_paid_sales_invoices(self):
        # The scheduled processor avoids side effects inside Odoo's computed payment_state
        # method. Paid invoices are picked up on the next run and source_key makes it idempotent.
        processed_ids = set(self.env['loyalty.point.ledger'].sudo().search([
            ('source_model', '=', 'account.move'), ('event_type', '=', 'earn')
        ]).mapped('source_res_id'))
        domain = [
            ('move_type', '=', 'out_invoice'), ('state', '=', 'posted'),
            ('payment_state', '=', 'paid'),
        ]
        if processed_ids:
            domain.append(('id', 'not in', list(processed_ids)))
        invoices = self.env['account.move'].search(domain, order='id asc', limit=500)
        for move in invoices:
            if 'pos_order_ids' in move._fields and move.pos_order_ids:
                continue
            if not move.invoice_line_ids.sale_line_ids.order_id:
                continue
            program = self.env['loyalty.program'].search([
                ('point_earning_enabled', '=', True), ('program_type', '=', 'loyalty'),
                ('active', '=', True), '|', ('company_id', '=', move.company_id.id), ('company_id', '=', False)
            ], limit=1)
            if program:
                program._point_award(
                    move.partner_id.commercial_partner_id, move.amount_total, move.currency_id,
                    'account.move', move.id, 'sale_invoice_%s_earn' % move.id,
                    _('Fully paid sales invoice %s') % move.name,
                )
        return True

    @api.model
    def _cron_expire_points(self):
        today = fields.Date.context_today(self)
        batches = self.env['loyalty.point.ledger'].sudo().search([
            ('event_type', '=', 'earn'), ('remaining_points', '>', 0), ('expiry_date', '<', today)
        ], order='expiry_date asc, id asc')
        for batch in batches:
            self.env.cr.execute('SELECT pg_advisory_xact_lock(%s, %s)', (batch.program_id.id, batch.partner_id.id))
            batch.invalidate_recordset(['remaining_points'])
            expired = batch.remaining_points
            if expired <= 0:
                continue
            batch.write({'remaining_points': 0})
            card = batch.card_id
            card.invalidate_recordset(['points'])
            card.with_context(skip_point_ledger_sync=True).write({'points': max(0, card.points - expired)})
            self.env['loyalty.point.ledger'].sudo().create({
                'reference': _('Expiry: %s') % batch.reference,
                'event_type': 'expire', 'partner_id': batch.partner_id.id,
                'company_id': batch.company_id.id, 'program_id': batch.program_id.id,
                'card_id': card.id, 'source_model': 'loyalty.point.ledger',
                'source_res_id': batch.id, 'source_key': 'expiry_%s' % batch.id,
                'points': -expired, 'remaining_points': 0, 'amount': 0,
                'currency_id': batch.currency_id.id, 'related_ledger_id': batch.id,
                'note': _('Unredeemed points expired after the configured validity period.'),
            })
        return True
