from odoo import models

class IrActionsReport(models.Model):
    _inherit = 'ir.actions.report'

    def _render_qweb_pdf(self, report_ref, res_ids=None, data=None):
        report = self._get_report(report_ref)
        if report.report_name == 'retailsoft_print_size_manager.label_document' and res_ids:
            wizard = self.env['rs.label.print.wizard'].browse(res_ids).exists()
            wizard.ensure_one()
            wizard.check_access_rights('read')
            wizard.check_access_rule('read')
            wizard.check_access_rights('write')
            wizard.check_access_rule('write')
            wizard.write(self.env['rs.global.print.settings']._label_values())
            # Pass dimensions through the standard wkhtmltopdf context hook.
            return super(IrActionsReport, self.with_context(rs_label_dimensions=(wizard.width,wizard.height,wizard.margin)))._render_qweb_pdf(report_ref,res_ids=res_ids,data=data)
        return super()._render_qweb_pdf(report_ref,res_ids=res_ids,data=data)

    def get_paperformat(self):
        dims = self.env.context.get('rs_label_dimensions')
        if dims and self.report_name == 'retailsoft_print_size_manager.label_document':
            w,h,m = dims
            # Unsaved record: no shared paperformat changes or concurrency conflict.
            return self.env['report.paperformat'].new({'name':'Custom label','format':'custom','page_width':w,'page_height':h,'margin_top':m,'margin_bottom':m,'margin_left':m,'margin_right':m,'orientation':'Portrait','dpi':90,'header_line':False,'header_spacing':0})
        return super().get_paperformat()
