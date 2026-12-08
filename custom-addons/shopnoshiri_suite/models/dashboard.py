from datetime import timedelta
from odoo import api, fields, models
from odoo.exceptions import AccessError
import pytz


class Dashboard(models.AbstractModel):
    _name = 'shopnoshiri.dashboard'
    _description = 'Owner dashboard'

    @api.model
    def get_data(self, days=30):
        if not self.env.user.has_group('sales_team.group_sale_manager'):
            raise AccessError('Only sales managers can open this dashboard.')
        days = min(max(int(days), 7), 90)
        tz = pytz.timezone(self.env.user.tz or 'Asia/Dhaka')
        today = fields.Datetime.now().replace(tzinfo=pytz.utc).astimezone(tz).date()
        start = today - timedelta(days=2 * days - 1)
        utc = tz.localize(fields.Datetime.to_datetime(start)).astimezone(pytz.utc).replace(tzinfo=None)
        companies = self.env.companies.ids
        base = [('company_id', 'in', companies), ('date_order', '>=', utc)]

        def per_day(model, domain, field):
            out = {}
            for rec in self.env[model].sudo().search_read(base + domain, ['date_order', field]):
                d = rec['date_order'].replace(tzinfo=pytz.utc).astimezone(tz).date()
                tot, n = out.get(d, (0, 0))
                out[d] = (tot + rec[field], n + 1)
            return out
        so = [('state', 'in', ('sale', 'done'))]
        channels = {
            'web': per_day('sale.order', so + [('website_id', '!=', False)], 'amount_total'),
            'till': per_day('pos.order', [('state', 'in', ('paid', 'done', 'invoiced'))], 'amount_total'),
            'direct': per_day('sale.order', so + [('website_id', '=', False)], 'amount_total'),
        }
        dates = [today - timedelta(days=i) for i in range(days - 1, -1, -1)]
        prev = [d - timedelta(days=days) for d in dates]
        total = lambda ds: sum(c.get(d, (0, 0))[0] for c in channels.values() for d in ds)
        count = lambda ds: sum(c.get(d, (0, 0))[1] for c in channels.values() for d in ds)
        now, before, orders = total(dates), total(prev), count(dates)
        aml = self.env['account.move.line'].sudo()

        def acc(types, field):
            dom = [('company_id', 'in', companies), ('parent_state', '=', 'posted'), ('account_type', 'in', types)]
            return aml.read_group(dom, [field + ':sum'], [])[0][field] or 0
        top = {}
        since = tz.localize(fields.Datetime.to_datetime(dates[0])).astimezone(pytz.utc).replace(tzinfo=None)
        for model, dom, qty in (
            ('sale.order.line', [('order_id.state', 'in', ('sale', 'done')), ('order_id.date_order', '>=', since), ('is_delivery', '=', False), ('display_type', '=', False)], 'product_uom_qty'),
            ('pos.order.line', [('order_id.state', 'in', ('paid', 'done', 'invoiced')), ('order_id.date_order', '>=', since)], 'qty')):
            f = 'price_total' if model == 'sale.order.line' else 'price_subtotal_incl'
            for g in self.env[model].sudo().read_group(dom + [('company_id', 'in', companies), ('product_id', '!=', False)], [f + ':sum', qty + ':sum'], ['product_id']):
                t = top.setdefault(g['product_id'][0], [g['product_id'][1], 0, 0])
                t[1] += g[qty] or 0
                t[2] += g[f] or 0
        short = self.env['stock.warehouse.orderpoint'].sudo().search([('company_id', 'in', companies)]).filtered(lambda o: o.qty_on_hand <= o.product_min_qty)
        cur = self.env.company.currency_id
        return {
            'symbol': cur.symbol, 'days': days,
            'today': sum(c.get(today, (0, 0))[0] for c in channels.values()),
            'today_orders': sum(c.get(today, (0, 0))[1] for c in channels.values()),
            'sales': now, 'change': round((now - before) / before * 100) if before else None,
            'orders': orders, 'basket': now / orders if orders else 0,
            'cash': acc(['asset_cash'], 'balance'),
            'receivable': acc(['asset_receivable'], 'amount_residual'),
            'payable': -acc(['liability_payable'], 'amount_residual'),
            'series': [{'d': d.strftime('%d %b'), **{k: round(c.get(d, (0, 0))[0], 2) for k, c in channels.items()}} for d in dates],
            'top': [{'id': k, 'name': v[0], 'qty': v[1], 'total': v[2]} for k, v in sorted(top.items(), key=lambda x: -x[1][2])[:6]],
            'todo': {
                'ship': self.env['stock.picking'].sudo().search_count([('picking_type_code', '=', 'outgoing'), ('state', 'in', ('confirmed', 'assigned', 'waiting')), ('company_id', 'in', companies)]),
                'receive': self.env['stock.picking'].sudo().search_count([('picking_type_code', '=', 'incoming'), ('state', '=', 'assigned'), ('company_id', 'in', companies)]),
                'unpaid': self.env['sale.order'].sudo().search_count([('state', '=', 'sent'), ('website_id', '!=', False), ('company_id', 'in', companies)]),
                'invoice': self.env['sale.order'].sudo().search_count([('invoice_status', '=', 'to invoice'), ('company_id', 'in', companies)]),
                'short': len(short),
            },
        }
