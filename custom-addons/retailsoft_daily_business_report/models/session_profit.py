from odoo import api, models


class SessionProfit(models.AbstractModel):
    _inherit = "report.point_of_sale.report_saledetails"

    @api.model
    def get_sale_details(
        self, date_start=False, date_stop=False,
        config_ids=False, session_ids=False
    ):
        result = super().get_sale_details(
            date_start=date_start,
            date_stop=date_stop,
            config_ids=config_ids,
            session_ids=session_ids,
        )

        # Remove legacy financial values from the
        # public report response.
        for key in (
            "net_sales",
            "total_cogs",
            "gross_profit",
            "profit_complete",
            "profit_margin",
            "pending_cost_lines",
            "zero_cost_lines",
            "expected_profit",
        ):
            result.pop(key, None)

        result["rs_show_profit"] = False

        if not self.env.user.has_group(
            "account.group_account_manager"
        ):
            return result

        # Session reports only. Date-range reports retain
        # their original calculation and behavior.
        if not session_ids:
            return result

        sessions = self.env["pos.session"].search([
            ("id", "in", session_ids),
            ("company_id", "=", self.env.company.id),
        ])

        if set(sessions.ids) != set(session_ids):
            return result

        orders = self.env["pos.order"].search([
            ("session_id", "in", sessions.ids),
            ("company_id", "=", self.env.company.id),
            ("state", "in", ["paid", "done", "invoiced"]),
        ])

        if any(
            order.currency_id != self.env.company.currency_id
            for order in orders
        ):
            return result

        programs = self.env["loyalty.program"].sudo().with_context(
            active_test=False
        ).search([
            ("program_type", "in", ["gift_card", "ewallet"]),
            ("company_id", "in", [False, self.env.company.id]),
        ])

        issue_ids = set(
            programs.mapped("trigger_product_ids").ids
        )

        redemption_ids = set(
            programs.mapped(
                "payment_program_discount_product_id"
            ).ids
        )

        sales = 0.0
        stored_value = 0.0
        redemption = 0.0
        cost = 0.0
        missing = 0

        currency = self.env.company.currency_id

        for line in orders.mapped("lines"):
            amount = line.price_subtotal
            product_id = line.product_id.id

            if product_id in issue_ids:
                stored_value += amount
                continue

            if product_id in redemption_ids:
                redemption += amount
                continue

            sales += amount

            if not line.qty and currency.is_zero(amount):
                continue

            if line.product_id.default_code == "DISC":
                continue

            if (
                not line.is_total_cost_computed
                or currency.is_zero(line.total_cost)
            ):
                missing += 1
                continue

            cost += line.total_cost

        gross_profit = sales - cost

        result.update({
            "rs_show_profit": True,
            "rs_net_sales": currency.round(sales),
            "rs_stored_value": currency.round(stored_value),
            "rs_redemption": currency.round(redemption),
            "rs_cogs": currency.round(cost),
            "rs_gross_profit": currency.round(gross_profit),
            "rs_missing_cost": missing,
            "rs_profit_complete": missing == 0,
            "rs_margin": (
                gross_profit / sales * 100
                if sales > 0 else 0.0
            ),
        })

        return result
