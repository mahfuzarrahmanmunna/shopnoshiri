"""Bangla for the Odoo pages a customer meets (cart, checkout, login, account). Odoo ships almost none.

Run `python3 custom-addons/shopnoshiri_website/tools/bangla.py` after editing. It writes
custom-addons/<odoo module>/i18n_extra/bn.po, which Odoo reads alongside that module's own translations.
Those folders hold translations only; they are not copies of the modules.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MODULES = '''base web website portal auth_signup website_sale website_sale_stock website_sale_wishlist website_sale_loyalty
website_sale_picking website_sale_stock_wishlist sale sale_stock sale_management sale_loyalty delivery stock_delivery payment payment_custom
account account_payment product website_payment'''.split()

T = {
    # cart
    'Order overview': 'আপনার ব্যাগ', 'Your cart is empty!': 'আপনার ব্যাগ খালি!', 'Remove': 'বাদ দিন', 'remove': 'বাদ দিন', 'Remove from cart': 'ব্যাগ থেকে বাদ দিন',
    'Remove one': 'একটি কমান', 'Add one': 'একটি বাড়ান', 'Subtotal': 'সাবটোটাল', 'Taxes': 'কর', 'Total': 'মোট', 'Delivery': 'ডেলিভারি', 'Checkout': 'অর্ডার করুন', 'Continue shopping': 'আরও শাড়ি দেখুন',
    'or': 'অথবা', 'Or': 'অথবা', '<span class="px-3">or</span>': '<span class="px-3">অথবা</span>', 'Suggested accessories': 'সঙ্গে নিতে পারেন', 'Delivery will be updated after choosing a new delivery method': 'ডেলিভারি পদ্ধতি বাছলে খরচ দেখাবে',
    'Gift card or discount code...': 'গিফট কার্ড বা ডিসকাউন্ট কোড', 'Discount code...': 'ডিসকাউন্ট কোড', 'Apply': 'প্রয়োগ করুন', 'Invalid or expired promo code.': 'কোডটি ভুল অথবা মেয়াদ শেষ।', 'This promo code is not available.': 'এই কোডটি ব্যবহার করা যাবে না।',
    'You have successfully applied the following code:': 'এই কোডটি প্রয়োগ হয়েছে:', 'Claim': 'নিন', 'Use': 'ব্যবহার করুন', 'Pay with eWallet': 'ই-ওয়ালেট দিয়ে দিন',
    'Your previous cart has already been completed.': 'আপনার আগের ব্যাগের অর্ডার হয়ে গেছে।', 'Please proceed your current cart.': 'এখনকার ব্যাগ দিয়ে এগিয়ে যান।', 'This is your current cart.': 'এটি আপনার এখনকার ব্যাগ।', 'Click here': 'এখানে ক্লিক করুন',
    'if you want to restore your previous cart. Your current cart will be replaced with your previous cart.': 'আগের ব্যাগ ফিরে পেতে। এখনকার ব্যাগ মুছে যাবে।', 'if you want to merge your previous cart into current cart.': 'আগের ব্যাগ এখনকার ব্যাগের সঙ্গে মেলাতে।',
    'Item(s) added to your cart': 'ব্যাগে রাখা হয়েছে', 'View cart': 'ব্যাগ দেখুন', 'Close': 'বন্ধ', 'Warning': 'সতর্কতা', 'Warning!': 'সতর্কতা!', '<strong>Warning!</strong>': '<strong>সতর্কতা!</strong>',
    'Shopping Cart': 'ব্যাগ', 'Order summary': 'অর্ডারের সারাংশ', '<b class="w-100">Order summary</b>': '<b class="w-100">অর্ডারের সারাংশ</b>', '&amp;nbsp;item(s)&amp;nbsp;-&amp;nbsp;': '&amp;nbsp;টি&amp;nbsp;-&amp;nbsp;',
    # steps and address
    'Review Order': 'ব্যাগ', 'Shipping': 'ঠিকানা', 'Payment': 'পেমেন্ট', 'Back to cart': 'ব্যাগে ফিরুন', 'Return to shipping': 'ঠিকানায় ফিরুন', 'Extra Info': 'আরও তথ্য', 'Sign In': 'লগইন', 'Sign in': 'লগইন করুন', 'Sign Up': 'অ্যাকাউন্ট খুলুন', 'Sign up': 'অ্যাকাউন্ট খুলুন',
    'Fill in your address': 'আপনার ঠিকানা লিখুন', 'Billing address': 'বিলের ঠিকানা', 'Shipping address': 'ডেলিভারির ঠিকানা', 'Billing': 'বিল', '&amp; Shipping': 'ও ডেলিভারি', '<b>Shipping: </b>': '<b>ডেলিভারি: </b>', 'Address': 'ঠিকানা', 'Be aware!': 'খেয়াল করুন!',
    'You are editing your <b>billing and shipping</b> addresses at the same time!<br/> If you want to modify your shipping address, create a': 'আপনি <b>বিল ও ডেলিভারি</b> দুটি ঠিকানাই একসঙ্গে বদলাচ্ছেন।<br/> শুধু ডেলিভারির ঠিকানা বদলাতে চাইলে তৈরি করুন',
    'new address': 'নতুন ঠিকানা', 'Full name': 'পুরো নাম', 'Email': 'ইমেইল', 'Phone': 'ফোন নম্বর', 'Company Name': 'প্রতিষ্ঠানের নাম', 'Street and Number': 'বাসা ও রাস্তা', 'Street and Number ': 'বাসা ও রাস্তা', 'Apartment, suite, etc.': 'ফ্ল্যাট, এলাকা ইত্যাদি',
    'Zip Code': 'পোস্ট কোড', 'City': 'শহর / থানা', 'Country': 'দেশ', '<option value="">Country...</option>': '<option value="">দেশ বাছুন</option>', 'State / Province': 'জেলা', '<option value="">State / Province...</option>': '<option value="">জেলা বাছুন</option>',
    'Ship to the same address': 'এই ঠিকানাতেই ডেলিভারি দিন', '&amp;nbsp;(<i>Your shipping address will be requested later)</i>': '&amp;nbsp;(<i>ডেলিভারির ঠিকানা পরে চাওয়া হবে)</i>', '<i class="fw-light fa fa-angle-left me-2"/>Discard': '<i class="fw-light fa fa-angle-left me-2"/>বাদ দিন',
    'Continue checkout': 'এগিয়ে যান', 'Save address': 'ঠিকানা রাখুন', '<i class="fa fa-pencil me-1"/>Edit': '<i class="fa fa-pencil me-1"/>বদলান', 'Edit': 'বদলান', 'Edit this address': 'এই ঠিকানা বদলান',
    '<i class="fa fa-plus me-md-2"/><span class="d-none d-md-inline">Add address</span>': '<i class="fa fa-plus me-md-2"/><span class="d-none d-md-inline">ঠিকানা যোগ করুন</span>', 'Shop - Checkout': 'ঠিকানা', 'Confirm': 'নিশ্চিত করুন', 'Back': 'ফিরুন',
    'Invalid Email! Please enter a valid email address.': 'ইমেইলটি ঠিক নয়। আবার দেখে লিখুন।', 'Some required fields are empty.': 'কিছু দরকারি ঘর খালি আছে।', 'Bangladesh': 'বাংলাদেশ',
    'Sorry, we are unable to ship your order': 'দুঃখিত, এই ঠিকানায় পাঠানো যাচ্ছে না', 'No shipping method is available for your current order and shipping address. Please contact us for more information.': 'এই ঠিকানায় ডেলিভারির ব্যবস্থা নেই। আমাদের সঙ্গে যোগাযোগ করুন।',
    # payment and confirmation
    'Shop - Select Payment Method': 'পেমেন্ট', 'Confirm order': 'অর্ডার নিশ্চিত করুন', 'Confirm Order': 'অর্ডার নিশ্চিত করুন', 'Choose a delivery method': 'ডেলিভারি পদ্ধতি বাছুন', 'Choose a payment method': 'পেমেন্টের উপায় বাছুন', 'Other payment methods': 'অন্য উপায়', 'Your payment methods': 'আপনার পেমেন্টের উপায়',
    'Choose another method <i class="oi oi-arrow-down"/>': 'অন্য উপায় বাছুন <i class="oi oi-arrow-down"/>', 'Pay': 'পেমেন্ট করুন', 'Pay now': 'অর্ডার দিন', 'Pay Now': 'পেমেন্ট করুন', 'Save': 'রাখুন', 'Free': 'ফ্রি', '<span><i class="fa fa-lock"/> Secured by</span>': '<span><i class="fa fa-lock"/> নিরাপত্তায়</span>',
    '<span class="o_wsale_delivery_badge_price float-end fw-bold" name="price">Select to compute delivery rate</span>': '<span class="o_wsale_delivery_badge_price float-end fw-bold" name="price">খরচ জানতে বাছুন</span>',
    '<strong>No suitable payment option could be found.</strong><br/>': '<strong>পেমেন্টের কোনো উপায় পাওয়া যায়নি।</strong><br/>', 'If you believe that it is an error, please contact the website administrator.': 'ভুল মনে হলে আমাদের জানান।',
    'Shop - Confirmed': 'অর্ডার হয়েছে', 'Thank you for your order.': 'অর্ডারের জন্য ধন্যবাদ।', 'Print': 'প্রিন্ট', '<i class="fa fa-print me-2"/>Print': '<i class="fa fa-print me-2"/>প্রিন্ট', '<span>Order</span>': '<span>অর্ডার</span>', 'to follow your order.': 'অর্ডারের খবর জানতে।',
    'Payment Information': 'পেমেন্টের তথ্য', '<strong>Total:</strong>': '<strong>মোট:</strong>', 'Your payment has been authorized.': 'আপনার পেমেন্ট অনুমোদিত হয়েছে।', '<b>Communication: </b>': '<b>অর্ডার নম্বর: </b>', 'Payment Method': 'পেমেন্টের উপায়',
    '<span>Unfortunately your order can not be confirmed as the amount of your payment does not match the amount of your cart. Please contact the responsible of the shop for more information.</span>': '<span>পেমেন্টের টাকা ব্যাগের টাকার সঙ্গে মেলেনি, তাই অর্ডার নিশ্চিত হয়নি। আমাদের সঙ্গে যোগাযোগ করুন।</span>',
    '<span class="text-muted"> (On site picking)</span>': '<span class="text-muted"> (দোকান থেকে সংগ্রহ)</span>', 'We are processing your payment. Please wait.': 'পেমেন্ট যাচাই হচ্ছে। একটু অপেক্ষা করুন।', 'Payment processing failed': 'পেমেন্ট হয়নি',
    'The cart has been updated. Please refresh the page.': 'ব্যাগ বদলে গেছে। পেজটি রিফ্রেশ করুন।', 'The cart has already been paid. Please refresh the page.': 'এই ব্যাগের পেমেন্ট হয়ে গেছে। পেজটি রিফ্রেশ করুন।', 'Amount': 'পরিমাণ', 'Reference': 'রেফারেন্স',
    'Go to my Account <i class="oi oi-arrow-right ms-2"/>': 'আমার অ্যাকাউন্ট <i class="oi oi-arrow-right ms-2"/>', 'Untaxed Amount': 'কর ছাড়া', '<strong>Total</strong>': '<strong>মোট</strong>',
    # shop and product
    'Shop': 'শাড়ি', 'No results': 'কিছু পাওয়া যায়নি', 'No results for "': 'খুঁজে পাওয়া যায়নি "', "No results found for '": "পাওয়া যায়নি '", "'. Showing results for '": "'। দেখানো হচ্ছে '", 'in category "': 'এই ধরনে "', '<span class="visually-hidden">filters active</span>': '<span class="visually-hidden">ফিল্টার চালু</span>',
    '<b>Sort By</b>': '<b>সাজান</b>', '<b>Categories</b>': '<b>ধরন</b>', 'Clear Filters': 'ফিল্টার মুছুন', 'This combination does not exist.': 'এটি পাওয়া যাচ্ছে না।', 'This product is no longer available.': 'এটি আর পাওয়া যাচ্ছে না।', 'This product has no valid combination.': 'এটি এখন পাওয়া যাচ্ছে না।', 'Contact Us': 'যোগাযোগ করুন',
    '<span class="fa fa-chevron-left" role="img" aria-label="Previous" title="Previous"/>': '<span class="fa fa-chevron-left" role="img" aria-label="আগের" title="আগের"/>', '<span class="fa fa-chevron-right" role="img" aria-label="Next" title="Next"/>': '<span class="fa fa-chevron-right" role="img" aria-label="পরের" title="পরের"/>',
    'Add to cart': 'ব্যাগে রাখুন', 'Add To Cart': 'ব্যাগে রাখুন', 'Shop Wishlist': 'পছন্দের তালিকা', 'My Wishlist': 'পছন্দের তালিকা', 'Add product to my cart but keep it in my wishlist': 'ব্যাগে রাখার পরও পছন্দের তালিকায় থাকুক', 'Product image': 'ছবি', '<small><i class="fa fa-trash-o"/> Remove</small>': '<small><i class="fa fa-trash-o"/> বাদ দিন</small>',
    '<span class="fa fa-fw fa-shopping-cart"/> <span class="d-none d-md-inline">Add</span>': '<span class="fa fa-fw fa-shopping-cart"/> <span class="d-none d-md-inline">ব্যাগে রাখুন</span>', 'Add to Wishlist': 'পছন্দের তালিকায় রাখুন', 'Add to wishlist': 'পছন্দের তালিকায় রাখুন',
    '<span class="fa fa-heart" role="img" aria-label="Add to wishlist"/>': '<span class="fa fa-heart" role="img" aria-label="পছন্দের তালিকায় রাখুন"/>', 'Temporarily out of stock': 'এখন স্টকে নেই', 'Out of Stock': 'স্টকে নেই', 'Out of stock': 'স্টকে নেই',
    '<span class="d-md-none fa fa-shopping-cart"/> <span class="d-none d-md-inline">Add to cart</span>': '<span class="d-md-none fa fa-shopping-cart"/> <span class="d-none d-md-inline">ব্যাগে রাখুন</span>',
    '<small> <i class="fa fa-envelope-o"/> Get notified when back in stock </small>': '<small> <i class="fa fa-envelope-o"/> স্টকে এলে জানান </small>', '<i class="fa fa-bell"/> We\'ll notify you once the product is back in stock.': '<i class="fa fa-bell"/> স্টকে এলে আপনাকে জানাব।',
    'Re-Order': 'আবার অর্ডার', 'Price': 'দাম', 'Yes': 'হ্যাঁ', 'No': 'না', 'Do you wish to clear your cart before adding products to it?': 'নতুন শাড়ি রাখার আগে ব্যাগ খালি করবেন?', 'This product is not available for purchase.': 'এটি এখন কেনা যাচ্ছে না।',
    # contact form
    '<span class="s_website_form_label_content">Name</span> <span class="s_website_form_mark"> *</span>': '<span class="s_website_form_label_content">নাম</span> <span class="s_website_form_mark"> *</span>', '<span class="s_website_form_label_content">Phone Number</span>': '<span class="s_website_form_label_content">ফোন নম্বর</span>',
    '<span class="s_website_form_label_content">Email</span> <span class="s_website_form_mark"> *</span>': '<span class="s_website_form_label_content">ইমেইল</span> <span class="s_website_form_mark"> *</span>', '<span class="s_website_form_label_content">Company</span>': '<span class="s_website_form_label_content">প্রতিষ্ঠান</span>',
    '<span class="s_website_form_label_content">Subject</span> <span class="s_website_form_mark"> *</span>': '<span class="s_website_form_label_content">বিষয়</span> <span class="s_website_form_mark"> *</span>', '<span class="s_website_form_label_content">Question</span> <span class="s_website_form_mark"> *</span>': '<span class="s_website_form_label_content">প্রশ্ন</span> <span class="s_website_form_mark"> *</span>',
    'Submit': 'পাঠান', 'Contact us': 'যোগাযোগ', 'Please fill in the form correctly.': 'ফর্মটি ঠিকভাবে পূরণ করুন।', 'An error has occured, the form has not been sent.': 'সমস্যা হয়েছে, ফর্মটি পাঠানো যায়নি।', 'Thank You!': 'ধন্যবাদ!', 'We will get back to you shortly.': 'শিগগিরই উত্তর দেব।',
    '<span class="fa fa-check-circle"/> <span>Your message has been sent <b>successfully</b></span>': '<span class="fa fa-check-circle"/> <span>আপনার বার্তা <b>পৌঁছে গেছে</b></span>',
    # login
    'Log in': 'লগইন', 'Password': 'পাসওয়ার্ড', 'Confirm Password': 'পাসওয়ার্ড আবার লিখুন', 'Your Email': 'আপনার ইমেইল', 'Your Name': 'আপনার নাম', 'e.g. John Doe': 'যেমন: আয়েশা রহমান', 'Reset Password': 'পাসওয়ার্ড বদলান', 'Back to Login': 'লগইনে ফিরুন', "Don't have an account?": 'অ্যাকাউন্ট নেই?', 'Already have an account?': 'আগেই অ্যাকাউন্ট আছে?',
    'Wrong login/password': 'ইমেইল বা পাসওয়ার্ড ভুল', 'Passwords do not match; please retype them.': 'দুটি পাসওয়ার্ড মেলেনি, আবার লিখুন।', 'Another user is already registered using this email address.': 'এই ইমেইলে আগেই অ্যাকাউন্ট আছে।', 'Password reset instructions sent to your email': 'পাসওয়ার্ড বদলানোর নিয়ম ইমেইলে পাঠানো হয়েছে',
    # account
    'Home': 'হোম', 'My account': 'আমার অ্যাকাউন্ট', 'My Account': 'আমার অ্যাকাউন্ট', 'Connection &amp; Security': 'লগইন ও নিরাপত্তা', 'Configure your connection parameters': 'পাসওয়ার্ড ও নিরাপত্তা', 'Contact Details': 'যোগাযোগের তথ্য', 'Details': 'তথ্য', 'Discard': 'বাদ দিন', 'Name': 'নাম', 'VAT Number': 'ভ্যাট নম্বর', 'Street': 'বাসা ও রাস্তা', 'Zip / Postal Code': 'পোস্ট কোড', '<option value="">select...</option>': '<option value="">বাছুন</option>',
    'Addresses': 'ঠিকানা', 'Add, remove or modify your addresses': 'ঠিকানা যোগ করুন বা বদলান', 'Edit information': 'তথ্য বদলান',
    'Security': 'নিরাপত্তা', 'Go Back': 'ফিরুন', 'Change Password': 'পাসওয়ার্ড বদলান', 'Password Updated!': 'পাসওয়ার্ড বদলেছে!', 'Password:': 'পাসওয়ার্ড:', 'New Password:': 'নতুন পাসওয়ার্ড:', 'Verify New Password:': 'নতুন পাসওয়ার্ড আবার:', 'Revoke All Sessions': 'সব ডিভাইস', 'Log out from all devices': 'সব ডিভাইস থেকে লগআউট', 'Delete Account': 'অ্যাকাউন্ট মুছুন', 'Are you sure you want to do this?': 'আপনি কি নিশ্চিত?', 'Cancel': 'বাতিল', 'Wrong password.': 'পাসওয়ার্ড ভুল।', '1. Enter your password to confirm you own this account': '১. পাসওয়ার্ড লিখুন',
    'Two-factor authentication': 'দুই ধাপে লগইন', 'Search': 'খুঁজুন', '<span class="small me-1 navbar-text">Sort By:</span>': '<span class="small me-1 navbar-text">সাজান:</span>', '<span class="small me-1 navbar-text">Filter By:</span>': '<span class="small me-1 navbar-text">বাছাই:</span>',
    '<i class="fa fa-fw fa-sign-out me-1 small text-primary"/> Logout': '<i class="fa fa-fw fa-sign-out me-1 small text-primary"/> লগআউট', '<i class="fa fa-fw fa-id-card-o me-1 small text-primary"/> My Account': '<i class="fa fa-fw fa-id-card-o me-1 small text-primary"/> আমার অ্যাকাউন্ট',
    'Your Orders': 'আপনার অর্ডার', 'Sales Orders': 'অর্ডার', 'Follow, view or pay your orders': 'অর্ডারের খবর দেখুন', 'Quotations': 'কোটেশন', 'Quotations to review': 'কোটেশন', 'There are currently no sales orders for your account.': 'এখনো কোনো অর্ডার নেই।', 'There are currently no quotations for your account.': 'এখনো কোনো কোটেশন নেই।',
    '<span class="d-none d-md-inline">Sales Order #</span> <span class="d-block d-md-none">Ref.</span>': '<span class="d-none d-md-inline">অর্ডার নম্বর</span> <span class="d-block d-md-none">নম্বর</span>', 'Order Date': 'অর্ডারের তারিখ', 'Order Date:': 'অর্ডারের তারিখ:', 'Your Reference:': 'রেফারেন্স:', 'Quotation #': 'কোটেশন নম্বর', 'Quotation Date': 'তারিখ', 'Valid Until': 'মেয়াদ',
    '<i class="fa fa-fw fa-remove"/> Cancelled': '<i class="fa fa-fw fa-remove"/> বাতিল', '<i class="fa fa-fw fa-clock-o"/> Expired': '<i class="fa fa-fw fa-clock-o"/> মেয়াদ শেষ', '<i class="fa fa-fw fa-check" role="img" aria-label="Done" title="Done"/>Done': '<i class="fa fa-fw fa-check" role="img" aria-label="সম্পন্ন" title="সম্পন্ন"/>সম্পন্ন',
    'Sale Information': 'অর্ডারের তথ্য', 'Invoicing and Shipping Address': 'বিল ও ডেলিভারির ঠিকানা', 'Invoicing Address': 'বিলের ঠিকানা', 'Shipping Address': 'ডেলিভারির ঠিকানা', 'Products': 'পণ্য', 'Product': 'পণ্য', 'Quantity': 'সংখ্যা', 'Unit Price': 'দর', '<span>Taxes</span>': '<span>কর</span>', '<span>Amount</span>': '<span>টাকা</span>', '<span>Disc.%</span>': '<span>ছাড় %</span>', '<strong class="mr16">Subtotal</strong>': '<strong class="mr16">সাবটোটাল</strong>', 'Terms &amp; Conditions': 'শর্তাবলি', 'Terms &amp; Conditions:': 'শর্তাবলি:', 'Payment terms': 'পেমেন্টের শর্ত', 'Last Invoices': 'বিল',
    '<i class="fa fa-print"/> View Details': '<i class="fa fa-print"/> বিস্তারিত', 'View Details': 'বিস্তারিত', 'Download': 'ডাউনলোড', '<i class="fa fa-download"/> Download': '<i class="fa fa-download"/> ডাউনলোড', 'Your contact': 'যোগাযোগ', '<small class="text-muted">Your contact</small>': '<small class="text-muted">যোগাযোগ</small>', 'Send message': 'বার্তা পাঠান', 'Communication history': 'বার্তা', '<strong>Thank You!</strong><br/>': '<strong>ধন্যবাদ!</strong><br/>', 'Your order has been confirmed.': 'আপনার অর্ডার নিশ্চিত হয়েছে।', '<strong>This quotation has been canceled.</strong>': '<strong>এটি বাতিল হয়েছে।</strong>',
    '<i class="fa fa-rotate-right me-1"/> Order Again': '<i class="fa fa-rotate-right me-1"/> আবার অর্ডার করুন', 'Last Delivery Orders': 'ডেলিভারি', 'Date:': 'তারিখ:', 'Returns': 'রিটার্ন', 'Tracking:': 'ট্র্যাকিং:',
    '<span class="small badge text-bg-success orders_label_text_align"> <i class="fa fa-fw fa-truck"/> Shipped </span>': '<span class="small badge text-bg-success orders_label_text_align"> <i class="fa fa-fw fa-truck"/> পাঠানো হয়েছে </span>', '<i class="fa fa-fw fa-clock-o"/>Preparation': '<i class="fa fa-fw fa-clock-o"/>তৈরি হচ্ছে', '<i class="fa fa-fw fa-times"/>Cancelled': '<i class="fa fa-fw fa-times"/>বাতিল',
    'Invoices': 'বিল', 'Your Invoices': 'আপনার বিল', 'Follow, download or pay your invoices': 'বিল দেখুন ও ডাউনলোড করুন', 'There are currently no invoices and payments for your account.': 'এখনো কোনো বিল নেই।', 'Invoice #': 'বিল নম্বর', 'Invoice Date': 'বিলের তারিখ', 'Due Date': 'শেষ তারিখ', 'Status': 'অবস্থা', 'Amount Due': 'বাকি', 'Payment methods': 'পেমেন্টের উপায়', 'Manage your payment methods': 'পেমেন্টের উপায় দেখুন', 'Invoices &amp; Bills': 'বিল',
    '<i class="fa fa-fw fa-check" aria-label="Paid" title="Paid" role="img"/> <span class="d-none d-md-inline"> Paid</span>': '<i class="fa fa-fw fa-check" aria-label="পরিশোধিত" title="পরিশোধিত" role="img"/> <span class="d-none d-md-inline"> পরিশোধিত</span>', '<i class="fa fa-fw fa-clock-o" aria-label="Opened" title="Opened" role="img"/> <span class="d-none d-md-inline"> Waiting for Payment</span>': '<i class="fa fa-fw fa-clock-o" aria-label="বাকি" title="বাকি" role="img"/> <span class="d-none d-md-inline"> পেমেন্ট বাকি</span>',
}

flat = lambda s: ' '.join(s.split())


def unquote(block):
    return ''.join(re.findall(r'"((?:[^"\\]|\\.)*)"', block)).replace('\\n', '\n').replace('\\"', '"').replace('\\\\', '\\')


def quote(s):
    return '"%s"' % s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')


def main():
    table, used = {flat(k): v for k, v in T.items()}, set()
    for module in MODULES:
        pot = next((p for p in (ROOT / 'odoo17/addons' / module / 'i18n' / (module + '.pot'), ROOT / 'odoo17/odoo/addons' / module / 'i18n' / (module + '.pot')) if p.exists()), None)
        if not pot:
            continue
        out = []
        for entry in re.split(r'\n\n+', pot.read_text()):
            m = re.search(r'^msgid (.*?)^msgstr ', entry, re.S | re.M)
            if not m or '#. module' not in entry:
                continue
            msgid = unquote(m.group(1))
            if flat(msgid) not in table:
                continue
            lines = entry.split('\n')
            occ = [l for l in lines if l.startswith('#: ')]
            keep = [l for l in occ if ('res.country,name' in l if module == 'base' else 'ir.ui.view,arch_db' in l or l.startswith('#: code:'))]
            if not keep:
                continue
            used.add(flat(msgid))
            notes = [l for l in lines if l.startswith('#.')]
            out.append('\n'.join(notes + keep + ['msgid ' + quote(msgid), 'msgstr ' + quote(table[flat(msgid)])]))
        if out:
            path = ROOT / 'custom-addons' / module / 'i18n_extra' / 'bn.po'
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('msgid ""\nmsgstr ""\n"Content-Type: text/plain; charset=UTF-8\\n"\n"Language: bn\\n"\n\n' + '\n\n'.join(out) + '\n')
            print(module, len(out))
    print('not found in any module:', sorted(set(table) - used))


if __name__ == '__main__':
    main()
