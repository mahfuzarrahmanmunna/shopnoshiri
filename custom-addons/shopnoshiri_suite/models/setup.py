import base64
from markupsafe import Markup
from odoo import Command, api, models
from odoo.tools import file_open


class Setup(models.AbstractModel):
    """One-off, repeatable configuration. Everything is looked up before it is created."""
    _name = 'shopnoshiri.setup'
    _description = 'Shopnoshiri setup'

    # ------------------------------------------------------------------ entry point
    @api.model
    def _apply(self):
        self._languages()
        self._company()
        self._features()
        self._accounting()
        self._payments_and_delivery()
        self._pos()
        self._website()
        self._bangla_names()

    @api.model
    def _languages(self):
        """English at the shop's own address, Bangla under /bn."""
        Lang = self.env['res.lang'].with_context(active_test=False)
        bn = Lang.search([('code', '=', 'bn_BD')]) or Lang.create({
            'name': 'Bangla / বাংলা', 'code': 'bn_BD', 'iso_code': 'bn', 'url_code': 'bn', 'grouping': '[3,0]', 'date_format': '%d/%m/%Y', 'time_format': '%H:%M:%S'})
        bn.active = True
        en = Lang.search([('code', '=', 'en_US')])
        for w in self.env['website'].search([]):
            w.write({'language_ids': [Command.set((bn | en).ids)], 'default_lang_id': en.id, 'auto_redirect_lang': False})

    @api.model
    def _bangla_names(self):
        """Delivery and payment names the customer reads at checkout."""
        bn = self.with_context(lang='bn_BD')
        for xid, text in (('carrier_dhaka', 'হোম ডেলিভারি, ঢাকার ভেতরে'), ('carrier_outside', 'কুরিয়ার, ঢাকার বাইরে'), ('provider_cod', 'ক্যাশ অন ডেলিভারি'), ('method_cod', 'ক্যাশ অন ডেলিভারি'),
                          ('provider_bkash', 'বিকাশ'), ('method_bkash', 'বিকাশ'), ('provider_nagad', 'নগদ'), ('method_nagad', 'নগদ')):
            rec = bn._ref(xid)
            if rec:
                rec.name = text
                if xid.startswith('carrier_'):
                    rec.product_id.name = text
        bn.env['delivery.carrier'].search([('delivery_type', '=', 'onsite')], limit=1).name = 'দোকান থেকে নিয়ে যাব'
        store = bn.env['payment.provider'].search([('custom_mode', '=', 'onsite')], limit=1)
        store.name = 'দোকানে পেমেন্ট'
        store.payment_method_ids.name = 'দোকানে পেমেন্ট'

    def _xid(self, name, record):
        self.env['ir.model.data']._update_xmlids([{'xml_id': 'shopnoshiri_suite.' + name, 'record': record, 'noupdate': True}])
        return record

    def _ref(self, name):
        return self.env.ref('shopnoshiri_suite.' + name, raise_if_not_found=False)

    def _company(self):
        c = self.env.company
        with file_open('shopnoshiri_suite/static/description/logo.png', 'rb') as f:
            logo = base64.b64encode(f.read())
        if c.uses_default_logo:
            c.logo = logo
        c.write({'primary_color': '#B82339', 'secondary_color': '#1A1315', 'anglo_saxon_accounting': True,
                 'external_report_layout_id': self.env.ref('web.external_layout_bold').id})
        self.env.ref('base.bd').write({'state_required': True, 'address_format': '%(street)s\n%(street2)s\n%(city)s, %(state_name)s %(zip)s\n%(country_name)s'})
        bdt = self.env.ref('base.BDT')
        bdt.position = 'before'
        # the price list Odoo made before the company moved to taka
        usd = self.env['product.pricelist'].search([('currency_id', '!=', c.currency_id.id), ('item_ids', '=', False)])
        usd.write({'currency_id': c.currency_id.id, 'name': 'Public prices'})

    def _features(self):
        """Switch on the optional features of every app."""
        on = ['group_discount_per_so_line', 'group_uom', 'group_product_variant', 'group_stock_packaging', 'group_product_pricelist',
              'group_sale_pricelist', 'group_sale_order_template', 'group_proforma_sales', 'group_warning_sale', 'group_warning_purchase',
              'group_warning_account', 'group_cash_rounding', 'group_show_sale_receipts', 'group_show_purchase_receipts',
              'group_sale_delivery_address', 'group_delivery_invoice_address', 'group_stock_production_lot', 'group_lot_on_delivery_slip',
              'group_stock_tracking_lot', 'group_stock_tracking_owner', 'group_stock_adv_location', 'group_stock_multi_locations',
              'group_stock_storage_categories', 'group_warning_stock', 'group_stock_sign_delivery', 'group_stock_reception_report',
              'group_stock_accounting_automatic', 'group_multi_currency', 'group_analytic_accounting', 'group_use_lead',
              'group_product_price_comparison', 'group_send_reminder']
        S = self.env['res.config.settings']
        vals = {f: True for f in on if f in S._fields}
        vals.update({'product_pricelist_setting': 'advanced', 'default_invoice_policy': 'order', 'auth_signup_uninvited': 'b2c'})
        S.create({k: v for k, v in vals.items() if k in S._fields}).execute()
        admins = self.env.ref('base.group_system').users
        for g in ('account.group_account_user', 'account.group_account_manager', 'sales_team.group_sale_manager', 'purchase.group_purchase_manager',
                  'stock.group_stock_manager', 'point_of_sale.group_pos_manager', 'website.group_website_designer',
                  'hr_expense.group_hr_expense_manager', 'hr.group_hr_manager'):
            self.env.ref(g).users = [Command.link(u.id) for u in admins]

    def _account(self, code):
        return self.env['account.account'].search([('code', '=', code), ('company_id', '=', self.env.company.id)], limit=1)

    def _accounting(self):
        c = self.env.company
        for name, code in (('bKash', 'BKASH'), ('Nagad', 'NAGAD')):
            if not self.env['account.journal'].search([('code', '=', code), ('company_id', '=', c.id)]):
                self.env['account.journal'].create({'name': name, 'code': code, 'type': 'bank', 'show_on_dashboard': True})
        # Sales and cost of goods land in real accounts, and stock value follows every move.
        vals = {'property_account_income_categ_id': self._account('400101').id, 'property_account_expense_categ_id': self._account('500101').id,
                'property_cost_method': 'average', 'property_valuation': 'real_time',
                'property_stock_valuation_account_id': self._account('100502').id,
                'property_stock_account_input_categ_id': self._account('100503').id,
                'property_stock_account_output_categ_id': self._account('100504').id}
        self.env.ref('product.product_category_all').write({k: v for k, v in vals.items() if v})
        self.env['product.category'].search([('parent_id', '!=', False)]).write({k: v for k, v in vals.items() if v})
        # needed to close a till session or bill a receipt with automatic stock valuation
        (self._account('100503') | self._account('100504')).write({'reconcile': True})
        # no paid-SMS prompt on every shipment
        if 'stock_move_sms_validation' in c._fields:
            c.stock_move_sms_validation = False
        # VAT stays off until the owner picks the rate that applies to them.
        c.write({'account_sale_tax_id': False, 'account_purchase_tax_id': False})

    def _payments_and_delivery(self):
        bd, dhaka = self.env.ref('base.bd'), self.env.ref('shopnoshiri_suite.state_bd_13')
        others = self.env['res.country']._sn_districts() - dhaka
        if self._ref('carrier_outside'):
            self._ref('carrier_outside').state_ids = [Command.set(others.ids)]
        for key, name, price, states in (('dhaka', 'Home delivery, inside Dhaka', 70, dhaka), ('outside', 'Courier, outside Dhaka', 130, others)):
            if not self._ref('carrier_' + key):
                product = self.env['product.product'].create({
                    'name': name, 'type': 'service', 'sale_ok': False, 'purchase_ok': False, 'list_price': 0, 'taxes_id': False,
                    'categ_id': self.env.ref('delivery.product_category_deliveries').id, 'invoice_policy': 'order'})
                self._xid('carrier_' + key, self.env['delivery.carrier'].create({
                    'name': name, 'delivery_type': 'fixed', 'fixed_price': price, 'product_id': product.id, 'is_published': True,
                    'country_ids': [Command.set(bd.ids)], 'state_ids': [Command.set(states.ids)], 'sequence': 1}))
        if std := self.env.ref('delivery.free_delivery_carrier', raise_if_not_found=False):
            std.active = False
        pick = self.env['delivery.carrier'].search([('delivery_type', '=', 'onsite')], limit=1)
        if pick and pick.name.startswith('[On Site Pick]'):
            pick.write({'name': 'Pick up from the shop', 'is_published': True})
        for key, name in (('cod', 'Cash on delivery'), ('bkash', 'bKash'), ('nagad', 'Nagad')):
            if self._ref('provider_' + key):
                continue
            provider = self._xid('provider_' + key, self.env['payment.provider'].create({
                'name': name, 'code': 'custom', 'custom_mode': 'wire_transfer', 'state': 'disabled', 'sn_auto_confirm': key == 'cod',
                'redirect_form_view_id': self.env.ref('payment_custom.redirect_form').id, 'available_country_ids': [Command.set(bd.ids)]}))
            with file_open('shopnoshiri_suite/static/description/pay_%s.png' % key, 'rb') as f:
                img = base64.b64encode(f.read())
            self._xid('method_' + key, self.env['payment.method'].create({
                'name': name, 'code': 'sn_' + key, 'image': img, 'active': False, 'provider_ids': [Command.set(provider.ids)]}))
            provider.payment_method_ids = [Command.set(self._ref('method_' + key).ids)]
        icp = self.env['ir.config_parameter'].sudo()
        self._set_payments(True, icp.get_param('shopnoshiri.bkash'), icp.get_param('shopnoshiri.nagad'))

    @api.model
    def _set_payments(self, cod, bkash, nagad):
        """A mobile wallet is offered at checkout only once its number is known."""
        icp = self.env['ir.config_parameter'].sudo()
        icp.set_param('shopnoshiri.bkash', bkash or False)
        icp.set_param('shopnoshiri.nagad', nagad or False)
        send = Markup('<p>Send the exact total to <strong>%s</strong> (%s) and use the order number below as the reference. '
                      'We confirm your order once the money arrives.</p>')
        send_bn = Markup('<p>মোট টাকা <strong>%s</strong> (%s) নম্বরে পাঠান, রেফারেন্সে নিচের অর্ডার নম্বরটি দিন। টাকা পেলে আমরা অর্ডার নিশ্চিত করব।</p>')
        for key, on, msg, msg_bn in (
            ('cod', cod, Markup('<p>Thank you. Your order is confirmed. Please keep the exact amount ready for the rider.</p>'),
             Markup('<p>ধন্যবাদ। আপনার অর্ডার নিশ্চিত হয়েছে। ডেলিভারির সময় টাকাটা হাতে রাখুন।</p>')),
            ('bkash', bool(bkash), send % (bkash or '', 'bKash'), send_bn % (bkash or '', 'বিকাশ')),
            ('nagad', bool(nagad), send % (nagad or '', 'Nagad'), send_bn % (nagad or '', 'নগদ')),
        ):
            provider, method = self._ref('provider_' + key), self._ref('method_' + key)
            if not provider:
                continue
            provider = provider.sudo()
            state = 'enabled' if on else 'disabled'
            vals = {'pending_msg': msg}
            if provider.state != state:
                vals.update(state=state, is_published=on)
            provider.with_context(lang='en_US').write(vals)
            provider.with_context(lang='bn_BD').pending_msg = msg_bn
            if method and method.active != on:
                method.sudo().active = on

    def _discount_product(self):
        """The till refuses to open with global discounts on and no product to book them to."""
        return self._ref('product_discount') or self._xid('product_discount', self.env['product.product'].create({
            'name': 'Discount', 'type': 'service', 'list_price': 0, 'available_in_pos': True, 'sale_ok': True, 'purchase_ok': False, 'taxes_id': False}))

    def _pos(self):
        c = self.env.company
        pos = self.env['pos.config'].search([('company_id', '=', c.id)], limit=1)
        if not pos:
            pos = self.env['pos.config'].create({'name': 'Shop'})
        Method = self.env['pos.payment.method']
        methods = pos.payment_method_ids | Method.search([('company_id', '=', c.id), ('split_transactions', '=', False)]).filtered(
            lambda m: not m.is_cash_count or not m.config_ids)
        for name, code in (('bKash', 'BKASH'), ('Nagad', 'NAGAD')):
            journal = self.env['account.journal'].search([('code', '=', code), ('company_id', '=', c.id)], limit=1)
            method = Method.search([('journal_id', '=', journal.id)], limit=1) or Method.create({'name': name, 'journal_id': journal.id, 'company_id': c.id})
            methods |= method
        card = Method.search([('name', '=', 'Bank'), ('company_id', '=', c.id)], limit=1)
        card.name = 'Card / Bank'
        bills = self.env['pos.bill']
        for v in (2, 5, 10, 20, 50, 100, 200, 500, 1000):
            bills |= bills.search([('value', '=', v)], limit=1) or bills.create({'name': str(v), 'value': v})
        pos.write({'name': 'Shop counter', 'payment_method_ids': [Command.set(methods.ids)], 'is_header_or_footer': True,
                   'receipt_header': pos.receipt_header or 'স্বপ্নসিঁড়ি  Shopnoshiri', 'receipt_footer': pos.receipt_footer or 'Thank you. Come back soon.',
                   'manual_discount': True, 'iface_big_scrollbars': False, 'iface_print_auto': False, 'cash_control': True,
                   'ship_later': True, 'module_pos_discount': True, 'discount_product_id': self._discount_product().id, 'default_bill_ids': [Command.set(bills.ids)], 'use_pricelist': True})

    def _website(self):
        w = self.env['website'].search([], limit=1)
        w.write({'name': 'Shopnoshiri', 'shop_ppg': 24, 'shop_ppr': 4, 'add_to_cart_action': 'stay', 'account_on_checkout': 'optional'})
        # visitors start checkout with Bangladesh selected, so the district list is ready
        w.user_id.sudo().partner_id.country_id = self.env.ref('base.bd')
        self.env['ir.ui.view'].with_context(active_test=False).search([('key', '=', 'website_sale.address_b2b')]).write({'active': False})
        with file_open('shopnoshiri_suite/static/description/logo.png', 'rb') as f:
            w.logo = base64.b64encode(f.read())
        with file_open('shopnoshiri_suite/static/description/icon.png', 'rb') as f:
            w.favicon = base64.b64encode(f.read())
