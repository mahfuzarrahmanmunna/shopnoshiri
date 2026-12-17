/** @odoo-module **/

import { useState } from "@odoo/owl";
import { patch } from "@web/core/utils/patch";
import { _t } from "@web/core/l10n/translation";
import { AbstractAwaitablePopup } from "@point_of_sale/app/popup/abstract_awaitable_popup";
import { ProductScreen } from "@point_of_sale/app/screens/product_screen/product_screen";
import { DiscountButton } from "@pos_discount/overrides/components/discount_button/discount_button";
import { ErrorPopup } from "@point_of_sale/app/errors/popups/error_popup";

class GlobalDiscountPopup extends AbstractAwaitablePopup {
    static template = "nf_pos_discount.GlobalDiscountPopup";

    setup() {
        super.setup();
        this.state = useState({
            mode: "percentage",
            value: 0,
        });
    }

    get discountAmount() {
        const value = Number(this.state.value) || 0;
        const amount = this.state.mode === "percentage"
            ? this.props.base * value / 100
            : value;

        return Math.max(0, Math.min(this.props.base, amount));
    }

    getPayload() {
        return {
            mode: this.state.mode,
            value: Number(this.state.value),
        };
    }

    removeDiscount() {
        this.state.value = 0;
        this.confirm();
    }
}

async function openGlobalDiscount(screen) {
    const pos = screen.pos;
    const order = pos.get_order();

    if (!order) return;

    const error = (body) => screen.popup.add(ErrorPopup, {
        title: _t("Global Discount"),
        body,
    });

    const productId = pos.config.discount_product_id?.[0];

    if (!pos.config.module_pos_discount || !productId) {
        return error(_t(
            "Enable Global Discount and configure a Discount Product in POS Settings."
        ));
    }

    const lines = order.get_orderlines().filter(
        line => line.get_product().id !== productId &&
        (
            typeof line.isGlobalDiscountApplicable !== "function" ||
            line.isGlobalDiscountApplicable()
        )
    );

    const base = lines.reduce(
        (sum, line) => sum + line.get_price_with_tax(),
        0
    );

    if (!Number.isFinite(base) || base <= 0) {
        return error(_t("Add eligible products first."));
    }

    const result = await screen.popup.add(
        GlobalDiscountPopup,
        { base }
    );

    if (!result.confirmed || pos.get_order() !== order) {
        return;
    }

    const { mode, value } = result.payload;

    if (!Number.isFinite(value) ||
        value < 0 ||
        value > (mode === "percentage" ? 100 : base)) {
        return error(_t("Invalid discount value."));
    }

    const percentage = mode === "percentage"
        ? value
        : value * 100 / base;

    await DiscountButton.prototype.apply_discount.call(
        screen,
        percentage
    );
}

patch(ProductScreen.prototype, {
    async onNumpadClick(buttonValue) {
        if (
            buttonValue === "discount" &&
            this.pos.config.nf_enbale_price_discount
        ) {
            return openGlobalDiscount(this);
        }

        return super.onNumpadClick(...arguments);
    },
});

patch(DiscountButton.prototype, {
    async click() {
        if (this.pos.config.nf_enbale_price_discount) {
            return openGlobalDiscount(this);
        }

        return super.click(...arguments);
    },
});
