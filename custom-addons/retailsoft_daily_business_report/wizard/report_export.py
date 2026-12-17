import base64
import io

import xlsxwriter
from lxml import html

from odoo import models, fields, _
from odoo.exceptions import UserError


class DailyReportExport(models.TransientModel):
    _inherit = "retailsoft.daily.business.report"

    export_file = fields.Binary(readonly=True)
    export_filename = fields.Char(readonly=True)

    def action_print_pdf(self):
        self.ensure_one()
        self.action_generate()

        return self.env.ref(
            "retailsoft_daily_business_report.action_report_pdf"
        ).report_action(self)

    def action_export_excel(self):
        self.ensure_one()
        self.action_generate()

        output = io.BytesIO()

        workbook = xlsxwriter.Workbook(
            output,
            {
                "in_memory": True,
                "strings_to_formulas": False,
                "strings_to_urls": False,
            }
        )

        title_format = workbook.add_format({
            "bold": True,
            "font_size": 16,
            "font_color": "#FFFFFF",
            "bg_color": "#16324F",
        })

        section_format = workbook.add_format({
            "bold": True,
            "font_color": "#FFFFFF",
            "bg_color": "#237C80",
            "border": 1,
        })

        text_format = workbook.add_format({
            "border": 1,
            "text_wrap": True,
        })

        money_format = workbook.add_format({
            "border": 1,
            "num_format": '#,##0.00;[Red](#,##0.00)',
        })

        sheet = workbook.add_worksheet("Daily Business Report")

        sheet.set_column("A:A", 48)
        sheet.set_column("B:E", 23)

        sheet.merge_range(
            "A1:E1",
            "RetailSoft Daily Business Report",
            title_format
        )

        sheet.write("A2", self.env.company.name)
        sheet.write(
            "A3",
            "%s to %s" % (self.date_from, self.date_to)
        )

        sheet.write("A4", "Currency: BDT")
        sheet.freeze_panes(5, 0)

        document = html.fromstring(self.result)

        row_index = 5

        for table in document.xpath("//table"):
            heading = table.xpath(
                "preceding-sibling::h4[1]/text()"
            )

            sheet.merge_range(
                row_index, 0, row_index, 4,
                heading[0] if heading else "Report",
                section_format
            )

            row_index += 1

            for row in table.xpath(".//tr"):
                for col_index, cell in enumerate(
                    row.xpath("./td|./th")
                ):
                    value = " ".join(
                        cell.text_content().split()
                    )

                    if value.endswith(" BDT"):
                        try:
                            number = float(
                                value[:-4].replace(",", "")
                            )

                            sheet.write_number(
                                row_index,
                                col_index,
                                number,
                                money_format
                            )

                            continue
                        except ValueError:
                            pass

                    sheet.write_string(
                        row_index,
                        col_index,
                        value,
                        section_format
                        if cell.tag == "th"
                        else text_format
                    )

                row_index += 1

            row_index += 2

        sheet.merge_range(
            row_index, 0, row_index, 4,
            "POS profit and posted accounting profit "
            "are separate measures. Missing costs "
            "must be reviewed.",
            text_format
        )

        sheet.set_row(row_index, 35)

        workbook.close()

        filename = (
            "RetailSoft_Daily_Report_%s_%s.xlsx"
            % (self.date_from, self.date_to)
        )

        self.write({
            "export_file": base64.b64encode(
                output.getvalue()
            ),
            "export_filename": filename,
        })

        return {
            "type": "ir.actions.act_url",
            "url": (
                "/web/content?"
                "model=%s&id=%s&field=export_file"
                "&filename_field=export_filename"
                "&download=true"
                % (self._name, self.id)
            ),
            "target": "self",
        }
