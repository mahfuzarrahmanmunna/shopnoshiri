from odoo import http
from odoo.http import request


class Storefront(http.Controller):

    @http.route('/welcome', type='http', auth='public', website=True, sitemap=False)
    def home(self, **kw):
        return request.render('shopnoshiri_website.home', request.website._sn_home())

    @http.route('/delivery', type='http', auth='public', website=True)
    def delivery(self, **kw):
        w = request.website
        return request.render('shopnoshiri_website.delivery', {
            'dhaka': w._sn_carrier('dhaka'), 'outside': w._sn_carrier('outside'),
            'methods': request.env['payment.provider'].sudo().search([('state', '=', 'enabled'), ('is_published', '=', True)])})
