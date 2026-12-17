/** @odoo-module */

import { ActionpadWidget } from "@point_of_sale/app/screens/product_screen/action_pad/action_pad";
import { PaymentScreen } from "@point_of_sale/app/screens/payment_screen/payment_screen";
import { patch } from "@web/core/utils/patch";
import { onMounted, onWillUnmount } from "@odoo/owl";

// ✅ Shared state at the top
let barcodeBuffer = "";
let scanStartTime = null;

patch(ActionpadWidget.prototype, {
    setup() {
        super.setup();

        onMounted(() => {
            document.addEventListener("keydown", this.handleKeyDown);
        });

        onWillUnmount(() => {
            document.removeEventListener("keydown", this.handleKeyDown);
        });
    },

    handleKeyDown(event) {
        const key = event.key;
        const now = Date.now();

        // Start scan timer if first key
        if (!scanStartTime) {
            scanStartTime = now;
        }

        // Build barcode buffer for normal characters
        if (key.length === 1) {
            barcodeBuffer += key;
        }

        // Handle Enter
        if (key === "Enter") {
            const duration = now - scanStartTime;
            const isScan = barcodeBuffer.length >= 3 && duration <= 400;

            // console.log("🔍 Key:", key, "Buffer:", barcodeBuffer, "Duration:", duration, "Is Barcode Scan:", isScan);

            // Reset for next scan/input
            barcodeBuffer = "";
            scanStartTime = null;

            if (isScan) {
                // console.log("⛔ Barcode scan detected – skipping Pay trigger");
                return;
            }

            // Manual Enter logic
            const modal = document.querySelector(".popup.popup-textarea");
            if (modal && modal.style.display !== "none") {
                const okButton = modal.querySelector(".btn-secondary:nth-child(2)");
                const inputField = modal.querySelector(".product_price");
                if (inputField) inputField.focus();
                if (okButton) {
                    okButton.click();
                    return;
                }
            }

            const payButton = document.querySelector(".pay-order-button");
            if (payButton) {
                payButton.click();
            }
        }
    },
});

// Patch PaymentScreen to trigger Validate button on Enter
patch(PaymentScreen.prototype, {
    setup() {
        super.setup();

        // Add keyboard event listener on mount
        onMounted(() => {
            document.addEventListener("keydown", this.handleKeyDown);
        });

        // Remove keyboard event listener on unmount
        onWillUnmount(() => {
            document.removeEventListener("keydown", this.handleKeyDown);
        });
    },

    // Handle keydown event for Validate button and modal OK button
    handleKeyDown(event) {
        if (event.key === "Enter") {
            const modal = document.querySelector(".popup.popup-textarea");
            if (modal && modal.style.display !== "none") {
                const okButton = modal.querySelector(".btn-secondary:nth-child(2)");
                const inputField = modal.querySelector(".product_price");
                if (inputField) inputField.focus();
                if (okButton) {
                    okButton.click();
                    return;
                }
            }
            const validateButton = document.querySelector(".validation, .validation-button");
            if (validateButton) {
                validateButton.click();
            }
        }
    },
});