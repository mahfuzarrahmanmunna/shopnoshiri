from odoo import api, fields, models


class Country(models.Model):
    _inherit = 'res.country'

    @api.model
    def _sn_districts(self):
        """The 64 districts of this module. l10n_bd also ships the 8 divisions, whose names clash (two "Dhaka")."""
        ids = self.env['ir.model.data'].sudo().search([('module', '=', 'shopnoshiri_suite'), ('model', '=', 'res.country.state')]).mapped('res_id')
        return self.env['res.country.state'].sudo().browse(ids).exists()

    def get_website_sale_states(self, mode='billing'):
        states = super().get_website_sale_states(mode=mode)
        return states & self._sn_districts() if self.code == 'BD' else states


class State(models.Model):
    _inherit = 'res.country.state'

    name = fields.Char(translate=True)  # districts are shown in Bangla and English
