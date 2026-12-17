{
    'name': 'Shopnoshiri Theme',
    'version': '17.0.2.0.0',
    'category': 'Themes/Backend',
    'summary': 'Shopnoshiri branding and workspace design for backend, POS, login and PDFs',
    'description': """
Shopnoshiri design layer, built by RetailSoftBD.

* Brand tokens (red / deep red / ink from the Shopnoshiri logo) injected into Odoo's
  primary SCSS variables, so backend, login, POS and kiosk share one palette.
* Workspace shell: left app sidebar and a searchable app launcher.
* Shopnoshiri logo on the login page, sidebar, POS top bar, favicon and company.
* "Created by RetailSoftBD" credit, linked to retailsoftbd.com, on every PDF.
""",
    'author': 'RetailSoftBD',
    'website': 'https://retailsoftbd.com/',
    'license': 'LGPL-3',
    'depends': ['web', 'point_of_sale'],
    'data': [
        'views/login_templates.xml',
        'views/report_templates.xml',
    ],
    'assets': {
        # Design tokens: must come BEFORE Odoo's own !default variables.
        'web._assets_primary_variables': [
            ('prepend', 'rspos_theme/static/src/scss/tokens.scss'),
        ],
        'web.assets_backend': [
            'rspos_theme/static/src/scss/backend.scss',
            'rspos_theme/static/src/scss/rail.scss',
            'rspos_theme/static/src/webclient/app_rail.js',
            'rspos_theme/static/src/webclient/app_rail.xml',
            'rspos_theme/static/src/js/title.js',
            'rspos_theme/static/src/js/reload_guard.js',
        ],
        'web.assets_frontend': [
            'rspos_theme/static/src/scss/login.scss',
        ],
        'point_of_sale._assets_pos': [
            'rspos_theme/static/src/scss/pos.scss',
            'rspos_theme/static/src/xml/navbar.xml',
        ],
    },
    'installable': True,
    'application': False,
}
