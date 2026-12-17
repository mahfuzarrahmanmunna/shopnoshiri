/** @odoo-module **/

import { OrderReceipt } from "@point_of_sale/app/screens/receipt_screen/receipt/order_receipt";
import { TicketScreen } from "@point_of_sale/app/screens/ticket_screen/ticket_screen";
import { patch } from "@web/core/utils/patch";
import { _t } from "@web/core/l10n/translation";

patch(TicketScreen.prototype, {
    /* ---------- Existing helpers – unchanged ---------- */
    isBasicUser() {
        const currentEmployee = this.pos.get_cashier();
        const basicIDs = this.pos.config.basic_employee_ids || [];
        return currentEmployee && basicIDs.includes(currentEmployee.id);
    },

    /* ---------- New button handlers ---------- */
    onClickPayment(order) {
        if (!order) return;
        // Navigate to payment screen with this order
        this.pos.set_order(order);
        this.pos.showScreen('PaymentScreen');
    },

    /* ---------- FIXED DESKTOP / MOBILE BILL BUTTON ---------- */
    async onClickBill(order) {
        if (!order) return;

        // 1. flag & local persist
        order.bill_printed = true;
        order.save_to_db();
        if (this.env.services.pos.isOpenOrderShareable()) {
            console.log("Order pushed to server with bill_printed = true, ----------",this.env.services.pos);
        }

        // 2. PRINT  (same as PrintBillButton)
        const printed = await this.env.services.printer.print(
            OrderReceipt,
            { data: order.export_for_printing(), formatCurrency: this.env.utils.formatCurrency }
        );
        // 2. FALLBACK TO BillScreen (printer failed)
        if (!printed) {
            const prevOrder = this.pos.get_order();   // save
            this.pos.set_order(order);                // activate target order

            /*  NEW: give BillScreen time to mount before we restore  */
            const tempScreenProm = new Promise(res =>
                this.env.services.pos.showTempScreen("BillScreen", {}, res)
            );
            await tempScreenProm;                     // <-- resolves when user closes screen
            this.pos.set_order(prevOrder);            // now safe to restore
        }

        // 3. SAVE TO SERVER  (draft or already synced)
        if (this.env.services.pos.isOpenOrderShareable()) {
            if (order.backendId) {   // existing draft – update only the flag
                await this.env.services.orm.write(
                    "pos.order",
                    [order.backendId],
                    { bill_printed: true }
                );
            } else {                 // never pushed – push whole order
                await this.pos.push_single_order(order);
            }
            console.log("bill_printed saved to DB for order", order.name);
        }
    },

    /* ---------- Existing overrides – untouched ---------- */
    onClickOrder(order) {
        if (this.isBasicUser() && order.bill_printed) {
            console.warn("Order selection blocked for basic user:", this.pos.get_cashier()?.name);
            return;
        }
        this._state.ui.selectedOrder = order;
        this.numberBuffer.reset();
        if ((!order || order.locked) && !this.getSelectedOrderlineId()) {
            const firstLine = this._state.ui.selectedOrder?.get_orderlines()?.[0];
            if (firstLine) {
                this._state.ui.selectedOrderlineIds[order.backendId] = firstLine.id;
            }
        }
    },

    onDblClickOrder(order) {
        if (this.isBasicUser() && order.bill_printed) {
            console.warn("Order loading blocked for basic user:", this.pos.get_cashier()?.name);
            return;
        }
        if (!order || !order.locked) {
            super._setOrder(order);
        } else {
            console.log("Order is locked, no action taken.");
        }
    },

    _setOrder(order) {
        if (this.isBasicUser() && order.bill_printed) {
            console.warn("Load action blocked for basic user:", this.pos.get_cashier()?.name);
            return;
        }
        super._setOrder(order);
    },

    /* ---------- Existing filter & state helpers – unchanged ---------- */
    _getOrderStates() {
        const states = super._getOrderStates();
        states.set("BILLED", { text: _t("Billed"), indented: true });
        return states;
    },

    getFilteredOrderList() {
        if (this._state.ui.filter === "SYNCED") return this._state.syncedOrders.toShow;
        const filterCheck = (order) => {
            if (this._state.ui.filter && this._state.ui.filter !== "ACTIVE_ORDERS") {
                if (this._state.ui.filter === "BILLED") return order.bill_printed === true;
                const screen = order.get_screen_data();
                return this._state.ui.filter === this._getScreenToStatusMap()[screen.name];
            }
            return true;
        };
        const { fieldName, searchTerm } = this._state.ui.searchDetails;
        const searchField = this._getSearchFields()[fieldName];
        const searchCheck = (order) => {
            if (!searchField) return true;
            const repr = searchField.repr(order);
            if (repr === null) return true;
            if (!searchTerm) return true;
            return repr?.toString().toLowerCase().includes(searchTerm.toLowerCase());
        };
        return this._getOrderList().filter(o => filterCheck(o) && searchCheck(o));
    },

    _computeSyncedOrdersDomain() {
        let { fieldName, searchTerm } = this._state.ui.searchDetails;
        if (!searchTerm) {
            return this._state.ui.filter === "BILLED" ? [['bill_printed', '=', true]] : [];
        }
        const searchField = this._getSearchFields()[fieldName];
        if (searchField) {
            if (searchField.formatSearch) searchTerm = searchField.formatSearch(searchTerm);
            let domain = [[searchField.modelField, "ilike", `%${searchTerm}%`]];
            if (this._state.ui.filter === "BILLED") domain = ['&', ('bill_printed', '=', true)].concat(domain);
            return domain;
        }
        return [];
    },

    async onMounted() {
        await super.onMounted(...arguments);
        await this._loadDraftBilledOrders();
        this.onFilterSelected(this._state.ui.filter);
    },

    async _loadDraftBilledOrders() {
        try {
            const orders_json = await this.orm.call('pos.order', 'search_draft_billed_orders', [this.pos.config.id]);
            for (const json of orders_json || []) {
                if (!this.pos.orders.some(o => o.backendId === json.id)) {
                    const order = new (this.pos.Order)({ env: this.env }, { pos: this.pos, json });
                    this.pos.orders.add(order);
                    console.log('Loaded draft billed order:', json.name, 'bill_printed:', order.bill_printed);
                }
            }
            this._state.ui.selectedOrder = this.pos.get_order();
        } catch (e) {
            console.error('Error loading draft billed orders:', e);
        }
    },

    shouldHideDeleteButton(order) {
        return order.bill_printed === true || super.shouldHideDeleteButton(order);
    },
});