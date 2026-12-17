/** @odoo-module **/
// Shopnoshiri workspace shell: a left app sidebar plus a searchable
// "Workspace" launcher. Rendered inside the WebClient (see app_rail.xml), so it
// follows Odoo's menu service instead of scraping the DOM.

import { Component, onMounted, onWillUnmount, useEffect, useRef, useState } from "@odoo/owl";
import { browser } from "@web/core/browser/browser";
import { useBus, useService } from "@web/core/utils/hooks";
import { WebClient } from "@web/webclient/webclient";

const COMPACT_KEY = "shopnoshiri.rail.compact";

// Line icons (24x24, stroke). Exact menu xmlids first, then name patterns.
const ICONS = {
    discuss:   "M4 4h16v12H9l-5 4zM8 8h8M8 12h5",
    contacts:  "M6 3h12a1 1 0 0 1 1 1v16a1 1 0 0 1-1 1H6zM12 12.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5M8.5 17.5a3.5 3 0 0 1 7 0M4 7h2M4 12h2M4 17h2",
    sales:     "M3 20h18M5 16l4.5-4.5 3.5 3 6.5-7.5M15 7h4v4",
    dashboard: "M3 3h8v8H3zM14 3h7v5h-7zM3 14h8v7H3zM14 11h7v10h-7z",
    pos:       "M3 4h2l2.6 11.2a1 1 0 0 0 1 .8h9.7a1 1 0 0 0 1-.7L21 8H6.2M9.5 20.5h.01M17.5 20.5h.01",
    account:   "M6 3h12v18l-3-2-3 2-3-2-3 2zM9 8h6M9 12h6M9 16h3",
    purchase:  "M5 8h14l-1 12H6zM9 8V6a3 3 0 0 1 6 0v2",
    inventory: "M3 7.5 12 3l9 4.5v9L12 21l-9-4.5zM3 7.5l9 4.5 9-4.5M12 12v9",
    employees: "M12 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7M5 20v-1a7 5.5 0 0 1 14 0v1",
    apps:      "M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z",
    settings:  "M4 6h9M17 6h3M4 12h3M11 12h9M4 18h11M19 18h1M15 4v4M9 10v4M17 16v4",
    generic:   "M12 3l9 5v8l-9 5-9-5V8zM3 8l9 5 9-5M12 13v8",
};
const BY_XMLID = {
    "mail.menu_root_discuss": "discuss",
    "contacts.menu_contacts": "contacts",
    "sale.sale_menu_root": "sales",
    "spreadsheet_dashboard.spreadsheet_dashboard_menu_root": "dashboard",
    "point_of_sale.menu_point_root": "pos",
    "account.menu_finance": "account",
    "purchase.menu_purchase_root": "purchase",
    "stock.menu_stock_root": "inventory",
    "hr.menu_hr_root": "employees",
    "base.menu_management": "apps",
    "base.menu_administration": "settings",
};
const BY_PATTERN = [
    [/discuss|mail/, "discuss"], [/contact/, "contacts"], [/sale|crm/, "sales"],
    [/dashboard|spreadsheet/, "dashboard"], [/point_of_sale|pos/, "pos"],
    [/account|invoic/, "account"], [/purchase/, "purchase"], [/stock|inventory/, "inventory"],
    [/hr|employee/, "employees"], [/setting|administration/, "settings"],
];

export function iconPathFor(app) {
    const key = BY_XMLID[app.xmlid]
        || BY_PATTERN.find(([re]) => re.test(`${app.xmlid} ${app.name}`.toLowerCase()))?.[1]
        || "generic";
    return ICONS[key];
}

export class AppRail extends Component {
    static template = "rspos_theme.AppRail";
    static props = {};

    setup() {
        this.menu = useService("menu");
        this.state = useState({
            compact: browser.localStorage.getItem(COMPACT_KEY) === "1",
            launcher: false,
            query: "",
        });
        this.searchRef = useRef("search");
        this.iconPathFor = iconPathFor;

        useBus(this.env.bus, "MENUS:APP-CHANGED", () => this.render());

        onMounted(() => document.body.classList.add("sd-rail-on"));
        onWillUnmount(() => document.body.classList.remove("sd-rail-on", "sd-rail-compact"));
        useEffect(
            (compact) => {
                document.body.classList.toggle("sd-rail-compact", compact);
                browser.localStorage.setItem(COMPACT_KEY, compact ? "1" : "0");
            },
            () => [this.state.compact]
        );
        useEffect(
            (open) => {
                if (!open) {
                    return;
                }
                this.searchRef.el?.focus();
                const onKey = (ev) => ev.key === "Escape" && this.closeLauncher();
                browser.addEventListener("keydown", onKey);
                return () => browser.removeEventListener("keydown", onKey);
            },
            () => [this.state.launcher]
        );
    }

    get apps() {
        return this.menu.getApps();
    }

    get currentAppId() {
        return this.menu.getCurrentApp()?.id;
    }

    get filteredApps() {
        const q = this.state.query.trim().toLowerCase();
        return q ? this.apps.filter((a) => a.name.toLowerCase().includes(q)) : this.apps;
    }

    get today() {
        return new Intl.DateTimeFormat(undefined, { dateStyle: "full" }).format(new Date());
    }

    openApp(app) {
        this.state.launcher = false;
        this.state.query = "";
        this.menu.selectMenu(app);
    }

    toggleCompact() {
        this.state.compact = !this.state.compact;
    }

    openLauncher() {
        this.state.launcher = true;
    }

    closeLauncher() {
        this.state.launcher = false;
        this.state.query = "";
    }

    onSearchKeydown(ev) {
        if (ev.key === "Enter" && this.filteredApps.length) {
            this.openApp(this.filteredApps[0]);
        }
    }
}

WebClient.components = { ...WebClient.components, AppRail };
