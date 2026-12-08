from odoo import api, fields, models

TEXT = [  # (field, label, default)
    ('sn_name_bn', 'Bangla wordmark', 'স্বপ্নসিঁড়ি'),
    ('sn_announcement', 'Announcement bar', False),
    ('sn_hero_text', 'Homepage introduction', 'Pottery, cane, brass and cloth for the home you keep picturing.'),
    ('sn_hotline', 'Hotline', False),
    ('sn_whatsapp', 'WhatsApp number', False),
    ('sn_address', 'Shop address', False),
    ('sn_hours', 'Opening hours', False),
]


class Website(models.Model):
    _inherit = 'website'

    sn_name_bn = fields.Char(TEXT[0][1], default=TEXT[0][2], translate=False)
    sn_announcement = fields.Char(TEXT[1][1])
    sn_hero_text = fields.Char(TEXT[2][1], default=TEXT[2][2])
    sn_hotline = fields.Char(TEXT[3][1])
    sn_whatsapp = fields.Char(TEXT[4][1], help='International format without +, for example 8801XXXXXXXXX')
    sn_address = fields.Char(TEXT[5][1])
    sn_hours = fields.Char(TEXT[6][1])
    sn_return_days = fields.Integer('Return window (days)', default=0)
    sn_3d = fields.Boolean('3D staircase', default=True)
    sn_smooth = fields.Boolean('Smooth scrolling', default=True)
    sn_wipe = fields.Boolean('Page transitions', default=True)

    def _sn_carrier(self, key):
        return self.env.ref('shopnoshiri_suite.carrier_%s' % key, raise_if_not_found=False)


class Settings(models.TransientModel):
    _inherit = 'res.config.settings'

    sn_name_bn = fields.Char(related='website_id.sn_name_bn', readonly=False)
    sn_announcement = fields.Char(related='website_id.sn_announcement', readonly=False)
    sn_hero_text = fields.Char(related='website_id.sn_hero_text', readonly=False)
    sn_hotline = fields.Char(related='website_id.sn_hotline', readonly=False)
    sn_whatsapp = fields.Char(related='website_id.sn_whatsapp', readonly=False)
    sn_address = fields.Char(related='website_id.sn_address', readonly=False)
    sn_hours = fields.Char(related='website_id.sn_hours', readonly=False)
    sn_return_days = fields.Integer(related='website_id.sn_return_days', readonly=False)
    sn_3d = fields.Boolean(related='website_id.sn_3d', readonly=False)
    sn_smooth = fields.Boolean(related='website_id.sn_smooth', readonly=False)
    sn_wipe = fields.Boolean(related='website_id.sn_wipe', readonly=False)

    sn_ship_dhaka = fields.Float('Inside Dhaka')
    sn_ship_outside = fields.Float('Outside Dhaka')
    sn_free_over = fields.Float('Free delivery from', help='0 turns free delivery off')
    sn_cod = fields.Boolean('Cash on delivery')
    sn_bkash = fields.Char('bKash number')
    sn_nagad = fields.Char('Nagad number')
    sn_receipt_header = fields.Text('Receipt header')
    sn_receipt_footer = fields.Text('Receipt footer')

    @api.model
    def get_values(self):
        res = super().get_values()
        ref = lambda x: self.env.ref('shopnoshiri_suite.' + x, raise_if_not_found=False)
        dhaka, outside, cod = ref('carrier_dhaka'), ref('carrier_outside'), ref('provider_cod')
        pos = self.env['pos.config'].search([('company_id', '=', self.env.company.id)], limit=1)
        icp = self.env['ir.config_parameter'].sudo()
        res.update(
            sn_ship_dhaka=dhaka.fixed_price if dhaka else 0, sn_ship_outside=outside.fixed_price if outside else 0,
            sn_free_over=dhaka.amount if dhaka and dhaka.free_over else 0,
            sn_cod=bool(cod and cod.sudo().state == 'enabled'),
            sn_bkash=icp.get_param('shopnoshiri.bkash'), sn_nagad=icp.get_param('shopnoshiri.nagad'),
            sn_receipt_header=pos.receipt_header, sn_receipt_footer=pos.receipt_footer)
        return res

    def set_values(self):
        super().set_values()
        ref = lambda x: self.env.ref('shopnoshiri_suite.' + x, raise_if_not_found=False)
        for key, price in (('dhaka', self.sn_ship_dhaka), ('outside', self.sn_ship_outside)):
            if carrier := ref('carrier_' + key):
                vals = {'fixed_price': price, 'free_over': self.sn_free_over > 0, 'amount': self.sn_free_over}
                # only touch what changed: carriers can be customised elsewhere too
                vals = {k: v for k, v in vals.items() if carrier[k] != v}
                if vals:
                    carrier.write(vals)
        for pos in self.env['pos.config'].search([('company_id', '=', self.env.company.id)], limit=1):
            vals = {'receipt_header': self.sn_receipt_header, 'receipt_footer': self.sn_receipt_footer}
            vals = {k: v for k, v in vals.items() if (pos[k] or '') != (v or '')}
            if vals:
                pos.write({'is_header_or_footer': True, **vals})
        self.env['shopnoshiri.setup']._set_payments(self.sn_cod, self.sn_bkash, self.sn_nagad)
