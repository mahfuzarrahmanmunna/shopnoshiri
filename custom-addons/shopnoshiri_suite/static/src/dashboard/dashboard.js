/** @odoo-module **/
import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

const CHANNELS = [
    { key: "web", label: "Website" },
    { key: "till", label: "Counter" },
    { key: "direct", label: "Sales team" },
];

export class ShopDashboard extends Component {
    static template = "shopnoshiri_suite.Dashboard";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.channels = CHANNELS;
        this.state = useState({ data: null, hover: null, table: false, days: 30 });
        onWillStart(() => this.load(30));
    }
    async load(days) {
        this.state.days = days;
        this.state.data = await this.orm.call("shopnoshiri.dashboard", "get_data", [days]);
    }
    money(v) {
        const s = Math.abs(v || 0).toLocaleString("en-IN", { maximumFractionDigits: 0 });
        return `${v < 0 ? "−" : ""}${this.state.data.symbol}${s}`;
    }
    get empty() {
        return !this.state.data.series.some((d) => d.web + d.till + d.direct > 0);
    }
    get chart() {
        const W = 900, H = 240, L = 64, B = 26, T = 10, s = this.state.data.series;
        const raw = Math.max(1, ...s.map((d) => d.web + d.till + d.direct));
        const p = 10 ** Math.floor(Math.log10(raw));
        const max = [1, 2, 2.5, 5, 10].map((k) => k * p).find((k) => k >= raw);
        const y = (v) => H - B - (v / max) * (H - B - T), step = (W - L) / s.length, w = Math.min(24, step * 0.66);
        return {
            W, H, L, step, base: H - B,
            ticks: [0, 0.5, 1].map((k) => ({ y: y(k * max), label: this.money(k * max) })),
            bars: s.map((d, i) => {
                let acc = 0;
                const x = L + i * step + (step - w) / 2, segs = [];
                for (const c of CHANNELS) {
                    if (d[c.key] > 0) {
                        const y1 = y(acc + d[c.key]), y0 = y(acc);
                        segs.push({ key: c.key, x, y: y1, w, h: Math.max(1, y0 - y1 - (acc ? 2 : 0)) });
                        acc += d[c.key];
                    }
                }
                return { i, d, segs, hx: L + i * step, cx: L + i * step + step / 2, tick: i % Math.ceil(s.length / 8) === 0, total: acc };
            }),
        };
    }
    get tip() {
        const b = this.chart.bars[this.state.hover];
        return b && { ...b, left: Math.min(82, Math.max(8, (b.cx / this.chart.W) * 100)) };
    }
    get maxTop() {
        return Math.max(1, ...this.state.data.top.map((t) => t.total));
    }
    open(xmlid) {
        this.action.doAction(xmlid);
    }
    list(name, model, domain) {
        this.action.doAction({ type: "ir.actions.act_window", name, res_model: model, views: [[false, "list"], [false, "form"]], domain });
    }
    get todos() {
        const t = this.state.data.todo, go = this.list.bind(this);
        return [
            { n: t.ship, label: "orders to ship", on: () => go("To ship", "stock.picking", [["picking_type_code", "=", "outgoing"], ["state", "in", ["confirmed", "assigned", "waiting"]]]) },
            { n: t.unpaid, label: "web orders waiting for payment", on: () => go("Waiting for payment", "sale.order", [["state", "=", "sent"], ["website_id", "!=", false]]) },
            { n: t.invoice, label: "orders to invoice", on: () => go("To invoice", "sale.order", [["invoice_status", "=", "to invoice"]]) },
            { n: t.receive, label: "deliveries to receive", on: () => go("To receive", "stock.picking", [["picking_type_code", "=", "incoming"], ["state", "=", "assigned"]]) },
            { n: t.short, label: "products to reorder", on: () => this.open("stock.action_orderpoint_replenish") },
        ];
    }
}
registry.category("actions").add("shopnoshiri_dashboard", ShopDashboard);
