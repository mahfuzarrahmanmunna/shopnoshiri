from odoo import api, fields, models, _
from odoo.exceptions import ValidationError

class PosConfig(models.Model):
    _inherit = 'pos.config'
    rs_custom_receipt = fields.Boolean(string='Custom receipt size')
    rs_receipt_width = fields.Float(string='Receipt width (mm)', default=80)
    rs_receipt_height = fields.Float(string='Minimum receipt height (mm)', default=0)
    rs_receipt_margin = fields.Float(string='Receipt padding (mm)', default=2)

    @api.constrains('rs_receipt_width','rs_receipt_height','rs_receipt_margin')
    def _check_rs_size(self):
        for rec in self:
            if not 30 <= rec.rs_receipt_width <= 220 or not 0 <= rec.rs_receipt_height <= 1000 or not 0 <= rec.rs_receipt_margin <= 10 or rec.rs_receipt_margin * 2 >= rec.rs_receipt_width:
                raise ValidationError(_('Receipt dimensions are outside supported limits.'))

class PosSession(models.Model):
    _inherit = 'pos.session'
    def _loader_params_pos_config(self):
        res = super()._loader_params_pos_config()
        fields_list = res['search_params'].get('fields')
        if fields_list:
            for field in ['rs_custom_receipt','rs_receipt_width','rs_receipt_height','rs_receipt_margin']:
                if field not in fields_list:
                    fields_list.append(field)
        return res

    def _get_pos_ui_pos_config(self, params):
        import json
        result = super()._get_pos_ui_pos_config(params)
        raw = self.env['ir.config_parameter'].sudo().get_param('rs_print.pos_defaults', '{}')
        result.update(json.loads(raw))
        return result
