import base64

from odoo import api, models
from odoo.tools import file_path

BRAND_NAME = 'Shopnoshiri'
BRAND_WEBSITE = ''  # the shop's own domain, when there is one
DEFAULT_NAMES = {'My Company', 'YourCompany', 'Your Company'}


class ResCompany(models.Model):
    _inherit = 'res.company'

    @api.model
    def _rspos_apply_branding(self):
        """Brand the main company as Shopnoshiri.

        Only fills values that are still Odoo defaults, so anything the owner
        has typed in Settings is never overwritten on module upgrade.
        """
        company = self.env.ref('base.main_company', raise_if_not_found=False)
        if not company:
            return
        vals = {}
        if company.name in DEFAULT_NAMES:
            vals['name'] = BRAND_NAME
        if BRAND_WEBSITE and not company.website:
            vals['website'] = BRAND_WEBSITE
        default_logo = company._get_logo() if hasattr(company, '_get_logo') else None
        if not company.logo or (default_logo and company.logo == default_logo):
            with open(file_path('rspos_theme/static/src/img/logo_full.png'), 'rb') as f:
                vals['logo'] = base64.b64encode(f.read())
        if vals:
            company.write(vals)
