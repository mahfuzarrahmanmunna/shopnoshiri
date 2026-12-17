from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, AccessError
import math

PRESETS = {'A3': (297,420), 'A4': (210,297), 'A5': (148,210), 'A6': (105,148), 'Letter': (216,279), 'Legal': (216,356), '80mm': (80,200), '58mm': (58,200)}

def paper_values(s):
    keys = ('page_width','page_height','margin_top','margin_bottom','margin_left','margin_right','dpi')
    try:
        v = {k: float(s[k]) for k in keys}
    except (KeyError, TypeError, ValueError, OverflowError):
        raise ValidationError(_('Invalid paper settings.'))
    if not all(math.isfinite(x) for x in v.values()):
        raise ValidationError(_('Invalid paper settings.'))
    w,h = v['page_width'],v['page_height']
    orientation = s.get('orientation')
    if orientation not in ('Portrait','Landscape') or not (15 <= w <= 2000 and 15 <= h <= 2000 and 72 <= v['dpi'] <= 300):
        raise ValidationError(_('Invalid dimensions, orientation or DPI.'))
    if orientation == 'Landscape': w,h = h,w
    if any(v[k] < 0 or v[k] > 200 for k in keys[2:6]) or v['margin_left']+v['margin_right'] >= w or v['margin_top']+v['margin_bottom'] >= h:
        raise ValidationError(_('Margins must fit inside the page.'))
    if any(v[k] != int(v[k]) for k in ('page_width','page_height','dpi')):
        raise ValidationError(_('Width, height and DPI must be whole numbers.'))
    for k in ('page_width','page_height','dpi'): v[k] = int(v[k])
    return dict(v, name='RetailSoft PDF', format='custom', orientation=orientation, header_line=False, header_spacing=0)

class PdfWizard(models.TransientModel):
    _name = 'rs.pdf.print.wizard'
    _description = 'PDF Print Settings'
    report_id = fields.Many2one('ir.actions.report', required=True)
    original_action = fields.Json(readonly=True)
    preset = fields.Selection([(k,k) for k in PRESETS]+[('custom','Custom')], default='A4', required=True)
    page_width = fields.Integer(default=210, required=True)
    page_height = fields.Integer(default=297, required=True)
    orientation = fields.Selection([('Portrait','Portrait'),('Landscape','Landscape')], default='Portrait', required=True)
    margin_top = fields.Float(default=10)
    margin_bottom = fields.Float(default=10)
    margin_left = fields.Float(default=7)
    margin_right = fields.Float(default=7)
    dpi = fields.Integer(default=90, required=True)
    save_default = fields.Boolean(default=True, groups='base.group_system')

    @api.model
    def default_get(self, names):
        vals = super().default_get(names)
        action = self.env.context.get('rs_original_action') or {}
        report = self.env['ir.actions.report']._get_report_from_name(action.get('report_name',''))
        if not action:
            return vals
        if not report or report.report_type != 'qweb-pdf':
            raise ValidationError(_('PDF report not found.'))
        vals.update(report_id=report.id, original_action=action)
        p = report.paperformat_id
        if p and p.format == 'custom':
            vals.update(preset='custom', **{k:p[k] for k in ('page_width','page_height','orientation','margin_top','margin_bottom','margin_left','margin_right','dpi')})
        return vals

    @api.onchange('preset')
    def _onchange_preset(self):
        if self.preset in PRESETS:
            self.page_width,self.page_height = PRESETS[self.preset]

    def action_print(self):
        self.ensure_one()
        if not self.env.user.has_group('base.group_system'):
            raise AccessError(_('Only administrators may change settings.'))
        action = dict(self.original_action or {})
        report = self.env['ir.actions.report']._get_report_from_name(action.get('report_name',''))
        if not report or report != self.report_id or report.report_type != 'qweb-pdf':
            raise ValidationError(_('Invalid report.'))
        if report.groups_id and not (report.groups_id & self.env.user.groups_id):
            raise AccessError(_('You cannot print this report.'))
        settings = {k:self[k] for k in ('page_width','page_height','orientation','margin_top','margin_bottom','margin_left','margin_right','dpi')}
        vals = paper_values(settings)
        settings['report_id'] = report.id
        if self.env.user.has_group('base.group_system') and self.save_default:
            vals['name'] = 'RetailSoft - %s' % report.name
            report.paperformat_id = self.env['report.paperformat'].create(vals)
            self.env['ir.config_parameter'].sudo().set_param('rs_print.saved_report.%s' % report.id, '1')
        ctx = dict(action.get('context') or {})
        ctx.update(rs_pdf_settings=settings, rs_pdf_bypass=True)
        action['context'] = ctx
        action['close_on_report_download'] = True
        return action

    @api.onchange('report_id')
    def _onchange_report_id(self):
        p = self.report_id.paperformat_id
        if p and p.format == 'custom':
            self.preset = 'custom'
            for k in ('page_width','page_height','orientation','margin_top','margin_bottom','margin_left','margin_right','dpi'):
                self[k] = p[k]

    def action_save_configuration(self):
        self.ensure_one()
        if not self.env.user.has_group('base.group_system'):
            raise AccessError(_('Only administrators can configure paper sizes.'))
        report = self.report_id
        if report.report_type != 'qweb-pdf' or report.report_name == 'retailsoft_print_size_manager.label_document':
            raise ValidationError(_('Select a standard PDF report.'))
        vals = paper_values({k:self[k] for k in ('page_width','page_height','orientation','margin_top','margin_bottom','margin_left','margin_right','dpi')})
        vals['name'] = 'RetailSoft - %s' % report.name
        report.paperformat_id = self.env['report.paperformat'].create(vals)
        self.env['ir.config_parameter'].sudo().set_param('rs_print.saved_report.%s' % report.id, '1')
        return {'type': 'ir.actions.act_window_close'}
