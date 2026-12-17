import json

from odoo import http

from odoo.addons.web.controllers.webmanifest import WebManifest


class DebrandedWebManifest(WebManifest):
    """What a phone or desktop shows when the back office is installed as an app: the shop's icon and red."""

    @http.route()
    def webmanifest(self):
        response = super().webmanifest()
        manifest = json.loads(response.get_data())
        manifest['background_color'] = manifest['theme_color'] = '#b82339'
        manifest['icons'] = [{
            'src': '/shopnoshiri_debrand/static/img/icon-%s.png' % size,
            'sizes': '%sx%s' % (size, size),
            'type': 'image/png',
        } for size in (192, 512)]
        response.set_data(json.dumps(manifest))
        return response
