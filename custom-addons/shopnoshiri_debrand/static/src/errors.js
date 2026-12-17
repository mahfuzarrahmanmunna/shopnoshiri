/** @odoo-module **/
/**
 * Every error dialog is titled "System Error"; the message itself stays underneath.
 * Covers server errors, validation errors, access errors, "Invalid Operation", warnings with a button,
 * network and timeout errors, and errors in the browser code. The "session expired" notice is not an error
 * and keeps its own title ("System Session Expired").
 */
import {
    ClientErrorDialog,
    Error504Dialog,
    ErrorDialog,
    NetworkErrorDialog,
    RedirectWarningDialog,
    RPCErrorDialog,
    WarningDialog,
} from "@web/core/errors/error_dialogs";
import { patch } from "@web/core/utils/patch";

export const ERROR_TITLE = "System Error";

for (const Dialog of [ErrorDialog, ClientErrorDialog, NetworkErrorDialog, RPCErrorDialog, Error504Dialog]) {
    Dialog.title = ERROR_TITLE;
}

patch(RPCErrorDialog.prototype, {
    inferTitle() {
        this.title = ERROR_TITLE;
    },
});

patch(WarningDialog.prototype, {
    inferTitle() {
        return ERROR_TITLE;
    },
});

patch(RedirectWarningDialog.prototype, {
    setup() {
        super.setup(...arguments);
        this.title = ERROR_TITLE;
    },
});
