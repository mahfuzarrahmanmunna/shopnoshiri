/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { ActionpadWidget } from "@point_of_sale/app/screens/product_screen/action_pad/action_pad";

patch(ActionpadWidget.prototype, {
    async submitOrder() {
        if (!this.clicked) {
            this.clicked = true;
            const order = this.pos.get_order();
            try {
                if (order) {
                    order.bill_printed = true; // Set bill_printed to true
                    order.save_to_db(); // Persist locally
                    await this.pos.sendOrderInPreparationUpdateLastChange(order);
                    // Redirect to the TicketScreen
                    this.pos.showScreen('TicketScreen');
                }
            } finally {
                this.clicked = false;
            }
        }
    },
});