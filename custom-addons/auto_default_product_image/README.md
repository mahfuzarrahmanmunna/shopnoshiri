# Automatic Default Product Image — Odoo 17

## What it does
- On installation, assigns the included image to existing product templates that have no image.
- When a new product template is created without an image, assigns the default image automatically.
- Preserves images already uploaded by the user.
- Uses the product template's main image, which is the standard image source used by product variants and POS.

## Installation
1. Extract `auto_default_product_image_odoo17.zip`.
2. Copy the `auto_default_product_image` folder into an Odoo custom-addons directory.
3. Confirm that directory is included in Odoo's `addons_path`.
4. Restart the Odoo service.
5. Open Apps and click **Update Apps List**.
6. Search for **Automatic Default Product Image** and install it.

## Important
- Back up the database before installing on a live system.
- The initial backfill runs during module installation.
- The module fills missing images at product creation; it does not replace an image that is already present.
- If a user later removes a product image, the module does not automatically refill it on every write.
