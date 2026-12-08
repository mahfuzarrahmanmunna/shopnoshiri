from odoo import api, fields, models

TEXT = [  # (field, label, default)
    ('sn_name_bn', 'Bangla wordmark', 'স্বপ্নসিঁড়ি'),
    ('sn_announcement', 'Announcement bar', False),
    ('sn_hero_text', 'Homepage introduction', 'Rajshahi silk, Tangail muslin and batik cotton, worked in block print, nakshi and kantha stitch.'),
    ('sn_hotline', 'Hotline', False),
    ('sn_whatsapp', 'WhatsApp number', False),
    ('sn_address', 'Shop address', False),
    ('sn_hours', 'Opening hours', False),
]


class Website(models.Model):
    _inherit = 'website'

    sn_name_bn = fields.Char(TEXT[0][1], default=TEXT[0][2], translate=False)
    sn_announcement = fields.Char(TEXT[1][1], translate=True)
    sn_hero_text = fields.Char(TEXT[2][1], default=TEXT[2][2], translate=True)
    sn_hotline = fields.Char(TEXT[3][1])
    sn_whatsapp = fields.Char(TEXT[4][1], help='International format without +, for example 8801XXXXXXXXX')
    sn_address = fields.Char(TEXT[5][1], translate=True)
    sn_hours = fields.Char(TEXT[6][1], translate=True)
    sn_return_days = fields.Integer('Return window (days)', default=0)

    def _sn_messenger(self):
        """The Messenger link of the Facebook page saved in the website's social media settings."""
        page = (self.social_facebook or '').split('?')[0].rstrip('/').rpartition('/')[2]
        return page and 'https://m.me/' + page

    def _sn_carrier(self, key):
        return self.env.ref('shopnoshiri_suite.carrier_%s' % key, raise_if_not_found=False)


BILINGUAL = ('sn_hero_text', 'sn_announcement', 'sn_address', 'sn_hours')


class Settings(models.TransientModel):
    _inherit = 'res.config.settings'

    sn_facebook = fields.Char(related='website_id.social_facebook', readonly=False)
    sn_hotline = fields.Char(related='website_id.sn_hotline', readonly=False)
    sn_whatsapp = fields.Char(related='website_id.sn_whatsapp', readonly=False)
    # website texts, one box per language
    sn_hero_text = fields.Char('Homepage introduction')
    sn_hero_text_bn = fields.Char('Homepage introduction (Bangla)')
    sn_announcement = fields.Char('Announcement bar')
    sn_announcement_bn = fields.Char('Announcement bar (Bangla)')
    sn_address = fields.Char('Shop address')
    sn_address_bn = fields.Char('Shop address (Bangla)')
    sn_hours = fields.Char('Opening hours')
    sn_hours_bn = fields.Char('Opening hours (Bangla)')
    sn_return_days = fields.Integer(related='website_id.sn_return_days', readonly=False)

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
        site = self.env['website'].get_current_website()
        for f in BILINGUAL:
            res.update({f: site.with_context(lang='en_US')[f], f + '_bn': site.with_context(lang='bn_BD')[f]})
        return res

    def set_values(self):
        super().set_values()
        site = self.website_id or self.env['website'].get_current_website()
        for f in BILINGUAL:
            for lang, value in (('en_US', self[f]), ('bn_BD', self[f + '_bn'] or self[f])):
                if (site.with_context(lang=lang)[f] or '') != (value or ''):
                    site.with_context(lang=lang)[f] = value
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
