from odoo import models, api

class IrActionsReport(models.Model):
    _inherit = 'ir.actions.report'

    @api.model
    def rs_needs_print_settings(self, report_name):
        return False
