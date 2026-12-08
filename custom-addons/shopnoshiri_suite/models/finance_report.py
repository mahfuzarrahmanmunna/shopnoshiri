import base64
import io
from odoo import api, fields, models
from odoo.tools.misc import xlsxwriter

TYPES = [('pl', 'Profit and loss'), ('bs', 'Balance sheet'), ('tb', 'Trial balance'), ('gl', 'General ledger'), ('cash', 'Cash and bank book'),
         ('ar', 'Aged receivable'), ('ap', 'Aged payable'), ('partner', 'Partner ledger'), ('tax', 'VAT summary')]
PL_TYPES = ['income', 'income_other', 'expense', 'expense_direct_cost', 'expense_depreciation']


class FinanceReport(models.TransientModel):
    _name = 'shopnoshiri.finance.report'
    _description = 'Financial report'
    _rec_name = 'report_type'

    report_type = fields.Selection(TYPES, 'Report', default='pl', required=True)
    date_from = fields.Date('From', default=lambda s: fields.Date.context_today(s).replace(month=1, day=1), required=True)
    date_to = fields.Date('To', default=fields.Date.context_today, required=True)
    draft = fields.Boolean('Include drafts')
    company_id = fields.Many2one('res.company', default=lambda s: s.env.company, required=True)
    preview = fields.Html(compute='_compute_preview', sanitize=False)

    @api.depends('report_type')
    def _compute_display_name(self):
        for r in self:
            r.display_name = dict(TYPES).get(r.report_type, 'Financial report')

    @api.depends('report_type', 'date_from', 'date_to', 'draft', 'company_id')
    def _compute_preview(self):
        for r in self:
            r.preview = r.date_from and r.date_to and self.env['ir.qweb']._render('shopnoshiri_suite.finance_table', {'r': r, 'rep': r._build()})

    # ------------------------------------------------------------------ data
    def _dom(self, *extra):
        states = ['posted', 'draft'] if self.draft else ['posted']
        return [('company_id', '=', self.company_id.id), ('parent_state', 'in', states),
                ('display_type', 'not in', ('line_section', 'line_note')), *extra]

    def _sums(self, *extra):
        rows = self.env['account.move.line']._read_group(self._dom(*extra), ['account_id'], ['debit:sum', 'credit:sum', 'balance:sum'])
        return {a: (d, c, b) for a, d, c, b in rows}

    @property
    def _until(self):
        return ('date', '<=', self.date_to)

    def _build(self):
        """-> {'title', 'cols': [...], 'rows': [{'k': head|line|sub|total, 'name', 'v': [...]}]}"""
        self.ensure_one()
        rep = getattr(self, '_r_' + self.report_type)()
        rep['title'] = dict(TYPES)[self.report_type]
        rep['as_of'] = self.report_type in ('bs', 'ar', 'ap')
        return rep

    def _group(self, rows, title, sums, types, sign):
        lines = sorted(((a, sign * v[2]) for a, v in sums.items() if a.account_type in types), key=lambda x: x[0].code)
        lines = [(a, v) for a, v in lines if not self.company_id.currency_id.is_zero(v)]
        total = sum(v for _, v in lines)
        if not lines:
            return 0
        rows.append({'k': 'head', 'name': title, 'v': ['']})
        rows += [{'k': 'line', 'name': '%s  %s' % (a.code, a.name), 'v': [v]} for a, v in lines]
        rows.append({'k': 'sub', 'name': 'Total %s' % title.lower(), 'v': [total]})
        return total

    def _r_pl(self):
        s = self._sums(('date', '>=', self.date_from), self._until, ('account_type', 'in', PL_TYPES))
        rows = []
        gross = self._group(rows, 'Sales', s, ['income'], -1) - self._group(rows, 'Cost of goods sold', s, ['expense_direct_cost'], 1)
        rows.append({'k': 'total', 'name': 'Gross profit', 'v': [gross]})
        net = gross + self._group(rows, 'Other income', s, ['income_other'], -1) - self._group(rows, 'Operating expenses', s, ['expense'], 1) \
            - self._group(rows, 'Depreciation', s, ['expense_depreciation'], 1)
        rows.append({'k': 'total', 'name': 'Net profit', 'v': [net]})
        return {'cols': ['Amount'], 'rows': rows}

    def _r_bs(self):
        s, rows = self._sums(self._until), []
        G = lambda *a: self._group(rows, *a)
        assets = G('Cash and bank', s, ['asset_cash'], 1) + G('Receivables', s, ['asset_receivable'], 1) \
            + G('Current assets', s, ['asset_current', 'asset_prepayments'], 1) + G('Fixed and long-term assets', s, ['asset_fixed', 'asset_non_current'], 1)
        rows.append({'k': 'total', 'name': 'Total assets', 'v': [assets]})
        liab = G('Payables', s, ['liability_payable', 'liability_credit_card'], -1) + G('Current liabilities', s, ['liability_current'], -1) \
            + G('Long-term liabilities', s, ['liability_non_current'], -1)
        eq = G('Equity', s, ['equity', 'equity_unaffected'], -1)
        earned = -sum(v[2] for a, v in s.items() if a.account_type in PL_TYPES)
        rows.append({'k': 'line', 'name': 'Profit to date, not yet closed', 'v': [earned]})
        rows.append({'k': 'total', 'name': 'Total liabilities and equity', 'v': [liab + eq + earned]})
        return {'cols': ['Amount'], 'rows': rows}

    def _r_tb(self):
        op, mv = self._sums(('date', '<', self.date_from)), self._sums(('date', '>=', self.date_from), self._until)
        rows, tot = [], [0] * 4
        for a in sorted(set(op) | set(mv), key=lambda a: a.code):
            o, (d, c, b) = op.get(a, (0, 0, 0))[2], mv.get(a, (0, 0, 0))
            v = [o, d, c, o + b]
            tot = [x + y for x, y in zip(tot, v)]
            rows.append({'k': 'line', 'name': '%s  %s' % (a.code, a.name), 'v': v})
        rows.append({'k': 'total', 'name': 'Total', 'v': tot})
        return {'cols': ['Opening', 'Debit', 'Credit', 'Closing'], 'rows': rows}

    def _ledger(self, key, label, *extra):
        L, rows = self.env['account.move.line'], []
        opening = dict(L._read_group(self._dom(('date', '<', self.date_from), *extra), [key], ['balance:sum']))
        groups = {}
        for l in L.search(self._dom(('date', '>=', self.date_from), self._until, *extra), order='date, move_name, id'):
            groups.setdefault(l[key], []).append(l)
        for g in sorted(set(opening) | set(groups), key=lambda x: label(x)):
            run = opening.get(g, 0)
            rows.append({'k': 'head', 'name': label(g), 'v': ['', '', run]})
            for l in groups.get(g, []):
                run += l.balance
                who = l.partner_id.name if key == 'account_id' else l.account_id.name
                rows.append({'k': 'line', 'name': ' · '.join(filter(None, [str(l.date), l.move_name, who, (l.name or '')[:60]])), 'v': [l.debit, l.credit, run]})
            rows.append({'k': 'sub', 'name': 'Closing balance', 'v': ['', '', run]})
        return {'cols': ['Debit', 'Credit', 'Balance'], 'rows': rows}

    def _r_gl(self):
        return self._ledger('account_id', lambda a: '%s  %s' % (a.code, a.name))

    def _r_cash(self):
        return self._ledger('account_id', lambda a: '%s  %s' % (a.code, a.name), ('account_type', '=', 'asset_cash'))

    def _r_partner(self):
        return self._ledger('partner_id', lambda p: p.display_name or 'No partner', ('account_type', 'in', ('asset_receivable', 'liability_payable')))

    def _aged(self, kind, sign):
        rows, data = [], {}
        today = fields.Date.context_today(self)
        for l in self.env['account.move.line'].search(self._dom(('account_type', '=', kind), ('reconciled', '=', False))):
            late = (today - (l.date_maturity or l.date)).days
            i = 0 if late <= 0 else min((late - 1) // 30 + 1, 4)
            data.setdefault(l.partner_id, [0] * 6)[i] += sign * l.amount_residual
        for v in data.values():
            v[5] = sum(v[:5])
        for p, v in sorted(data.items(), key=lambda x: -x[1][5]):
            rows.append({'k': 'line', 'name': p.display_name or 'Counter sales', 'v': v})
        rows.append({'k': 'total', 'name': 'Total', 'v': [sum(c) for c in zip(*data.values())] if data else [0] * 6})
        return {'cols': ['Not due', '1 to 30', '31 to 60', '61 to 90', 'Over 90', 'Total'], 'rows': rows}

    def _r_ar(self):
        return self._aged('asset_receivable', 1)

    def _r_ap(self):
        return self._aged('liability_payable', -1)

    def _r_tax(self):
        rows, L, period = [], self.env['account.move.line'], (('date', '>=', self.date_from), self._until)
        net = 0
        for use, title, sign in (('sale', 'VAT on sales', -1), ('purchase', 'VAT on purchases', 1)):
            rows.append({'k': 'head', 'name': title, 'v': ['', '']})
            due = dict(L._read_group(self._dom(('tax_line_id.type_tax_use', '=', use), *period), ['tax_line_id'], ['balance:sum']))
            base = dict(L._read_group(self._dom(('tax_ids.type_tax_use', '=', use), *period), ['tax_ids'], ['balance:sum']))
            for t in set(due) | set(base):
                rows.append({'k': 'line', 'name': t.name, 'v': [sign * base.get(t, 0), sign * due.get(t, 0)]})
            total = sign * sum(due.values())
            net += total if use == 'sale' else -total
            rows.append({'k': 'sub', 'name': 'Total', 'v': ['', total]})
        rows.append({'k': 'total', 'name': 'Net VAT to pay', 'v': ['', net]})
        return {'cols': ['Taxable', 'VAT'], 'rows': rows}

    # ------------------------------------------------------------------ output
    def action_pdf(self):
        return self.env.ref('shopnoshiri_suite.action_finance_pdf').report_action(self)

    def action_xlsx(self):
        rep, buf = self._build(), io.BytesIO()
        wb = xlsxwriter.Workbook(buf, {'in_memory': True})
        ws = wb.add_worksheet(rep['title'][:31])
        B, N, T = wb.add_format({'bold': True}), wb.add_format({'num_format': '#,##0.00'}), wb.add_format({'bold': True, 'num_format': '#,##0.00', 'top': 1})
        ws.set_column(0, 0, 60)
        ws.set_column(1, 8, 16)
        ws.write(0, 0, '%s: %s' % (self.company_id.name, rep['title']), B)
        ws.write(1, 0, 'As of %s' % self.date_to if rep['as_of'] else '%s to %s' % (self.date_from, self.date_to))
        ws.write_row(3, 1, rep['cols'], B)
        for i, r in enumerate(rep['rows'], 4):
            f = N if r['k'] == 'line' else T
            ws.write_string(i, 0, r['name'], None if r['k'] == 'line' else B)
            for j, v in enumerate(r['v'], 1):
                if v != '':
                    ws.write_number(i, j, v, f)
        wb.close()
        att = self.env['ir.attachment'].create({'name': '%s %s.xlsx' % (rep['title'], self.date_to), 'datas': base64.b64encode(buf.getvalue()),
                                                'res_model': self._name, 'res_id': self.id})
        return {'type': 'ir.actions.act_url', 'url': '/web/content/%s?download=true' % att.id, 'target': 'self'}
