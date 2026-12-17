/** @odoo-module **/

import { registry } from "@web/core/registry";

const REPORT_NAME =
    "retailsoft_print_size_manager.label_document";

registry.category("ir.actions.report handlers").add(
    "retailsoft_barcode_direct_print",
    async (action, options, env) => {

        if (
            action.report_type !== "qweb-pdf" ||
            action.report_name !== REPORT_NAME
        ) {
            return false;
        }

        const context = {
            ...(env.services.user.context || {}),
            ...(action.context || {}),
        };

        let url = `/report/pdf/${REPORT_NAME}`;

        const params = new URLSearchParams();

        if (
            action.data &&
            Object.keys(action.data).length
        ) {
            params.set(
                "options",
                JSON.stringify(action.data)
            );
        } else if (context.active_ids?.length) {
            url += "/" + context.active_ids.join(",");
        }

        params.set(
            "context",
            JSON.stringify(context)
        );

        url += "?" + params.toString();

        let frame;
        let objectUrl;

        try {
            env.services.ui.block();

            const response = await fetch(url, {
                credentials: "same-origin",
            });

            if (!response.ok) {
                throw new Error(
                    `Barcode report failed: ${response.status}`
                );
            }

            const blob = await response.blob();

            const signature = await blob
                .slice(0, 5)
                .text();

            if (signature !== "%PDF-") {
                throw new Error(
                    "Server did not return a valid PDF."
                );
            }

            objectUrl = URL.createObjectURL(
                new Blob([blob], {
                    type: "application/pdf",
                })
            );

            frame = document.createElement("iframe");

            frame.style.cssText = `
                position: fixed;
                width: 1px;
                height: 1px;
                right: 0;
                bottom: 0;
                border: 0;
                opacity: 0;
                pointer-events: none;
            `;

            frame.setAttribute(
                "title",
                "Barcode Label Printing"
            );

            const loaded = new Promise(
                (resolve, reject) => {

                    const timer = setTimeout(
                        () => reject(
                            new Error(
                                "PDF viewer loading timed out."
                            )
                        ),
                        30000
                    );

                    frame.onload = () => {
                        clearTimeout(timer);
                        resolve();
                    };

                    frame.onerror = () => {
                        clearTimeout(timer);
                        reject(
                            new Error(
                                "PDF viewer failed to load."
                            )
                        );
                    };
                }
            );

            frame.src = objectUrl;

            document.body.appendChild(frame);

            await loaded;

        } catch (error) {

            frame?.remove();

            if (objectUrl) {
                URL.revokeObjectURL(objectUrl);
            }

            env.services.notification.add(
                error.message ||
                "Barcode printing failed.",
                {
                    type: "danger",
                    title: "Barcode Printing",
                }
            );

            return true;

        } finally {
            env.services.ui.unblock();
        }

        try {
            await new Promise(
                resolve => setTimeout(resolve, 1000)
            );

            frame.contentWindow.focus();
            frame.contentWindow.print();

            setTimeout(() => {
                frame.remove();
                URL.revokeObjectURL(objectUrl);
            }, 600000);

            if (action.close_on_report_download) {
                await env.services.action.doAction(
                    { type: "ir.actions.act_window_close" },
                    { onClose: options?.onClose }
                );
            }

        } catch (error) {

            frame?.remove();

            if (objectUrl) {
                URL.revokeObjectURL(objectUrl);
            }

            env.services.notification.add(
                "Browser blocked direct PDF printing.",
                {
                    type: "danger",
                    title: "Barcode Printing",
                }
            );
        }

        return true;
    },
    { sequence: 10 }
);
