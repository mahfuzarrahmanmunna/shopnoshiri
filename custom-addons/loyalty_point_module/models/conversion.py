from odoo import api, fields, models, _
from odoo.exceptions import UserError, AccessError
from odoo.tools.float_utils import float_compare
import math


class LoyaltyConversionLog(models.Model):
    _name = 'loyalty.point.conversion.log'
    _description = 'Loyalty Point Conversion History'
    _order = 'id desc'

    partner_id = fields.Many2one('res.partner', required=True, readonly=True)
    company_id = fields.Many2one('res.company', required=True, readonly=True)
    source_card_id = fields.Many2one('loyalty.card', required=True, readonly=True, ondelete='restrict')
    wallet_card_id = fields.Many2one('loyalty.card', required=True, readonly=True, ondelete='restrict')
    points = fields.Integer(required=True, readonly=True)
    currency_id = fields.Many2one('res.currency', required=True, readonly=True)
    amount = fields.Monetary(required=True, readonly=True)
    rate = fields.Float(readonly=True, digits=(16, 6))
    operator_id = fields.Many2one('res.users', readonly=True)


class LoyaltyConversion(models.TransientModel):
    _name = 'loyalty.point.conversion'
    _description = 'Convert Loyalty Points to eWallet'

    card_id = fields.Many2one('loyalty.card', required=True, domain="[('program_id.program_type', '=', 'loyalty'), ('partner_id', '!=', False)]")
    points = fields.Integer(required=True, default=100)
    available_points = fields.Float(related='card_id.points', readonly=True)
    rate = fields.Float(related='card_id.program_id.point_conversion_rate', readonly=True)
    amount = fields.Float(compute='_compute_amount')

    @api.depends('points', 'rate')
    def _compute_amount(self):
        for rec in self:
            rec.amount = rec.points * rec.rate

    def action_convert(self):
        self.ensure_one()
        if not self.env.user.has_group('sales_team.group_sale_manager'):
            raise AccessError(_('Only sales managers may convert points.'))
        if self.points < self.card_id.program_id.point_minimum_redeem:
            raise UserError(_('A minimum of %s loyalty points is required.') % self.card_id.program_id.point_minimum_redeem)
        card = self.card_id
        card.check_access_rights('write')
        card.check_access_rule('write')
        program = card.program_id
        target = program.point_wallet_program_id
        company = self.env.company
        if not program.point_conversion_enabled or program.program_type != 'loyalty' or not target or target.program_type != 'ewallet':
            raise UserError(_('Configure an enabled loyalty program and target eWallet first.'))
        if program.company_id != company or target.company_id != company:
            raise UserError(_('Both programs must belong to the current company.'))
        if not program.active or not target.active or not card.partner_id:
            raise UserError(_('Active programs and a registered customer are required.'))
        if program.currency_id != target.currency_id or target.currency_id != company.currency_id:
            raise UserError(_('Program and company currencies must match.'))
        rate = program.point_conversion_rate
        if not math.isfinite(rate) or rate <= 0:
            raise UserError(_('Conversion rate must be positive.'))
        today = fields.Date.context_today(self)
        if card.expiration_date and card.expiration_date < today:
            raise UserError(_('The loyalty card has expired.'))
        # Serialize conversions for the same customer within the company.
        self.env.cr.execute('SELECT pg_advisory_xact_lock(%s, %s)', (company.id, card.partner_id.id))
        self.env.cr.execute('SELECT id FROM loyalty_card WHERE id = %s FOR UPDATE', (card.id,))
        card.invalidate_recordset(['points'])
        if float_compare(card.points, self.points, precision_digits=6) < 0:
            raise UserError(_('Insufficient loyalty points.'))
        amount = company.currency_id.round(self.points * rate)
        if amount <= 0:
            raise UserError(_('Converted amount must be positive.'))
        # Issue a separate native eWallet card for each conversion; avoid overwriting existing cards.
        wallet = self.env['loyalty.card'].create({'program_id': target.id, 'partner_id': card.partner_id.id, 'points': amount})
        card.write({'points': card.points - self.points})
        self.env['loyalty.point.conversion.log'].sudo().create({'partner_id': card.partner_id.id, 'company_id': company.id, 'source_card_id': card.id, 'wallet_card_id': wallet.id, 'points': self.points, 'amount': amount, 'currency_id': company.currency_id.id, 'rate': rate, 'operator_id': self.env.uid})
        return {'type': 'ir.actions.act_window_close'}
