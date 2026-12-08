from odoo import fields, models


class PaymentProvider(models.Model):
    _inherit = 'payment.provider'

    sn_auto_confirm = fields.Boolean(
        'Confirm order immediately',
        help='Confirm the sales order as soon as the customer picks this method (cash on delivery).')


class PaymentTransaction(models.Model):
    _inherit = 'payment.transaction'

    def _set_pending(self, state_message=None, **kwargs):
        txs = super()._set_pending(state_message=state_message, **kwargs)
        for tx in txs.filtered('provider_id.sn_auto_confirm'):
            tx.sale_order_ids.filtered(lambda so: so.state in ('draft', 'sent')).with_context(send_email=True).action_confirm()
        return txs


class PaymentMethodName(models.Model):
    _inherit = 'payment.method'

    name = fields.Char(translate=True)  # read at checkout in Bangla and English
