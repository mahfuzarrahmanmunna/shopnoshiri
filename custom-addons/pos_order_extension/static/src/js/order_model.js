/** @odoo-module **/

import { Order } from "@point_of_sale/app/store/models";
import { patch } from "@web/core/utils/patch";

patch(Order.prototype, {
    setup() {
        super.setup(...arguments);
        this.bill_printed = this.bill_printed || false;
    },
    init_from_JSON(json) {
        super.init_from_JSON(...arguments);
        this.bill_printed = json.bill_printed || false;
    },
    export_as_JSON() {
        const json = super.export_as_JSON(...arguments);
        json.bill_printed = this.bill_printed;
        return json;
    },
});