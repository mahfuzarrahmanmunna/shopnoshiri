/** @odoo-module **/
/**
 * Every visible word in the browser goes through _t(): the strings in the code and the text of every
 * screen template. _t() looks the term up in translatedTerms and falls back to the term itself.
 * A lookup that finds no translation continues to the object's prototype, so a prototype that answers
 * for terms containing the vendor name swaps the word for every language, English included.
 * Translations that exist (Bangla) are fixed on the server before they are sent.
 */
import { translatedTerms } from "@web/core/l10n/translation";

export const BRAND = "System";

export function debrand(text) {
    return typeof text === "string" ? text.replaceAll("Odoo", BRAND).replaceAll("ODOO", BRAND.toUpperCase()) : text;
}

const fallback = Object.getPrototypeOf(translatedTerms);
if (!fallback || !fallback.__shopnoshiriDebrand) {
    Object.setPrototypeOf(
        translatedTerms,
        new Proxy(
            { __shopnoshiriDebrand: true },
            {
                get(target, key, receiver) {
                    if (typeof key === "string" && (key.includes("Odoo") || key.includes("ODOO"))) {
                        return debrand(key);
                    }
                    return Reflect.get(target, key, receiver);
                },
            }
        )
    );
}
