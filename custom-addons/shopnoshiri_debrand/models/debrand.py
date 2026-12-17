import base64

from odoo import api, models
from odoo.tools import file_open

from ..brand import BRAND, debrand


def _debrand_fields(fields):
    for description in fields.values():
        for key in ('string', 'help'):
            if key in description:
                description[key] = debrand(description[key])
        if isinstance(description.get('selection'), list):
            description['selection'] = [(value, debrand(label)) for value, label in description['selection']]
    return fields


class Base(models.AbstractModel):
    """Back-office screens: form, list, kanban and settings layouts, field labels, help and choices."""
    _inherit = 'base'

    @api.model
    def get_view(self, view_id=None, view_type='form', **options):
        result = super().get_view(view_id, view_type, **options)
        if 'arch' in result:
            result['arch'] = debrand(result['arch'])
        return result

    @api.model
    def get_views(self, views, options=None):
        # again here: some models (users, settings) add labels in their own fields_get after this one ran
        result = super().get_views(views, options)
        for fields in result.get('models', {}).values():
            _debrand_fields(fields)
        return result

    @api.model
    def fields_get(self, allfields=None, attributes=None):
        return _debrand_fields(super().fields_get(allfields, attributes))


class ResUsers(models.Model):
    """User form: the access-rights choices are added after the general fields_get ran."""
    _inherit = 'res.users'

    @api.model
    def fields_get(self, allfields=None, attributes=None):
        return _debrand_fields(super().fields_get(allfields, attributes))


class IrQweb(models.AbstractModel):
    """Website, portal, login, emails and PDF reports, and the page that starts the back office."""
    _inherit = 'ir.qweb'

    def _render(self, template, values=None, **options):
        return debrand(super()._render(template, values, **options))


class MailRenderMixin(models.AbstractModel):
    """Email subjects and bodies, also those written in the simple template language."""
    _inherit = 'mail.render.mixin'

    def _render_template(self, template_src, model, res_ids, engine='inline_template', add_context=None, options=None):
        rendered = super()._render_template(template_src, model, res_ids, engine=engine, add_context=add_context, options=options)
        return {res_id: debrand(value) for res_id, value in rendered.items()}


class IrActionsActWindow(models.Model):
    """The title of a screen and the help shown when a list is empty."""
    _inherit = 'ir.actions.act_window'

    def read(self, fields=None, load='_classic_read'):
        result = super().read(fields, load)
        for values in result:
            for key in ('name', 'help'):
                if key in values:
                    values[key] = debrand(values[key])
        return result


class IrModuleModule(models.Model):
    """The Apps screen."""
    _inherit = 'ir.module.module'

    def read(self, fields=None, load='_classic_read'):
        result = super().read(fields, load)
        for values in result:
            for key in ('shortdesc', 'summary', 'description', 'description_html', 'author', 'display_name'):
                if key in values:
                    values[key] = debrand(values[key])
        return result


class ShopnoshiriDebrand(models.AbstractModel):
    """Stored text that keeps the name: run on install and on every upgrade of this add-on."""
    _name = 'shopnoshiri.debrand'
    _description = 'Replace the vendor name in stored records'

    @api.model
    def _apply(self):
        # the chat bot that greets new users, and its picture
        bot = self.env.ref('base.partner_root')
        bot.name = debrand(bot.name)
        with file_open('shopnoshiri_suite/static/description/icon.png', 'rb') as icon:
            bot.image_1920 = base64.b64encode(icon.read())
        # name of the app when installed on a phone or desktop
        self.env['ir.config_parameter'].sudo().set_param('web.web_app_name', BRAND)
        # email templates (subject and body, every language) and chat messages already sent
        cr = self.env.cr
        for table, column in (('mail_template', 'subject'), ('mail_template', 'body_html')):
            cr.execute(f"""
                UPDATE {table}
                   SET {column} = replace(replace({column}::text, 'Odoo', %s), 'ODOO', %s)::jsonb
                 WHERE {column}::text LIKE '%%Odoo%%' OR {column}::text LIKE '%%ODOO%%'
            """, (BRAND, BRAND.upper()))
        # only the bot's own messages: what people wrote stays as they wrote it
        cr.execute("""
            UPDATE mail_message SET body = replace(body, 'Odoo', %s)
             WHERE body LIKE '%%Odoo%%' AND author_id = %s
        """, (BRAND, bot.id))
        self.env['mail.template'].invalidate_model(['subject', 'body_html'])
        self.env['mail.message'].invalidate_model(['body'])
