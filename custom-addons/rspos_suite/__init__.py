from . import models
import logging

_logger = logging.getLogger(__name__)


def post_init_hook(env):
    """Shape a fresh database into a POS workspace.

    * Make sure a retail register exists, named "Retail Store".
    * Add a "Self-Order Kiosk" config next to Odoo's "Restaurant".
    * Wire payment methods / journals for every config (needs a chart of accounts).

    Safe to run on a database that already has POS configs: nothing is
    duplicated and existing configs with sessions are left alone.
    """
    PosConfig = env['pos.config'].sudo()

    for company in env['res.company'].search([]):
        configs = PosConfig.with_context(active_test=False).search(
            [('company_id', '=', company.id)])

        retail = configs.filtered(
            lambda c: not c.module_pos_restaurant and c.self_ordering_mode != 'kiosk')
        shop = retail.filtered(lambda c: c.name == 'Shop')
        if shop:
            shop.name = 'Retail Store'
        if not retail:
            configs |= PosConfig.with_company(company).create({
                'name': 'Retail Store',
                'company_id': company.id,
                'module_pos_restaurant': False,
            })

        if not configs.filtered(lambda c: c.self_ordering_mode == 'kiosk'):
            kiosk = PosConfig.with_company(company).create({
                'name': 'Self-Order Kiosk',
                'company_id': company.id,
                'module_pos_restaurant': False,
            })
            kiosk.write({'self_ordering_mode': 'kiosk'})
            configs |= kiosk

        if not company.chart_template:
            _logger.info(
                "Company %s has no chart of accounts yet; POS payment methods "
                "will be wired when the localisation loads (setup_pos_db.sh re-runs this hook).",
                company.name)
            continue

        configs.filtered(lambda c: not c.has_active_session).setup_defaults(company)

        # pos_restaurant archives the main shop whenever the main restaurant is
        # set up (it assumes a shop OR a restaurant). This suite runs both, so
        # reactivate the retail register afterwards.
        configs.filtered(
            lambda c: not c.active and not c.module_pos_restaurant
            and c.self_ordering_mode != 'kiosk'
        ).write({'active': True, 'module_pos_restaurant': False})
