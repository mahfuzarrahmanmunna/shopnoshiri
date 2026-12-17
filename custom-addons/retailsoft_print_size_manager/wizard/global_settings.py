import json
from odoo import api, fields, models, _
from odoo.exceptions import AccessError, ValidationError

LABEL = dict(width=50, height=30, margin=2, barcode_height=10, font_size=8, show_name=True, show_price=True)
POS = dict(rs_custom_receipt=True, rs_receipt_width=80, rs_receipt_height=0, rs_receipt_margin=2)

class GlobalSettings(models.TransientModel):
    _name = 'rs.global.print.settings'
    _description = 'Global Print Settings'
    width = fields.Float(required=True)
    height = fields.Float(required=True)
    margin = fields.Float()
    barcode_height = fields.Float(required=True)
    font_size = fields.Float(required=True)
    show_name = fields.Boolean()
    show_price = fields.Boolean()
    rs_custom_receipt = fields.Boolean()
    rs_receipt_width = fields.Float(required=True)
    rs_receipt_height = fields.Float()
    rs_receipt_margin = fields.Float()

    @api.model
    def _label_values(self):
        raw = json.loads(self.env['ir.config_parameter'].sudo().get_param('rs_print.label_defaults', '{}'))
        return {k: raw.get(k,v) for k,v in LABEL.items()}

    @api.model
    def default_get(self, names):
        vals = super().default_get(names)
        raw = json.loads(self.env['ir.config_parameter'].sudo().get_param('rs_print.pos_defaults', '{}'))
        vals.update({k:v for k,v in dict(self._label_values(), **{k:raw.get(k,v) for k,v in POS.items()}).items() if k in names})
        return vals

    def action_save(self):
        self.ensure_one()
        if not self.env.user.has_group('base.group_system'):
            raise AccessError(_('Only administrators may change settings.'))
        if not (15 <= self.width <= 210 and 15 <= self.height <= 297 and 0 <= self.margin <= 10 and 3 <= self.barcode_height <= 100 and 5 <= self.font_size <= 24 and self.width-2*self.margin >= 10 and self.height-2*self.margin >= self.barcode_height+self.font_size*.353*(1+self.show_name+self.show_price)+2):
            raise ValidationError(_('Invalid label dimensions.'))
        if not (30 <= self.rs_receipt_width <= 220 and 0 <= self.rs_receipt_height <= 1000 and 0 <= self.rs_receipt_margin <= 10 and 2*self.rs_receipt_margin < self.rs_receipt_width):
            raise ValidationError(_('Invalid receipt dimensions.'))
        params = self.env['ir.config_parameter'].sudo()
        params.set_param('rs_print.label_defaults', json.dumps({k:self[k] for k in LABEL}))
        params.set_param('rs_print.pos_defaults', json.dumps({k:self[k] for k in POS}))
        return {'type':'ir.actions.act_window_close'}
