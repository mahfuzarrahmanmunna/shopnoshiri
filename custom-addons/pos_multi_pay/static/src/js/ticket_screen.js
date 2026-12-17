/** @odoo-module */

import { TicketScreen } from "@point_of_sale/app/screens/ticket_screen/ticket_screen";
import { registry } from "@web/core/registry";
import { useState } from "@odoo/owl";
import { ErrorPopup } from "@point_of_sale/app/errors/popups/error_popup";
import { _t } from "@web/core/l10n/translation";

export class CustomTicketScreen extends TicketScreen {
    setup() {
        super.setup();
        // Initialize a separate reactive state for selected orders
        this.selectionState = useState({
            selectedOrdersUids: new Set(),
        });
        // Preserve the original _state.ui for other functionalities
        this._state.ui.selectedOrderlineIds = this._state.ui.selectedOrderlineIds || {};
    }

    // Bind toggleSelectOrder to the component instance
    toggleSelectOrder = (order) => {
        if (!this.selectionState) {
            console.error("selectionState is not initialized");
            return;
        }
        if (this.isBasicUser()) {
            return; // Skip for basic users
        }
        if (order.locked) {
            return; // Don't allow selecting locked orders
        }
        if (this.selectionState.selectedOrdersUids.has(order.uid)) {
            this.selectionState.selectedOrdersUids.delete(order.uid);
        } else {
            this.selectionState.selectedOrdersUids.add(order.uid);
        }
    };

    isOrderSelected(order) {
        return !this.isBasicUser() && (this.selectionState?.selectedOrdersUids.has(order.uid) || false);
    }

    isBasicUser() {
        const currentEmployee = this.pos.get_cashier();
        const basicIDs = this.pos.config.basic_employee_ids || [];
        return currentEmployee && basicIDs.includes(currentEmployee.id);
    }

    async onMergeAndPay() {
        if (this.isBasicUser()) {
            await this.popup.add(ErrorPopup, {
                title: _t("Access Denied"),
                body: _t("This feature is only available to advanced users."),
            });
            return;
        }

        const selectedUids = Array.from(this.selectionState.selectedOrdersUids);
        const selectedOrders = this._getOrderList().filter((o) => selectedUids.includes(o.uid) && !o.locked);

        if (selectedOrders.length < 2) {
            await this.popup.add(ErrorPopup, {
                title: _t("Select Multiple Orders"),
                body: _t("Please select at least two ongoing orders to merge."),
            });
            return;
        }

        // Check same partner
        const partners = new Set(selectedOrders.map((o) => o.get_partner()?.id || null));
        if (partners.size > 1) {
            await this.popup.add(ErrorPopup, {
                title: _t("Different Customers"),
                body: _t("Selected orders have different customers. Cannot merge."),
            });
            return;
        }

        // Check same table (for restaurant mode)
        const tables = new Set(selectedOrders.map((o) => o.table?.id || null));
        if (tables.size > 1) {
            await this.popup.add(ErrorPopup, {
                title: _t("Different Tables"),
                body: _t("Selected orders are from different tables. Cannot merge."),
            });
            return;
        }

        // Create new merged order
        const mergedOrder = this.pos.add_new_order();

        // Set partner if any
        const partner = selectedOrders[0].get_partner();
        if (partner) {
            mergedOrder.set_partner(partner);
        }

        // Set table if any
        const table = selectedOrders[0].table;
        if (table) {
            mergedOrder.table = table;
        }

        // Merge lines (group by product, taxes, price_unit, discount)
        const bucket = new Map();
        for (const order of selectedOrders) {
            for (const line of order.get_orderlines()) {
                const taxIds = line.get_taxes().map((t) => t.id).sort().join(",");
                const key = `${line.product.id}|${taxIds}|${line.price_unit}|${line.discount}`;
                if (!bucket.has(key)) {
                    bucket.set(key, { qty: 0, line });
                }
                bucket.get(key).qty += line.get_quantity();
            }
        }

        for (const [, data] of bucket) {
            const options = {
                quantity: data.qty,
                price: data.line.price_unit,
                discount: data.line.discount,
                merge: false,
            };
            await mergedOrder.add_product(data.line.product, options);
        }

        // Remove original orders
        for (const order of selectedOrders) {
            if (order === this.pos.get_order()) {
                this._selectNextOrder(order);
            }
            this.pos.removeOrder(order);
        }

        // Clear selection
        this.selectionState.selectedOrdersUids.clear();

        // Set merged order as current and go to PaymentScreen
        this.pos.set_order(mergedOrder);
        this.pos.showScreen("PaymentScreen");
    }
}

registry.category("pos_screens").add("TicketScreen", CustomTicketScreen, { force: true });