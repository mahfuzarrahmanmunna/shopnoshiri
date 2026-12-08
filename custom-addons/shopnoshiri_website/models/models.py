import json
import os
import unicodedata

from markupsafe import Markup
from odoo import api, fields, models
from odoo.modules.module import get_module_path


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    sn_on_stairs = fields.Boolean('Show on the staircase', help='Place this product on the 3D staircase of the homepage (up to six).')
    sn_model = fields.Binary('3D model (.glb)', attachment=True, help='Optional. Without one, the staircase shows the product picture.')
    sn_has_model = fields.Boolean(compute='_compute_sn_has_model', store=True, compute_sudo=True)

    @api.depends('sn_model')
    def _compute_sn_has_model(self):
        for p in self:
            p.sn_has_model = bool(p.with_context(bin_size=True).sn_model)

    def _sn_model_url(self):
        return self.sn_has_model and '/web/content/product.template/%s/sn_model?unique=%s' % (self.id, int(self.write_date.timestamp()))


class Website(models.Model):
    _inherit = 'website'

    def _sn_version(self):
        """Cache-buster for the built files."""
        path = os.path.join(get_module_path('shopnoshiri_website'), 'static', 'dist', 'site.js')
        return int(os.path.getmtime(path)) if os.path.exists(path) else 0

    def _sn_home(self):
        P = self.env['product.template'].with_context(bin_size=True)
        dom = self.sale_product_domain() + [('website_published', '=', True)]
        stairs = P.search(dom + [('sn_on_stairs', '=', True)], limit=6, order='website_sequence') or P.search(dom, limit=6, order='website_sequence')
        fresh = P.search(dom + [('id', 'not in', stairs.ids)], limit=8, order='website_sequence desc') or stairs
        price = {p.id: p._get_combination_info().get('price', 0) for p in stairs | fresh}
        cats = []
        for c in self.env['product.public.category'].search([('parent_id', '=', False)] + self.website_domain(), limit=5):
            items = P.search(dom + [('public_categ_ids', 'child_of', c.id)], order='website_sequence')
            if items:
                cats.append((c, items[:1], len(items)))
        data = [{'id': p.id, 'model': p._sn_model_url(), 'img': self.image_url(p, 'image_512'), 'url': p.website_url} for p in stairs]
        return {'stairs': stairs, 'stairs_json': Markup(json.dumps(data).replace('<', '\\u003c')), 'fresh': fresh, 'price': price, 'cats': cats,
                'dhaka': self._sn_carrier('dhaka'), 'outside': self._sn_carrier('outside')}

    def _sn_word(self):
        """Split the Bangla wordmark into visible letters, so each can stand on its own step."""
        out, word = [], self.sn_name_bn or self.name or ''
        for ch in word:
            join = out and (unicodedata.category(ch) in ('Mn', 'Mc') or ch in '‍‌়' or out[-1].endswith('্'))
            if join:
                out[-1] += ch
            else:
                out.append(ch)
        return out
