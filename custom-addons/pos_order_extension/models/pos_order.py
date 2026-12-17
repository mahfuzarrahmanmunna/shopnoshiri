from odoo import api, fields, models

class PosOrder(models.Model):
    _inherit = 'pos.order'

    bill_printed = fields.Boolean(string='Bill Printed', default=False, readonly=True)

    def _export_for_ui(self, order):
        res = super()._export_for_ui(order)
        res['bill_printed'] = order.bill_printed
        return res

    @api.model
    def _order_fields(self, ui_order):
        res = super()._order_fields(ui_order)
        res['bill_printed'] = ui_order.get('bill_printed', False)
        return res

    # Fixed method: Search and export draft billed orders for the current POS config
    @api.model
    def search_draft_billed_orders(self, config_id):
        domain = [
            ('config_id', '=', config_id),
            ('state', '=', 'draft'),
            ('bill_printed', '=', True),
            # Removed user_id filter to load all for the config (add back if needed for multi-user)
        ]
        orders = self.search(domain)
        return orders.export_for_ui()  # Call on the orders recordset directly