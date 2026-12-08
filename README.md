# Shopnoshiri

Saree shop: online store, shop counter (POS), purchasing, stock and accounting on Odoo 17 Community.

| What | Where |
|---|---|
| Website | http://localhost:8078 |
| Back office | http://localhost:8078/web |
| Owner's dashboard, reports, settings | Back office → **Shopnoshiri** |
| Counter | Shopnoshiri → **Counter (POS)** → New Session |

## Run

```bash
docker compose up -d        # start
docker compose stop         # stop
docker compose logs -f odoo # watch the log
```

## The three addons (`custom-addons/`)

- **shopnoshiri_suite**: dashboard, nine financial reports (screen, PDF, Excel), the settings page, cash on delivery / bKash / Nagad, delivery zones, the 64 districts, POS set-up. `models/setup.py` is the repeatable configuration.
- **shopnoshiri_website**: the storefront. Source in `frontend/src`, built files in `static/dist`.
- **shopnoshiri_catalog**: the sarees. Names, colours and prices in `catalogue.py`, pictures in `static/img`.

## Everyday jobs

- **Add a product**: Shopnoshiri → Products → New. Add a picture, pick a website category (the collection) and the colour (রং), then publish. Pictures of 9:16 look best. The product with the lowest website sequence stands for its collection on the homepage.
- **Change prices for delivery, phone numbers, bKash, texts, Facebook page**: Shopnoshiri → Settings.
- **Month end**: Shopnoshiri → Reports.

## Two languages

English is at the shop's own address, Bangla under `/bn`. Visitors switch with the button in the header.

- **A product, collection or menu**: click the language code (EN) beside its name in the back office and fill in both.
- **Homepage text, announcement, address, hours**: Shopnoshiri → Settings has a box for each language.
- **The storefront's own words**: `custom-addons/shopnoshiri_website/i18n/bn.po`.
- **Cart, checkout, login, account**: edit `custom-addons/shopnoshiri_website/tools/bangla.py` and run it. It writes the `custom-addons/*/i18n_extra/bn.po` files. Those folders are translations only, not modules; keep them.

Upgrade with `-u <module> --i18n-overwrite` to load changed translations.

## Change the design

```bash
cd custom-addons/shopnoshiri_website/frontend
npm install
npm run build
```

After changing XML or Python, upgrade the addon:

```bash
docker compose stop odoo
docker compose run --rm odoo -c /etc/odoo/odoo.conf -d shopnoshiribd -u shopnoshiri_website --stop-after-init
docker compose start odoo
```

## Back up

Both parts are needed: the database, and the uploaded files.

```bash
docker exec shopnoshiribd-db pg_dump -U shopnoshiribd -Fc shopnoshiribd > backups/db-$(date +%F).dump
docker cp shopnoshiribd-odoo:/var/lib/odoo/filestore/shopnoshiribd backups/files-$(date +%F)
```

## Before going live

1. Change the administrator password, and set `list_db = False` in `config/odoo.conf`.
2. Receive real stock through Purchase, enter cost prices, and publish the two-piece once it has a picture. Until then every saree can be ordered without a stock limit.
3. Choose your VAT rate (Invoicing → Configuration → Settings). It is off.
4. Fill in Shopnoshiri → Settings: phone, address, bKash and Nagad numbers, return window.
5. Add an outgoing mail server so customers get order emails.
6. Put it behind a domain with HTTPS, and set `proxy_mode = True`.
