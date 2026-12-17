from datetime import datetime, time, timedelta
import pytz
from markupsafe import Markup, escape

from odoo import models, fields, _
from odoo.exceptions import UserError


class DailyBusinessReport(models.TransientModel):
    _name = "retailsoft.daily.business.report"
    _description = "RetailSoft Daily Business Report"

    date_from = fields.Date(
        required=True,
        default=fields.Date.context_today
    )
    date_to = fields.Date(
        required=True,
        default=fields.Date.context_today
    )
    excluded_product_ids = fields.Many2many(
        "product.product",
        string="Stored-value products",
        help="Select gift card and eWallet issuance products."
    )
    result = fields.Html(readonly=True)

    def action_generate(self):
        self.ensure_one()

        if self.date_from > self.date_to:
            raise UserError(_("Invalid date range."))

        company = self.env.company

        if company.currency_id.name != "BDT":
            raise UserError(_("This version supports BDT only."))

        tz = pytz.timezone("Asia/Dhaka")

        start = tz.localize(
            datetime.combine(self.date_from, time.min)
        ).astimezone(pytz.UTC).replace(tzinfo=None)

        stop = tz.localize(
            datetime.combine(
                self.date_to + timedelta(days=1),
                time.min
            )
        ).astimezone(pytz.UTC).replace(tzinfo=None)

        orders = self.env["pos.order"].search([
            ("company_id", "=", company.id),
            ("state", "in", ["paid", "done", "invoiced"]),
            ("date_order", ">=", start),
            ("date_order", "<", stop),
        ])

        if any(o.currency_id != company.currency_id for o in orders):
            raise UserError(_("Mixed currency POS orders detected."))

        sales = sum(orders.mapped("amount_total"))
        tax = sum(orders.mapped("amount_tax"))
        paid = sum(orders.mapped("amount_paid"))

        merchandise = 0.0
        stored_value = 0.0
        cost = 0.0
        missing_cost = 0
        products = {}

        for line in orders.mapped("lines"):
            revenue = line.price_subtotal or 0.0

            if line.product_id in self.excluded_product_ids:
                stored_value += revenue
                continue

            if not line.qty and not revenue:
                continue

            merchandise += revenue

            # Discount-only lines carry revenue adjustments,
            # not merchandise cost.
            discount_line = (
                line.product_id.default_code == "DISC"
            )

            line_cost = 0.0
            unknown = False

            if not discount_line:
                if (
                    not line.is_total_cost_computed
                    or not line.total_cost
                ):
                    unknown = True
                    missing_cost += 1
                else:
                    line_cost = line.total_cost
                    cost += line_cost

            key = line.product_id.id
            item = products.setdefault(key, {
                "name": line.product_id.display_name,
                "qty": 0.0,
                "sales": 0.0,
                "cost": 0.0,
                "unknown": False,
            })

            item["qty"] += line.qty
            item["sales"] += revenue
            item["cost"] += line_cost
            item["unknown"] |= unknown

        purchases = self.env["purchase.order"].search([
            ("company_id", "=", company.id),
            ("state", "in", ["purchase", "done"]),
            ("date_approve", ">=", start),
            ("date_approve", "<", stop),
        ])

        purchase_total = sum(
            po.currency_id._convert(
                po.amount_total,
                company.currency_id,
                company,
                fields.Date.to_date(po.date_approve)
            )
            for po in purchases
        )

        aml = self.env["account.move.line"].search([
            ("company_id", "=", company.id),
            ("parent_state", "=", "posted"),
            ("date", ">=", self.date_from),
            ("date", "<=", self.date_to),
            ("account_id.account_type", "in", [
                "income",
                "income_other",
                "expense",
                "expense_direct_cost",
                "expense_depreciation",
            ]),
        ])

        income = 0.0
        expenses = 0.0
        direct_cost = 0.0
        cash_loss = 0.0

        for line in aml:
            kind = line.account_id.account_type

            if kind in ("income", "income_other"):
                income -= line.balance
            elif kind == "expense_direct_cost":
                direct_cost += line.balance
            else:
                expenses += line.balance

                if line.account_id.code == "500909":
                    cash_loss += line.balance

        payments = {}

        for payment in orders.mapped("payment_ids"):
            method = payment.payment_method_id
            key = method.id

            item = payments.setdefault(key, {
                "name": method.name,
                "type": method.journal_id.type or "no journal",
                "amount": 0.0,
            })
            item["amount"] += payment.amount

        def money(value):
            return f"{value:,.2f} BDT"

        def row(label, value):
            return (
                "<tr><td>%s</td><td>%s</td></tr>"
                % (escape(label), escape(value))
            )

        def table(title, rows):
            return (
                "<h4>%s</h4>"
                "<table class='table table-bordered table-sm'>"
                "%s</table>"
                % (escape(title), "".join(rows))
            )

        profit = (
            money(merchandise - cost)
            if not missing_cost
            else "Incomplete: missing or zero recorded costs"
        )

        html = "<h2>RetailSoft Daily Business Report</h2>"

        html += table("POS Sales Summary", [
            row("Company", company.name),
            row("From", str(self.date_from)),
            row("To", str(self.date_to)),
            row("Transactions", str(len(orders))),
            row("Net POS sales including tax", money(sales)),
            row("Tax", money(tax)),
            row("POS sales excluding tax", money(sales-tax)),
            row("Order recorded payment", money(paid)),
            row("Recorded order due", money(
                sum(orders.mapped("due_amount"))
                if "due_amount" in orders._fields
                else sales-paid
            )),
            row("Excluded stored-value sales", money(stored_value)),
            row("Merchandise net sales", money(merchandise)),
            row("Known recorded product cost", money(cost)),
            row("Missing or zero cost lines", str(missing_cost)),
            row("Expected gross profit", profit),
        ])

        html += table("Purchase Summary", [
            row("Confirmed purchase orders", str(len(purchases))),
            row("Confirmed purchase value including tax",
                money(purchase_total)),
        ])

        html += table("Posted Accounting Profit and Loss", [
            row("Posted income", money(income)),
            row("Posted direct cost", money(direct_cost)),
            row("Posted operating expenses", money(expenses)),
            row("Cash difference loss (included in expenses)",
                money(cash_loss)),
            row("Posted net profit/loss",
                money(income-direct_cost-expenses)),
        ])

        html += table("Payment Method Summary", [
            row(
                "%s (%s)" % (item["name"], item["type"]),
                money(item["amount"])
            )
            for item in payments.values()
        ])

        html += (
            "<h4>Product-wise Sales and Profit</h4>"
            "<table class='table table-bordered table-sm'>"
            "<tr><th>Product</th><th>Qty</th>"
            "<th>Net Sales</th><th>Known Cost</th>"
            "<th>Gross Profit</th></tr>"
        )

        for item in sorted(
            products.values(), key=lambda x: x["name"]
        ):
            values = [
                item["name"],
                str(item["qty"]),
                money(item["sales"]),
                money(item["cost"]),
                "Incomplete" if item["unknown"]
                else money(item["sales"]-item["cost"]),
            ]

            html += "<tr>" + "".join(
                "<td>%s</td>" % escape(value)
                for value in values
            ) + "</tr>"

        html += "</table>"

        html += (
            "<p>POS profit and posted accounting profit "
            "are separate measures. Open sessions may not "
            "be posted in accounting. Purchase value is "
            "not cost of goods sold. Select gift card and "
            "eWallet issuance products before reporting.</p>"
        )

        self.result = Markup(html)

        return {
            "type": "ir.actions.act_window",
            "res_model": self._name,
            "res_id": self.id,
            "view_mode": "form",
            "target": "current",
        }
