/** @odoo-module **/

const brandIcon =
    "/retailsoft_premium_ui/static/src/img/system.svg";

function applyPosBranding() {

    const title = document.title.replace(
        /\bOdoo\b/gi, "System"
    );

    if (document.title !== title) {
        document.title = title;
    }

    for (const img of document.querySelectorAll(
        ".pos .pos-topheader img, " +
        ".pos .pos-logo, " +
        ".pos-topheader img"
    )) {

        const src = img.getAttribute("src") || "";

        if (
            /odoo_logo/i.test(src) ||
            /odoo-logo/i.test(src) ||
            img.classList.contains("pos-logo")
        ) {

            if (src !== brandIcon) {
                img.setAttribute("src", brandIcon);
            }

            if (img.alt !== "System") {
                img.alt = "System";
            }
        }
    }

    for (const icon of document.querySelectorAll(
        'link[rel~="icon"]'
    )) {
        if (icon.getAttribute("href") !== brandIcon) {
            icon.setAttribute("href", brandIcon);
        }
    }
}

let pending = false;

function scheduleBranding() {
    if (pending) return;

    pending = true;

    requestAnimationFrame(() => {
        pending = false;
        applyPosBranding();
    });
}

function startBranding() {

    applyPosBranding();

    new MutationObserver(scheduleBranding).observe(
        document.documentElement,
        {
            childList: true,
            subtree: true,
            attributes: true,
            attributeFilter: ["src", "href"]
        }
    );
}

if (document.readyState === "loading") {
    document.addEventListener(
        "DOMContentLoaded",
        startBranding,
        { once: true }
    );
} else {
    startBranding();
}
