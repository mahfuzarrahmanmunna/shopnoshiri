/** @odoo-module **/
import { Dialog } from "@web/core/dialog/dialog";
import { registry } from "@web/core/registry";
import { patch } from "@web/core/utils/patch";
import { WebClient } from "@web/webclient/webclient";
import "@web/webclient/user_menu/user_menu_items";
import { BRAND } from "@shopnoshiri_debrand/terms";

// browser tab: "Sales - System" instead of the vendor name
patch(WebClient.prototype, {
    setup() {
        super.setup(...arguments);
        this.title.setParts({ zopenerp: BRAND });
    },
});

// title of dialogs that set none
Dialog.defaultProps = { ...Dialog.defaultProps, title: BRAND };

// user menu (top right): links to the vendor's documentation, support and online account
const userMenu = registry.category("user_menuitems");
for (const key of ["documentation", "support", "odoo_account"]) {
    if (userMenu.contains(key)) {
        userMenu.remove(key);
    }
}
