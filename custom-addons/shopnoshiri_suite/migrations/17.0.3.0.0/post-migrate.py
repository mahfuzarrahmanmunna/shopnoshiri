from odoo import SUPERUSER_ID, api

HERO_BN = 'রাজশাহীর সিল্ক, টাঙ্গাইলের মসলিন আর বাটিক কটন। ব্লক প্রিন্ট, নকশী আর কাঁথা স্টিচে সাজানো।'


def migrate(cr, version):
    """The shop in two languages."""
    env = api.Environment(cr, SUPERUSER_ID, {'lang': 'en_US'})
    setup = env['shopnoshiri.setup']
    setup._languages()
    setup._bangla_names()
    for key, name in (('cod', 'Cash on delivery'), ('bkash', 'bKash'), ('nagad', 'Nagad')):
        env.ref('shopnoshiri_suite.method_' + key).name = name
    cod = env.ref('shopnoshiri_suite.provider_cod')
    icp = env['ir.config_parameter']
    setup._set_payments(cod.state == 'enabled', icp.get_param('shopnoshiri.bkash'), icp.get_param('shopnoshiri.nagad'))
    for w in env['website'].search([]):
        if w.sn_hero_text == HERO_BN:
            w.sn_hero_text = w._fields['sn_hero_text'].default(w)
            w.with_context(lang='bn_BD').sn_hero_text = HERO_BN
