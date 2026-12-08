"""The saree catalogue. `sync` only creates what is missing, so edits made in the back office survive an upgrade."""
import base64

from odoo import Command
from odoo.addons.http_routing.models.ir_http import slug as make_slug
from odoo.tools import file_open

M = 'shopnoshiri_catalog'
BN = 'bn_BD'
FABRICS = [('silk', 'সিল্ক শাড়ি', 'Silk sarees'), ('muslin', 'মসলিন শাড়ি', 'Muslin sarees'), ('cotton', 'কটন শাড়ি', 'Cotton sarees'), ('twopiece', 'টু-পিস', 'Two-piece')]

COLOURS = {
    'red': ('লাল', '#C8202F'), 'maroon': ('মেরুন', '#6E1A2A'), 'pink': ('গোলাপি', '#E86A9A'), 'orange': ('কমলা', '#F0792B'),
    'yellow': ('হলুদ', '#F4CC2F'), 'green': ('সবুজ', '#3C9A55'), 'teal': ('ফিরোজা', '#1FA5A0'), 'blue': ('নীল', '#2F62B5'),
    'purple': ('বেগুনি', '#6B3A93'), 'white': ('সাদা', '#F7F4F0'), 'grey': ('ছাই', '#85858C'), 'black': ('কালো', '#1B1B1E'), 'gold': ('সোনালি ও বাদামি', '#A9803F'),
}

# key, fabric, collection, slug, short name used in product names, price, one line for the homepage, description,
# [(colour name, filter colour, slug)] in picture order, pictures that lead the collection
COLLECTIONS = [
    ('nb', 'silk', 'নকশী স্টিচ বলাকা সিল্ক', 'nakshi-stitch-balaka-silk', 'নকশী স্টিচ সিল্ক', 12500, 'অলওভার যশোরের নকশী স্টিচ',
     'রাজশাহী সেমি বলাকা সিল্ক শাড়িতে অলওভার যশোরের নকশী স্টিচ করা। রানিং ব্লাউজ পিস সহ।',
     [('ছাই-সবুজ', 'green', 'sage'), ('লাল', 'red', 'red'), ('ম্যাজেন্টা', 'pink', 'magenta'), ('হলুদ', 'yellow', 'yellow'), ('পিচ', 'orange', 'peach'),
      ('কমলা', 'orange', 'orange'), ('রানি গোলাপি', 'pink', 'hot-pink'), ('সবুজ', 'green', 'green')], [8, 4, 1]),
    ('bs', 'silk', 'ব্লক প্রিন্ট বলাকা সিল্ক', 'block-print-balaka-silk', 'বলাকা সিল্ক', 5500, 'উডেন ব্লক প্রিন্ট, তার ওপর হাতে সুতার কাজ',
     'রাজশাহী সেমি বলাকা সিল্ক শাড়িতে উডেন ব্লক প্রিন্ট করে তারপর হাতে সুতার কাজ করা। রানিং ব্লাউজ পিস সহ প্রায় ১৫ হাত শাড়ি। সিল্কের পাইপিন ও ম্যাচিং ট্যাসেল লাগানো আছে।',
     [('ধূসর নীল', 'blue', 'steel-blue'), ('খয়েরি লাল', 'maroon', 'russet'), ('ল্যাভেন্ডার', 'purple', 'lavender'), ('সোনালি', 'gold', 'gold'), ('নীল', 'blue', 'blue'),
      ('লাল', 'red', 'red'), ('আকাশি', 'blue', 'sky-blue'), ('ইটলাল', 'red', 'brick-red'), ('মেরুন', 'maroon', 'maroon'), ('ওয়াইন', 'maroon', 'wine')], [6, 7, 4]),
    ('ps', 'silk', 'প্রিন্টেড সফট সিল্ক', 'printed-soft-silk', 'সফট সিল্ক', 3350, 'রাজশাহী প্রিন্টেড পিওর সফট সিল্ক',
     'রাজশাহী প্রিন্টেড পিওর সফট সিল্ক শাড়ি। রানিং ব্লাউজ পিস সহ।',
     [('সাদা-মেরুন', 'white', 'white-maroon'), ('নীল', 'blue', 'blue'), ('গোলাপি-ফিরোজা', 'teal', 'pink-teal'), ('কোরাল-কালো', 'pink', 'coral-black'), ('বেগুনি-নীল', 'blue', 'purple-blue'),
      ('লাল', 'red', 'red'), ('বাদামি', 'gold', 'brown'), ('ম্যাজেন্টা', 'pink', 'magenta')], [2, 1, 3]),
    ('sm', 'muslin', 'সপুরা মসলিন', 'sopura-muslin', 'সপুরা মসলিন', 11500, 'অলওভার রেশম সিল্ক সুতার কাজ',
     'রাজশাহী পিওর সপুরা মসলিন শাড়িতে অলওভার রেশম সিল্ক সুতা দিয়ে কাজ করা। রানিং ব্লাউজ পিস সহ ১৪ হাত শাড়ি।',
     [('কালো-সাদা ফুলেল', 'black', 'black-floral'), ('টিল ফুলেল', 'teal', 'teal-floral'), ('হালকা গোলাপি', 'pink', 'light-pink'), ('ম্যাজেন্টা', 'purple', 'magenta'), ('বাদামি ফুলেল', 'gold', 'brown-floral'),
      ('সাদা-ম্যাজেন্টা', 'white', 'white-magenta'), ('মিন্ট', 'teal', 'mint'), ('গাঢ় বেগুনি', 'purple', 'deep-purple')], [4, 8, 2]),
    ('tc', 'muslin', 'কাটওয়ার্ক টাঙ্গাইল মসলিন', 'cutwork-tangail-muslin', 'কাটওয়ার্ক মসলিন', 7500, 'অলওভার মেশিন এমব্রয়ডারি ও কাটওয়ার্ক',
     'টাঙ্গাইল মসলিন শাড়িতে অলওভার মেশিন এমব্রয়ডারি ও কাটওয়ার্ক করা। রানিং ব্লাউজ পিস সহ।',
     [('গোলাপি', 'pink', 'pink'), ('ফিরোজা', 'teal', 'turquoise')], [2, 1]),
    ('tk', 'muslin', 'কাঁথা স্টিচ টাঙ্গাইল মসলিন', 'kantha-stitch-tangail-muslin', 'কাঁথা স্টিচ মসলিন', 6500, 'অলওভার কাঁথা স্টিচ',
     'টাঙ্গাইল মসলিন শাড়িতে অলওভার কাঁথা স্টিচ করা। রানিং ব্লাউজ পিস সহ।',
     [('ধূসর', 'grey', 'grey'), ('ল্যাভেন্ডার গোলাপি', 'purple', 'lavender-pink'), ('বাদামি-ছাই', 'grey', 'taupe'), ('লাল', 'red', 'red'), ('ডালিম', 'red', 'pomegranate'), ('গোলাপি', 'pink', 'pink'),
      ('কোরাল', 'orange', 'coral'), ('হালকা গোলাপি', 'pink', 'light-pink'), ('সাদা-ম্যাজেন্টা', 'white', 'white-magenta'), ('সাদা-সবুজ', 'white', 'white-green'), ('সাদা', 'white', 'white')], [8, 9, 4]),
    ('tb', 'muslin', 'ব্লক প্রিন্ট টাঙ্গাইল মসলিন', 'block-print-tangail-muslin', 'টাঙ্গাইল মসলিন', 5500, 'ব্লক প্রিন্ট ও সুতার কাজ',
     'টাঙ্গাইল মসলিন শাড়িতে ব্লক প্রিন্ট করে সুতার কাজ করা। রানিং ব্লাউজ পিস সহ।',
     [('মেরুন', 'maroon', 'maroon'), ('সাদা', 'white', 'white'), ('ধূসর গোলাপি', 'grey', 'grey-pink'), ('বেগুনি', 'purple', 'purple'), ('রানি গোলাপি', 'pink', 'hot-pink'),
      ('মরচে গোলাপি', 'grey', 'dusty-rose'), ('লাল', 'red', 'red'), ('ছাই', 'grey', 'ash'), ('জলপাই', 'green', 'olive'), ('হলুদ', 'yellow', 'yellow')], [4, 2, 9]),
    ('mb', 'muslin', 'ব্লক প্রিন্ট সেমি মসলিন', 'block-print-semi-muslin', 'সেমি মসলিন', 3500, 'ব্লক প্রিন্ট ও সুতার কাজ',
     'সেমি মসলিন শাড়িতে ব্লক প্রিন্ট করে সুতার কাজ করা। রানিং ব্লাউজ পিস সহ।',
     [('বেইজ', 'gold', 'beige'), ('টিল', 'teal', 'teal'), ('মেরুন', 'maroon', 'maroon'), ('সবুজ', 'green', 'green'), ('গাঢ় বেগুনি', 'purple', 'deep-purple'),
      ('কালো', 'black', 'black'), ('হলুদ', 'yellow', 'yellow'), ('মিন্ট', 'teal', 'mint'), ('ধূসর নীল', 'blue', 'steel-blue'), ('বেগুনি', 'purple', 'purple')], [7, 6, 3]),
    ('cb', 'cotton', 'বাটিক ব্লক কটন', 'batik-block-cotton', 'বাটিক কটন', 3200, 'বাটিক, ব্লক ও সুতার কাজ',
     'পিওর কটন শাড়িতে বাটিক ব্লক করে সুতার কাজ করা। ব্লাউজ পিস সহ।',
     [('নীল-সবুজ', 'green', 'blue-green'), ('আকাশি-কালো', 'blue', 'sky-black'), ('কমলা', 'orange', 'orange'), ('বেগুনি-কমলা', 'purple', 'purple-orange'), ('কালো-সবুজ', 'black', 'black-green')], [3, 2, 1]),
]


# English for each collection: title, short name used in product names, one line, description. Shades come from the slugs above.
ENGLISH = {
    'nb': ('Nakshi Stitch Balaka Silk', 'Nakshi Stitch Silk', 'All-over Jashore nakshi stitch', 'Rajshahi semi Balaka silk saree with all-over Jashore nakshi stitch. Running blouse piece included.'),
    'bs': ('Block Print Balaka Silk', 'Balaka Silk', 'Wooden block print, then hand stitching', 'Rajshahi semi Balaka silk saree, wooden block printed and then embroidered by hand. About 15 haat long with a running blouse piece. Finished with silk piping and matching tassels.'),
    'ps': ('Printed Soft Silk', 'Soft Silk', 'Rajshahi printed pure soft silk', 'Rajshahi printed pure soft silk saree. Running blouse piece included.'),
    'sm': ('Sopura Muslin', 'Sopura Muslin', 'All-over silk thread work', 'Rajshahi pure Sopura muslin saree worked all over in resham silk thread. 14 haat long with a running blouse piece.'),
    'tc': ('Cutwork Tangail Muslin', 'Cutwork Muslin', 'All-over machine embroidery and cutwork', 'Tangail muslin saree with all-over machine embroidery and cutwork. Running blouse piece included.'),
    'tk': ('Kantha Stitch Tangail Muslin', 'Kantha Stitch Muslin', 'All-over kantha stitch', 'Tangail muslin saree with all-over kantha stitch. Running blouse piece included.'),
    'tb': ('Block Print Tangail Muslin', 'Tangail Muslin', 'Block print and thread work', 'Tangail muslin saree with block print and thread work. Running blouse piece included.'),
    'mb': ('Block Print Semi Muslin', 'Semi Muslin', 'Block print and thread work', 'Semi muslin saree with block print and thread work. Running blouse piece included.'),
    'cb': ('Batik Block Cotton', 'Batik Cotton', 'Batik, block print and thread work', 'Pure cotton saree with batik block print and thread work. Blouse piece included.'),
}
COLOURS_EN = {'red': 'Red', 'maroon': 'Maroon', 'pink': 'Pink', 'orange': 'Orange', 'yellow': 'Yellow', 'green': 'Green', 'teal': 'Teal', 'blue': 'Blue',
              'purple': 'Purple', 'white': 'White', 'grey': 'Grey', 'black': 'Black', 'gold': 'Gold and brown'}


def ean13(n):
    s = '200%09d' % n
    return s + str(-sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(s)) % 10)


def retire_placeholders(env):
    """Archive the sixteen home-goods samples the shop started with, and remove their web and till categories."""
    old = env['ir.model.data'].search([('module', '=', M)])
    samples = old.filtered(lambda d: d.model == 'product.template' and not d.name.startswith('saree_'))
    env['product.template'].browse(samples.mapped('res_id')).exists().write({'active': False, 'is_published': False})
    for model in ('product.public.category', 'pos.category'):
        names = ['%s_%s' % ('web' if model == 'product.public.category' else 'pos', c) for c in ('pottery', 'table', 'light', 'furniture', 'cloth')]
        recs = old.exists().filtered(lambda d: d.model == model and d.name in names)
        env[model].browse(recs.mapped('res_id')).exists().unlink()


def sync(env):
    env = env(context={**env.context, 'lang': 'en_US'})

    def ref(name):
        return env.ref('%s.%s' % (M, name), raise_if_not_found=False)

    def make(name, model, words, vals=None):
        """words: {field: (English, Bangla)}; vals: the rest, only used when the record is new."""
        rec = ref(name)
        english, bangla = ({f: w[i] for f, w in words.items()} for i in (0, 1))
        if not rec:
            rec = env[model].create({**(vals() if callable(vals) else vals or {}), **english})
            env['ir.model.data']._update_xmlids([{'xml_id': '%s.%s' % (M, name), 'record': rec, 'noupdate': True}])
            rec.with_context(lang=BN).write(bangla)
            return rec
        # first made in Bangla only: give it English too, unless someone has reworded it since
        for f in words:
            if rec[f] == bangla[f] != english[f]:
                rec.with_context(lang='en_US')[f] = english[f]
                rec.with_context(lang=BN)[f] = bangla[f]
        return rec

    def b64(path):
        with file_open('%s/static/img/%s' % (M, path), 'rb') as f:
            return base64.b64encode(f.read())

    saleable = env.ref('product.product_category_1')
    account = {f: saleable[f].id if hasattr(saleable[f], 'id') else saleable[f] for f in (
        'property_account_income_categ_id', 'property_account_expense_categ_id', 'property_cost_method', 'property_valuation',
        'property_stock_valuation_account_id', 'property_stock_account_input_categ_id', 'property_stock_account_output_categ_id')}

    web, pos, stock = {}, {}, {}
    for i, (key, bn, en) in enumerate(FABRICS, 1):
        web[key] = make('web_' + key, 'product.public.category', {'name': (en, bn)}, {'seo_name': key, 'sequence': i * 10})
        pos[key] = make('pos_' + key, 'pos.category', {'name': (en, bn)}, {'sequence': i * 10})
        stock[key] = make('stock_' + key, 'product.category', {}, {'name': en, 'parent_id': saleable.id, **account})

    colour = make('attribute_colour', 'product.attribute', {'name': ('Colour', 'রং')}, {'display_type': 'color', 'create_variant': 'no_variant', 'sequence': 1})
    tone = {k: make('colour_' + k, 'product.attribute.value', {'name': (COLOURS_EN[k], n)}, {'html_color': h, 'attribute_id': colour.id, 'sequence': i})
            for i, (k, (n, h)) in enumerate(COLOURS.items(), 1)}

    common = {'detailed_type': 'product', 'available_in_pos': True, 'allow_out_of_stock_order': True, 'taxes_id': False, 'supplier_taxes_id': False}
    number = 100
    for c, (key, fabric, title, slug, short, price, note, text, pieces, leads) in enumerate(COLLECTIONS, 1):
        title_en, short_en, note_en, text_en = ENGLISH[key]
        coll = make('web_' + key, 'product.public.category', {'name': (title_en, title), 'sn_note': (note_en, note)}, {'seo_name': slug, 'parent_id': web[fabric].id, 'sequence': c * 10})
        order = leads + [n for n in range(1, len(pieces) + 1) if n not in leads]
        for n, (shade, tag, shade_slug) in enumerate(pieces, 1):
            number += 1
            pic = '%s-%02d' % (key, n)
            make('saree_%s_%02d' % (key, n), 'product.template', {
                'name': ('%s %s Saree' % (shade_slug.replace('-', ' ').title(), short_en), '%s %s শাড়ি' % (shade, short)), 'description_sale': (text_en, text)}, lambda: {
                **common, 'seo_name': '%s-%s-saree' % (shade_slug, slug), 'list_price': price, 'is_published': True,
                'default_code': 'SN-%s-%02d' % (key.upper(), n), 'barcode': ean13(number), 'website_sequence': order.index(n) * 100 + c * 10,
                'categ_id': stock[fabric].id, 'public_categ_ids': [Command.set(coll.ids)], 'pos_categ_ids': [Command.set(pos[fabric].ids)],
                'image_1920': b64(pic + '.jpg'),
                'product_template_image_ids': [Command.create({'name': pic.upper(), 'image_1920': b64(pic + '-d.jpg')})],
                'attribute_line_ids': [Command.create({'attribute_id': colour.id, 'value_ids': [Command.set(tone[tag].ids)]})]})

    # The stitched two-piece waits unpublished: there is no photograph of it yet.
    size = make('attribute_dress_size', 'product.attribute', {'name': ('Size', 'সাইজ')}, {'display_type': 'pills', 'create_variant': 'always', 'sequence': 2})
    sizes = env['product.attribute.value']
    for s in (36, 38, 40, 42, 44):
        sizes |= make('dress_size_%s' % s, 'product.attribute.value', {}, {'name': str(s), 'attribute_id': size.id, 'sequence': s})
    fresh = not ref('twopiece')
    dress = make('twopiece', 'product.template', {
        'name': ('Hand-stitched Tangail Muslin Two-piece', 'হ্যান্ডস্টিচ টাঙ্গাইল মসলিন টু-পিস'),
        'description_sale': ('Two-piece in Tangail muslin, hand-stitched all over. Fully stitched, with inner.', 'টাঙ্গাইল মসলিন কাপড়ের উপর অলওভার হ্যান্ডস্টিচ করা টু-পিস। ইনার সহ ফুল স্টিচড।')}, lambda: {
        **common, 'seo_name': 'handstitch-tangail-muslin-two-piece', 'list_price': 4800, 'is_published': False, 'website_sequence': 2000,
        'categ_id': stock['twopiece'].id, 'public_categ_ids': [Command.set(web['twopiece'].ids)], 'pos_categ_ids': [Command.set(pos['twopiece'].ids)],
        'attribute_line_ids': [Command.create({'attribute_id': size.id, 'value_ids': [Command.set(sizes.ids)]})]})
    if fresh:
        for n, v in enumerate(dress.product_variant_ids):
            v.write({'default_code': 'SN-TP-%s' % v.product_template_attribute_value_ids.name, 'barcode': ean13(300 + n)})


MENU = [('All sarees', 'সব শাড়ি', '/shop'), ('Silk', 'সিল্ক', 'silk'), ('Muslin', 'মসলিন', 'muslin'), ('Cotton', 'কটন', 'cotton'),
        ('Delivery', 'ডেলিভারি', '/delivery'), ('Contact', 'যোগাযোগ', '/contactus')]


def build_menu(env):
    """Replace the default website menu with the shop's own."""
    env = env(context={**env.context, 'lang': 'en_US'})
    w = env['website'].search([], limit=1)
    w.menu_id.child_id.unlink()
    for i, (en, bn, url) in enumerate(MENU, 1):
        if not url.startswith('/'):
            url = '/shop/category/' + make_slug(env.ref('%s.web_%s' % (M, url)))
        env['website.menu'].create({'name': en, 'url': url, 'parent_id': w.menu_id.id, 'website_id': w.id, 'sequence': i * 10}).with_context(lang=BN).name = bn


def translate_menu(env):
    """Give a menu that was made in Bangla only its English names."""
    words = {bn: en for en, bn, url in MENU}
    for m in env['website'].search([], limit=1).menu_id.child_id.with_context(lang='en_US'):
        if m.name in words:
            bn, m.name = m.name, words[m.name]
            m.with_context(lang=BN).name = bn


def load_bangla(env):
    """Read every module's Bangla, including the shop's own for Odoo's pages (custom-addons/*/i18n_extra)."""
    env['ir.module.module'].search([('state', 'in', ('installed', 'to upgrade', 'to install'))])._update_translations([BN], overwrite=True)
