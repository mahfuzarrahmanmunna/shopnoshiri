/** @odoo-module **/
// Odoo 17 bug guard: some actions are only meant to be opened from a button
// that passes `active_id(s)` in memory (e.g. mail "Other activities" from the
// activity menu, stock "Current Stock"). Their `action=<id>` stays in the URL,
// so a page reload re-opens them without that context and crashes with
//   EvalError: Name 'active_ids' is not defined
// Instead of crashing, fall back to the default app (Point of Sale).

import { patch } from "@web/core/utils/patch";
import { WebClient } from "@web/webclient/webclient";

patch(WebClient.prototype, {
    async loadRouterState() {
        try {
            return await super.loadRouterState(...arguments);
        } catch (error) {
            if (error instanceof EvalError && /\bactive_ids?\b/.test(error.message)) {
                console.warn("Shopnoshiri: URL action needs a selection; opening the default app.", error.message);
                return this._loadDefaultApp();
            }
            throw error;
        }
    },
});
