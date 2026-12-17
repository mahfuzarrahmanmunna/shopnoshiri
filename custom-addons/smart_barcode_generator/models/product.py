from odoo import api, fields, models, _
from odoo.exceptions import UserError


class ProductProduct(models.Model):
    _inherit = 'product.product'

    def _smart_generate_missing(self):
        # Serialize generator calls and refresh cached values after waiting.
        self.env.cr.execute('SELECT pg_advisory_xact_lock(%s)', [173928461])
        self.invalidate_recordset(['barcode'])
        products = self.with_context(active_test=False).sudo()
        for product in self:
            if product.barcode:
                continue
            for attempt in range(1000):
                base = self.env['ir.sequence'].sudo().next_by_code('smart.product.barcode')
                if not base or len(base) != 12 or not base.isdigit():
                    raise UserError(_('Barcode sequence must produce 12 digits.'))
                check = (-sum(int(c) * (1 if i % 2 == 0 else 3)
                              for i, c in enumerate(base))) % 10
                barcode = base + str(check)
                if not products.search_count([('barcode', '=', barcode)]) and not self.env['product.packaging'].sudo().search_count([('barcode', '=', barcode)]):
                    product.write({'barcode': barcode})
                    break
            else:
                raise UserError(_('Unable to allocate a unique barcode.'))
        return True

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        if self.env['ir.config_parameter'].sudo().get_param('smart_barcode_generator.auto_create', 'False') == 'True':
            records._smart_generate_missing()
        return records

    def action_smart_generate_barcodes(self):
        self._smart_generate_missing()
        return {'type': 'ir.actions.client', 'tag': 'display_notification',
                'params': {'title': _('Barcodes ready'), 'message': _('Missing barcodes generated; existing values preserved.'), 'type': 'success', 'next': {'type': 'ir.actions.act_window_close'}}}


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    def action_smart_generate_barcodes(self):
        return self.with_context(active_test=False).mapped('product_variant_ids').action_smart_generate_barcodes()


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    smart_barcode_auto_create = fields.Boolean(string='Automatically assign product barcodes', config_parameter='smart_barcode_generator.auto_create')
