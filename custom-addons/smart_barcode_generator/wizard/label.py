from odoo import fields, models, _
from odoo.exceptions import UserError


class ProductLabelLayout(models.TransientModel):
    _inherit = 'product.label.layout'

    smart_generate_missing = fields.Boolean(string='Generate missing barcodes', default=True)
    print_format = fields.Selection(selection_add=[('smart_retail', 'Retail 60 x 40 mm (Price, Size, Colour)')], ondelete={'smart_retail': 'set default'})

    def process(self):
        self.ensure_one()
        products = self.product_ids or self.product_tmpl_ids.mapped('product_variant_ids')
        if self.smart_generate_missing:
            products._smart_generate_missing()
        if self.print_format == 'smart_retail':
            if not products or self.custom_quantity <= 0:
                raise UserError(_('Select products and enter a positive quantity.'))
            if any(not p.barcode for p in products):
                raise UserError(_('All selected variants must have barcodes.'))
            return self.env.ref('smart_barcode_generator.action_retail_label').report_action(self)
        return super().process()
