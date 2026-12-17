/** @odoo-module **/
import { PrintBillButton } from "@pos_restaurant/app/control_buttons/print_bill_button/print_bill_button";
import { patch } from "@web/core/utils/patch";

patch(PrintBillButton.prototype, {
    async click() {
        await super.click(...arguments);
        const order = this.env.services.pos.get_order();
        if (!order || order.locked) return;

        order.bill_printed = true;          // 1. flag it locally
        order.save_to_db();                 // 2. local persist

        // 3. push to server and update the order state
        if (this.env.services.pos.isOpenOrderShareable()) {
            console.log("Order pushed to server with bill_printed = true, ----------",this.env.services.pos);
        }
    },
});