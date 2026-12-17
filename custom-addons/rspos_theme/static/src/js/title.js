/** @odoo-module **/
// Replace the default "Odoo" browser-tab title with the product name.

import { registry } from "@web/core/registry";

const BRAND = "Shopnoshiri";

const brandTitleService = {
    dependencies: ["title"],
    start(env, { title }) {
        const setParts = title.setParts.bind(title);
        title.setParts = (parts) => {
            if ("zopenerp" in parts) {
                parts = { ...parts, zopenerp: BRAND };
            }
            setParts(parts);
        };
        title.setParts({ zopenerp: BRAND });
    },
};

registry.category("services").add("rspos_brand_title", brandTitleService);
