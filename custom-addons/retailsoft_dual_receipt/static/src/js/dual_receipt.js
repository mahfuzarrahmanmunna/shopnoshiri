/** @odoo-module **/

import { OrderReceipt } from "@point_of_sale/app/screens/receipt_screen/receipt/order_receipt";
import { ReceiptScreen } from "@point_of_sale/app/screens/receipt_screen/receipt_screen";
import { patch } from "@web/core/utils/patch";
import { Component, xml } from "@odoo/owl";

class RetailSoftShortReceipt extends Component {
    static template = xml`
        <div class="pos-receipt" style="font-size:12px;color:#000;">
            <div style="text-align:center;">
                <strong style="font-size:18px;"
                    t-esc="props.data.headerData.company.name"/>
                <div t-if="props.data.headerData.company.phone"
                    t-esc="props.data.headerData.company.phone"/>
                <div t-esc="props.data.name"/>
                <div t-esc="props.data.date"/>
            </div>

            <div style="border-top:1px dashed #000;margin:8px 0;"/>

            <table style="width:100%;font-size:12px;">
                <thead>
                    <tr>
                        <th style="text-align:left;">Item</th>
                        <th style="text-align:right;">Qty</th>
                        <th style="text-align:right;">Amount</th>
                    </tr>
                </thead>
                <tbody>
                    <tr t-foreach="props.orderlines || []"
                        t-as="line" t-key="line_index">
                        <td t-esc="line.productName"/>
                        <td style="text-align:right;"
                            t-esc="line.qty"/>
                        <td style="text-align:right;"
                            t-esc="line.price"/>
                    </tr>
                </tbody>
            </table>

            <div style="border-top:1px dashed #000;margin:8px 0;"/>

            <div style="font-size:16px;font-weight:bold;">
                TOTAL
                <span style="float:right;"
                    t-esc="props.pos.env.utils.formatCurrency(props.data.amount_total)"/>
            </div>

            <div t-foreach="props.paymentlines || []"
                t-as="payment" t-key="payment_index">
                <span t-esc="payment.name"/>
                <span style="float:right;"
                    t-esc="props.pos.env.utils.formatCurrency(payment.amount)"/>
            </div>

            <div t-if="props.data.change">
                Change
                <span style="float:right;"
                    t-esc="props.pos.env.utils.formatCurrency(props.data.change)"/>
            </div>

            <div style="border-top:1px dashed #000;margin:8px 0;"/>

            <div style="text-align:center;">
                Thank You! Please Visit Again.
                <div style="font-size:10px;">
                    Developed by TechnoCastles
                </div>
            </div>
        </div>
    `;
}

patch(OrderReceipt.prototype, {
    get isTrue() {
        if (this.props.data.retailsoftReceiptType === "short") {
            return false;
        }
        return super.isTrue;
    },

    get templateComponent() {
        if (this.props.data.retailsoftReceiptType === "short") {
            return RetailSoftShortReceipt;
        }
        return super.templateComponent;
    },
});

patch(ReceiptScreen.prototype, {
    async printShortReceipt() {
        const order = this.currentOrder;

        const isPrinted = await this.printer.print(
            OrderReceipt,
            {
                data: {
                    ...order.export_for_printing(),
                    retailsoftReceiptType: "short",
                    isBill: this.isBill,
                },
                formatCurrency: this.env.utils.formatCurrency,
            },
            { webPrintFallback: true }
        );

        if (isPrinted) {
            order._printed = true;
        }
    },
});
EOFcat > custom-addons/retailsoft_dual_receipt/static/src/js/dual_receipt.js <<'EOF'
/** @odoo-module **/

import { OrderReceipt } from "@point_of_sale/app/screens/receipt_screen/receipt/order_receipt";
import { ReceiptScreen } from "@point_of_sale/app/screens/receipt_screen/receipt_screen";
import { patch } from "@web/core/utils/patch";
import { Component, xml } from "@odoo/owl";

class RetailSoftShortReceipt extends Component {
    static template = xml`
        <div class="pos-receipt" style="font-size:12px;color:#000;">
            <div style="text-align:center;">
                <strong style="font-size:18px;"
                    t-esc="props.data.headerData.company.name"/>
                <div t-if="props.data.headerData.company.phone"
                    t-esc="props.data.headerData.company.phone"/>
                <div t-esc="props.data.name"/>
                <div t-esc="props.data.date"/>
            </div>

            <div style="border-top:1px dashed #000;margin:8px 0;"/>

            <table style="width:100%;font-size:12px;">
                <thead>
                    <tr>
                        <th style="text-align:left;">Item</th>
                        <th style="text-align:right;">Qty</th>
                        <th style="text-align:right;">Amount</th>
                    </tr>
                </thead>
                <tbody>
                    <tr t-foreach="props.orderlines || []"
                        t-as="line" t-key="line_index">
                        <td t-esc="line.productName"/>
                        <td style="text-align:right;"
                            t-esc="line.qty"/>
                        <td style="text-align:right;"
                            t-esc="line.price"/>
                    </tr>
                </tbody>
            </table>

            <div style="border-top:1px dashed #000;margin:8px 0;"/>

            <div style="font-size:16px;font-weight:bold;">
                TOTAL
                <span style="float:right;"
                    t-esc="props.pos.env.utils.formatCurrency(props.data.amount_total)"/>
            </div>

            <div t-foreach="props.paymentlines || []"
                t-as="payment" t-key="payment_index">
                <span t-esc="payment.name"/>
                <span style="float:right;"
                    t-esc="props.pos.env.utils.formatCurrency(payment.amount)"/>
            </div>

            <div t-if="props.data.change">
                Change
                <span style="float:right;"
                    t-esc="props.pos.env.utils.formatCurrency(props.data.change)"/>
            </div>

            <div style="border-top:1px dashed #000;margin:8px 0;"/>

            <div style="text-align:center;">
                Thank You! Please Visit Again.
                <div style="font-size:10px;">
                    Developed by TechnoCastles
                </div>
            </div>
        </div>
    `;
}

patch(OrderReceipt.prototype, {
    get isTrue() {
        if (this.props.data.retailsoftReceiptType === "short") {
            return false;
        }
        return super.isTrue;
    },

    get templateComponent() {
        if (this.props.data.retailsoftReceiptType === "short") {
            return RetailSoftShortReceipt;
        }
        return super.templateComponent;
    },
});

patch(ReceiptScreen.prototype, {
    async printShortReceipt() {
        const order = this.currentOrder;

        const isPrinted = await this.printer.print(
            OrderReceipt,
            {
                data: {
                    ...order.export_for_printing(),
                    retailsoftReceiptType: "short",
                    isBill: this.isBill,
                },
                formatCurrency: this.env.utils.formatCurrency,
            },
            { webPrintFallback: true }
        );

        if (isPrinted) {
            order._printed = true;
        }
    },
});
