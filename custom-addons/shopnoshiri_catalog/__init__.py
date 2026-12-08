import base64

from odoo import Command
from odoo.tools import file_open

CATS = ['Pottery', 'Table', 'Light', 'Furniture', 'Cloth']
# key, name, price, cost, category, on the staircase, description
ITEMS = [
    ('kolshi', 'Kolshi water jar', 1450, 820, 'Pottery', 1, 'The round-bellied jar that has kept Bengal’s water cool for centuries, with two white slip bands at the shoulder.'),
    ('mora', 'Bamboo mora', 1850, 1050, 'Furniture', 1, 'A woven stool light enough to lift with one hand. Seat, side table or extra chair when guests stay.'),
    ('lamp', 'Gada table lamp', 3200, 1900, 'Light', 1, 'A marigold dome that throws its light down onto the page and keeps it out of your eyes.'),
    ('fluted', 'Fluted indigo vase', 1950, 1080, 'Pottery', 1, 'Nine soft flutes, glazed the blue that Bengal once grew by the field.'),
    ('kansa', 'Kansa thali set', 5400, 3700, 'Table', 1, 'A plate, three bowls and a tumbler in polished bell metal. It dulls with use and shines again with tamarind.'),
    ('lantern', 'Paper lantern', 2100, 1150, 'Light', 1, 'Ribbed paper on three short legs. It glows more than it shines.'),
    ('moonjar', 'Moon jar', 2800, 1600, 'Pottery', 0, 'Two bowls joined at the waist and fired as one. No two come out quite round.'),
    ('jug', 'Morning jug', 1250, 690, 'Table', 0, 'Holds a litre and pours without dripping.'),
    ('mugs', 'Mug pair', 780, 410, 'Table', 0, 'One coral, one pale blue, so nobody picks up the wrong tea.'),
    ('bowls', 'Nesting bowls, set of four', 1680, 930, 'Table', 0, 'From rice to salt, four blues that stack into one.'),
    ('shiri', 'Shiri candle stand', 1150, 620, 'Light', 0, 'Four candles on four steps. Our name in clay: shiri means stairs.'),
    ('mirror', 'Arch mirror', 4900, 3000, 'Furniture', 0, 'A doorway for the wall, framed in leaf green.'),
    ('table', 'Turned side table', 6500, 4200, 'Furniture', 0, 'A single turned column under a round top, the right height for a cup of tea.'),
    ('pati', 'Shital pati mat', 2400, 1400, 'Cloth', 0, 'The cool mat of Sylhet, woven from split cane. Roll it out when the power goes.'),
    ('throw', 'Nakshi kantha throw', 3600, 2300, 'Cloth', 0, 'Layers of soft cotton held together by thousands of running stitches.'),
    ('cushion', 'Striped cushion', 650, 340, 'Cloth', 0, 'Leaf-green stripes on thick cotton, with a removable cover.'),
]


def ean13(n):
    s = '200%09d' % n
    return s + str(-sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(s)) % 10)


def post_init(env):
    def b64(path):
        with file_open('shopnoshiri_catalog/static/' + path, 'rb') as f:
            return base64.b64encode(f.read())
    xid = lambda name, rec: env['ir.model.data']._update_xmlids([{'xml_id': 'shopnoshiri_catalog.' + name, 'record': rec, 'noupdate': True}])
    web, pos, stock = {}, {}, {}
    saleable = env.ref('product.product_category_1')
    valuation = {f: saleable[f].id if hasattr(saleable[f], 'id') else saleable[f] for f in (
        'property_account_income_categ_id', 'property_account_expense_categ_id', 'property_cost_method', 'property_valuation',
        'property_stock_valuation_account_id', 'property_stock_account_input_categ_id', 'property_stock_account_output_categ_id')}
    for i, c in enumerate(CATS):
        web[c] = env['product.public.category'].create({'name': c, 'sequence': i})
        pos[c] = env['pos.category'].create({'name': c, 'sequence': i})
        stock[c] = env['product.category'].create({'name': c, 'parent_id': saleable.id, **valuation})
        for k, d in (('web', web), ('pos', pos), ('stock', stock)):
            xid('%s_%s' % (k, c.lower()), d[c])
    made = {}
    for i, (key, name, price, cost, cat, stairs, text) in enumerate(ITEMS, 1):
        p = env['product.template'].create({
            'name': name, 'list_price': price, 'standard_price': cost, 'detailed_type': 'product', 'default_code': 'SN-%03d' % i, 'barcode': ean13(i),
            'categ_id': stock[cat].id, 'public_categ_ids': [Command.set(web[cat].ids)], 'pos_categ_ids': [Command.set(pos[cat].ids)],
            'available_in_pos': True, 'is_published': True, 'allow_out_of_stock_order': True, 'website_sequence': i * 10,
            'description_sale': text, 'taxes_id': False, 'supplier_taxes_id': False, 'sn_on_stairs': bool(stairs),
            'image_1920': b64('img/%s.jpg' % key), 'sn_model': b64('models/%s.glb' % key)})
        xid('product_' + key, p)
        made[key] = (p, cat)
    for p, cat in made.values():
        p.alternative_product_ids = [Command.set([q.id for q, c in made.values() if c == cat and q != p][:4])]
    # one product with variants, as an example
    size = env['product.attribute'].create({'name': 'Size', 'display_type': 'pills', 'create_variant': 'always',
                                            'value_ids': [Command.create({'name': '16 inch', 'sequence': 1}), Command.create({'name': '20 inch', 'sequence': 2})]})
    xid('attribute_size', size)
    cushion = made['cushion'][0]
    cushion.attribute_line_ids = [Command.create({'attribute_id': size.id, 'value_ids': [Command.set(size.value_ids.ids)]})]
    cushion.attribute_line_ids.product_template_value_ids.filtered(lambda v: v.name == '20 inch').price_extra = 200
    cushion.product_variant_ids.write({'standard_price': 340})
    for n, v in enumerate(cushion.product_variant_ids):
        v.write({'barcode': ean13(50 + n), 'default_code': 'SN-016-%s' % (n + 1)})
