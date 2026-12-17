/** @odoo-module **/
import { Order } from "@point_of_sale/app/store/models";
import { patch } from "@web/core/utils/patch";
patch(Order.prototype, {
    export_for_printing() {
        const data = super.export_for_printing(...arguments);
        const c = this.pos.config;
        if (c.rs_custom_receipt) {
            data.rsReceiptStyle = `width:${c.rs_receipt_width}mm !important;max-width:none !important;min-height:${c.rs_receipt_height}mm;padding:${c.rs_receipt_margin}mm;box-sizing:border-box;`;
        }
        return data;
    },
});
