import os

from odoo import _, fields, models
from odoo.http import request
from odoo.modules.module import get_module_path


class PublicCategory(models.Model):
    _inherit = 'product.public.category'

    sn_note = fields.Char('One-line description', translate=True, help='Shown with the collection on the homepage and at the top of its page.')


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    def _sn_siblings(self, limit=4):
        """Other pieces of the same collection."""
        self.ensure_one()
        w = self.env['website'].get_current_website()
        return w._sn_products([('public_categ_ids', 'in', self.public_categ_ids.ids), ('id', '!=', self.id)], limit=limit)


class Website(models.Model):
    _inherit = 'website'

    def _sn_version(self):
        """Cache-buster for the built files."""
        path = os.path.join(get_module_path('shopnoshiri_website'), 'static', 'dist', 'site.js')
        return int(os.path.getmtime(path)) if os.path.exists(path) else 0

    def _get_product_sort_mapping(self):
        names = {'website_sequence asc': _('Our pick'), 'create_date desc': _('Newest first'), 'name asc': _('By name'), 'list_price asc': _('Lowest price first'), 'list_price desc': _('Highest price first')}
        return [(key, names.get(key, label)) for key, label in super()._get_product_sort_mapping()]

    def _sn_products(self, domain=(), **kw):
        return self.env['product.template'].with_context(bin_size=True).search(
            self.sale_product_domain() + [('website_published', '=', True)] + list(domain), order='website_sequence, id', **kw)

    def _sn_other_languages(self):
        return self.sudo().language_ids.filtered(lambda l: l.code != self.env.lang)

    def _sn_money(self, amount):
        return '%s %s' % (self.currency_id.symbol, '{:,.0f}'.format(amount))

    def _sn_digits(self, text):
        """Numbers in Bangla digits on the Bangla site, as they are otherwise."""
        text = str(text)
        return text.translate(str.maketrans('0123456789', '০১২৩৪৫৬৭৮৯')) if (self.env.lang or '').startswith('bn') else text

    def _sn_price(self, product):
        return self._sn_money(product._get_combination_info().get('price', 0))

    def _sn_categories(self, parent=False):
        """Child categories that have something to show."""
        cats = self.env['product.public.category'].search([('parent_id', '=', parent and parent.id)] + self.website_domain())
        return cats.filtered(lambda c: self._sn_products([('public_categ_ids', 'child_of', c.id)], limit=1))

    def _sn_colours(self, category=None):
        """Colour filter values in use, for the swatches above the shop."""
        products = self._sn_products([('public_categ_ids', 'child_of', category.id)] if category else [])
        lines = products.sudo().attribute_line_ids.filtered(lambda l: l.attribute_id.display_type == 'color')
        return lines.value_ids.sorted(lambda v: (v.sequence, v.id))

    def _sn_home(self):
        collections, picks, details, pick_cats = [], [], [], {}
        for fabric in self._sn_categories():
            for c in self._sn_categories(fabric) or fabric:
                items = self._sn_products([('public_categ_ids', 'child_of', c.id)])
                collections.append({'cat': c, 'lead': items[0], 'count': len(items), 'price': min(p._get_combination_info().get('price', 0) for p in items)})
                picks += items[1:2]
                if len(items) > 1:
                    pick_cats[items[1].id] = c
                details += items[2:3]
        collections.sort(key=lambda x: -x['price'])
        # shop by colour: each colour in use, how many sarees have it and one of them to show
        everything = self._sn_products()
        colours = []
        for value in self._sn_colours():
            having = everything.filtered(lambda p: value in p.sudo().attribute_line_ids.value_ids)
            if having:
                colours.append({'value': value, 'count': len(having), 'lead': having[len(having) // 2]})
        return {'collections': collections, 'picks': picks[:8], 'pick_cats': pick_cats, 'details': [p for p in details if p.product_template_image_ids],
                'colours': colours, 'total': len(everything),
                'methods': self.env['payment.provider'].sudo().search([('state', '=', 'enabled'), ('is_published', '=', True)]),
                'dhaka': self._sn_carrier('dhaka'), 'outside': self._sn_carrier('outside')}


class IrHttp(models.AbstractModel):
    _inherit = 'ir.http'

    @classmethod
    def _match(cls, path):
        # A first visit opens in the shop's default language whatever the browser's; after that the visitor's choice is remembered.
        if request.session.uid is None and not request.httprequest.cookies.get('frontend_lang'):
            website = request.env['website'].sudo().get_current_website()
            request.update_context(lang=website.default_lang_id.code)
        return super()._match(path)
