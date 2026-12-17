"""The one place that says what replaces the vendor name, and the patches to the translation machinery.

Only the capitalised word is replaced ("Odoo", "ODOO"). Lowercase "odoo" is code: the python package,
URLs, module names, CSS classes. Changing those would break the app.
"""
import itertools
import logging

from markupsafe import Markup, escape

from odoo.tools import translate

_logger = logging.getLogger(__name__)

BRAND = 'System'
_PAIRS = (('Odoo', BRAND), ('ODOO', BRAND.upper()))


def debrand(value):
    """Return value with the vendor name replaced. Works on str and Markup; anything else comes back as it is."""
    if isinstance(value, str) and ('Odoo' in value or 'ODOO' in value):
        for old, new in _PAIRS:
            value = value.replace(old, new)
    return value


# --- python _() and _lt() -------------------------------------------------------------------------
# For English, Odoo returns the source string without any lookup, so the replacement has to happen
# after _get_translation. _get_translation finds the language two frames up the stack, so these
# replacements keep the exact frame count of the originals: no wrapper around the call.

def _gettext_call(self, source, *args, **kwargs):
    translation = debrand(self._get_translation(source))
    assert not (args and kwargs)
    if args or kwargs:
        if any(isinstance(a, Markup) for a in itertools.chain(args, kwargs.values())):
            translation = escape(translation)
        try:
            return translation % (args or kwargs)
        except (TypeError, ValueError, KeyError):
            bad = translation
            translation = debrand(source) % (args or kwargs)
            _logger.exception('Bad translation %r for string %r', bad, source)
    return translation


def _lazy_str(self):
    translation = debrand(translate._._get_translation(self._source, self._module))
    if self._args:
        try:
            return translation % self._args
        except (TypeError, ValueError, KeyError):
            bad = translation
            translation = debrand(self._source) % self._args
            _logger.exception('Bad translation %r for string %r', bad, self._source)
    return translation


# --- web client translations (Bangla and any other installed language) ----------------------------
# English terms are handled in the browser (static/src/terms.js); here the translated values get the
# same treatment, since many translations keep the Latin word.

_load_web_translations = translate.CodeTranslations._load_web_translations


def _load_web_translations_debranded(self, module_name, lang):
    _load_web_translations(self, module_name, lang)
    for message in self.web_translations[(module_name, lang)]['messages']:
        message['string'] = debrand(message['string'])


translate.GettextAlias.__call__ = _gettext_call
translate._lt.__str__ = _lazy_str
translate.CodeTranslations._load_web_translations = _load_web_translations_debranded
translate.code_translations.web_translations.clear()
