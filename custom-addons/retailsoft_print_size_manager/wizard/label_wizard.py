import json
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError

class LabelWizard(models.TransientModel):
    _name = 'rs.label.print.wizard'
    _description = 'Custom product label printing'
    product_ids = fields.Many2many('product.product', required=True)
    width = fields.Float(default=50, required=True)
    height = fields.Float(default=30, required=True)
    margin = fields.Float(default=2, required=True)
    barcode_height = fields.Float(default=10, required=True)
    font_size = fields.Float(default=8, required=True)
    quantity = fields.Integer(default=1, required=True)
    quantity_map = fields.Json(copy=False)

    def _label_count(self, product):
        self.ensure_one()
        if self.quantity_map:
            return int(self.quantity_map.get(str(product.id), 0))
        return self.quantity

    def _total_label_count(self):
        self.ensure_one()
        return sum(self._label_count(p) for p in self.product_ids)

    show_price = fields.Boolean(default=True)
    show_name = fields.Boolean(default=True)

    save_default = fields.Boolean(string='Save for all products', default=True, groups='base.group_system')

    @api.model
    def default_get(self, names):
        vals = super().default_get(names)
        raw = self.env['ir.config_parameter'].sudo().get_param('rs_print.label_defaults', '{}')
        saved = json.loads(raw)
        vals.update({k: v for k, v in saved.items() if k in names and k in ('width','height','margin','barcode_height','font_size','show_name','show_price')})
        ids = self.env.context.get('active_ids', [])
        model = self.env.context.get('active_model')
        if model == 'product.template':
            ids = self.env[model].browse(ids).product_variant_ids.ids
        if model in ('product.template','product.product') and 'product_ids' in names:
            vals['product_ids'] = [(6,0,ids)]
        return vals

    def action_print(self):
        self.ensure_one()
        self.write(self.env['rs.global.print.settings']._label_values())
        if not (15 <= self.width <= 210 and 15 <= self.height <= 297 and 0 <= self.margin <= 10 and 3 <= self.barcode_height <= 100 and 5 <= self.font_size <= 24 and 1 <= self.quantity <= 500):
            raise ValidationError(_('Invalid label dimensions or quantity.'))
        if self.width - 2*self.margin < 10 or self.height - 2*self.margin < self.barcode_height + self.font_size * 0.353 * (1 + self.show_name + self.show_price) + 2:
            raise ValidationError(_('Label is too small for selected content.'))
        if self._total_label_count() > 2000:
            raise ValidationError(_('Maximum 2000 labels per print job.'))
        if self.quantity_map:
            if any(
                type(qty) is not int or qty <= 0
                for qty in self.quantity_map.values()
            ):
                raise ValidationError(_('Invalid barcode quantity.'))

        if self._total_label_count() <= 0:
            raise ValidationError(_('No labels to print.'))

        generator = getattr(
            self.product_ids,
            '_smart_generate_missing',
            None
        )

        if generator:
            generator()

        missing = self.product_ids.filtered(
            lambda p: not p.barcode
        )

        if missing:
            raise ValidationError(
                _('Missing barcode: %s')
                % ', '.join(missing.mapped('display_name'))
            )

        return self.env.ref('retailsoft_print_size_manager.action_label_report').report_action(self)
