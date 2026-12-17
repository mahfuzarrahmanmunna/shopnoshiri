# Loyalty Point Module — Technocastles

Odoo 17 add-on upgrade based on the supplied module.

## Scope

- Website / eCommerce dependencies are intentionally excluded.
- Depends on Odoo Sales Loyalty, POS Loyalty, Accounting and Point of Sale.
- Uses native `loyalty.program` and `loyalty.card` records so native Odoo POS/Sales reward mechanisms remain the redemption layer.
- Custom earning configuration: default BDT 100 per 1 point, 365-day validity, minimum redemption 100 points, refund reversal enabled.
- POS points are awarded when a customer-linked POS order reaches `paid`, `done` or `invoiced`.
- Sales points are awarded only when the related customer invoice is posted and fully paid. A scheduled job checks every five minutes; POS-generated invoices are excluded to prevent double earning.
- Purchase calculation uses the full paid order/invoice total (tax-inclusive), converted to company currency when required, then applies floor division. Example: BDT 250 earns 2 points.
- Every earning is stored as an individual ledger batch with its own expiry date.
- Native card point reductions are mirrored to the ledger using FIFO (earliest expiry first).
- Refunds reverse the proportional points from the original earning batch. If some points were already spent, the ledger records the full reversal request while only the still-unspent portion can be removed from the card balance.
- Expiry runs every five minutes and removes the remaining unspent points from the native loyalty card.
- Point-to-eWallet conversion and conversion history from the original module are retained, with the minimum redemption and conversion settings read from the new program configuration.

## Setup after installing/upgrading

1. Open Loyalty Point Module → Loyalty Configuration.
2. Select the existing `Loyalty` program for the correct company and currency.
3. Enable **Enable Custom Point Earning**.
4. Set Purchase Amount per Point = 100, Point Validity = 365, Minimum Redemption = 100 and enable refund reversal.
5. For point-to-money conversion, enable conversion, set the wallet value per point, and select an eWallet program in the same company/currency.
6. Configure native Odoo loyalty rewards for discount and/or free product in POS and Sales. This module does not add a separate storefront or website flow.

## Important deployment and validation notes

- Install/upgrade on a restored staging copy first. This source archive has passed Python syntax compilation and XML parsing, but it has not been run against the live Odoo 17 runtime/database.
- The paid Sales invoice job has a maximum batch size of 500 invoices per run and is idempotent by source key.
- POS integration hooks paid order create/write transitions. Verify the target Odoo 17 POS workflow, especially offline synchronization and partial/mixed refunds, on staging.
- POS refund reversal uses `pos.order.line.refunded_orderline_id` links. Verify this field is present in the installed POS code before production use.
- The ledger tracks managed custom earning batches. Any pre-existing/native points that were earned before this upgrade have no historical batch/expiry date and remain legacy balance until spent; they are not retroactively assigned an expiry date.
- For refund cases where earned points have already been redeemed, the system does not create a negative loyalty-card balance. The ledger records the requested reversal and the amount that could be removed from unspent points.
- No database tables or columns should be manually dropped. Odoo module upgrade/uninstall must manage schema changes.
