{
    'name': 'Shopnoshiri Suite',
    'version': '17.0.2.0.0',
    'category': 'Sales/Point of Sale',
    'summary': 'Shopnoshiri workspace: POS (all modes), Sales, Purchase, Inventory, Accounting, HR',
    'description': """
Shopnoshiri business workspace, built by RetailSoftBD.

POS modes:

* Retail register (point_of_sale)
* Restaurant: floors, tables, kitchen printing, split bill (pos_restaurant)
* Self-order kiosk and QR menu (pos_self_order)
* Cashier login / employees (pos_hr)
* Loyalty, coupons, gift cards (pos_loyalty)
* Global discounts (pos_discount)
* Online payment (pos_online_payment)
* Epson ePOS printers (pos_epson_printer)

Business apps: Discuss, Contacts, Sales, Dashboards, Accounting
(Odoomates community accounting), Purchase, Inventory, Employees.

Payment terminals (Adyen, Stripe, Six, Viva Wallet...) are left out on
purpose: install the one matching your hardware from Apps.
""",
    'author': 'RetailSoftBD',
    'website': 'https://retailsoftbd.com/',
    'license': 'LGPL-3',
    'depends': [
        'rspos_theme',
        # Core + modes
        'point_of_sale',
        'pos_restaurant',
        'pos_self_order',
        'pos_hr',
        'pos_loyalty',
        'pos_discount',
        'pos_online_payment',
        'pos_epson_printer',
        # Bridges (normally auto-installed; listed so the set is explicit)
        'pos_hr_restaurant',
        'pos_restaurant_loyalty',
        'pos_online_payment_self_order',
        'pos_self_order_epson_printer',
        # Business apps
        'contacts',
        'sale_management',
        'purchase',
        'stock',
        'hr',
        'spreadsheet_dashboard',
        'om_account_accountant',   # "Accounting" (Odoomates, community)
    ],
    'data': [
        'data/menu.xml',
        'data/company.xml',
        'data/pos_pages.xml',
    ],
    'post_init_hook': 'post_init_hook',
    'installable': True,
    'application': True,
}
