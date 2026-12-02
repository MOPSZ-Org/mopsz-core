# -*- coding: utf-8 -*-
# author: Online ERP
from __future__ import annotations

from typing import TYPE_CHECKING

from lxml import html

from odoo.tests.common import tagged

from .common import L10nHuPlusTestCommon

if TYPE_CHECKING:
    from odoo.addons.account.models.account_move import AccountMove
    from odoo.addons.l10n_hu_plus.models.tag import L10nHuPlusTag


@tagged("l10n_hu_plus", "post_install_l10n", "post_install", "-at_install")
class TestInvoiceReportMulticompany(L10nHuPlusTestCommon):
    """Test suite for HU+ invoice PDF multi-company report guards.

    Tests cover:
    - Inherit uses position="after" with HU fiscal-country guard (not a blind replace)
    - Combined QWeb keeps the core layout_document_title and adds a guarded override
    - HU company with document type renders the HU title block
    - Non-HU fiscal country keeps the core title and omits the HU title block
    """

    @classmethod
    def setUpClass(cls) -> None:
        """Create a HU document type used by invoice report title tests."""
        super().setUpClass()
        cls.company = cls.company_data["company"]
        cls.document_type: L10nHuPlusTag = cls.env["l10n.hu.plus.tag"].create({
            "code": "INVOICE-NORMAL",
            "company": cls.company.id,
            "name": "Invoice",
            "priority": 1,
            "tag_type": "document_type",
            "technical_name": "invoice_normal",
        })

    # -------------------------------------------------------------------------
    # HELPERS
    # -------------------------------------------------------------------------

    def _create_invoice_with_document_type(self) -> AccountMove:
        """Create a draft customer invoice with HU document type set.

        :return: draft out_invoice with l10n_hu_document_type
        :rtype: AccountMove
        """
        invoice = self.create_invoice_simple()
        invoice.write({"l10n_hu_document_type": self.document_type.id})
        return invoice

    def _render_invoice_html(self, move: AccountMove) -> str:
        """Render the standard invoice report as HTML string.

        :param AccountMove move: invoice/bill to render
        :return: decoded QWeb HTML
        :rtype: str
        """
        report_html = self.env["ir.actions.report"]._render_qweb_html("account.account_invoices", move.ids)[0]
        if isinstance(report_html, bytes):
            return report_html.decode("utf-8")
        return report_html

    def _hu_title_nodes(self, report_html: str):
        """Return HU title marker nodes from rendered invoice HTML.

        :param str report_html: rendered invoice HTML
        :return: lxml nodes matching the HU title block
        """
        return html.fromstring(report_html).xpath("//div[@name='l10n_hu_invoice_document_type_and_number']")

    # -------------------------------------------------------------------------
    # TEST: INHERIT ARCH
    # -------------------------------------------------------------------------

    def test_inherit_uses_after_with_hu_company_guard(self) -> None:
        """Verify the HU+ report inherit does not blindly replace the core title."""
        view = self.env.ref("l10n_hu_plus.report_invoice_document_inherit")
        arch = view.arch_db
        self.assertIn('expr="//t[@t-set=\'layout_document_title\']"', arch)
        self.assertIn('position="after"', arch)
        self.assertNotIn('position="replace"', arch)
        self.assertIn("o.company_id.account_fiscal_country_id.code == 'HU'", arch)
        self.assertIn('t-set="layout_document_title"', arch)

    def test_combined_arch_keeps_core_title_and_adds_hu_override(self) -> None:
        """Verify combined report arch keeps core title and adds a HU-guarded override."""
        combined = self.env.ref("account.report_invoice_document").get_combined_arch()
        self.assertGreaterEqual(
            combined.count('t-set="layout_document_title"'),
            2,
            "Core title must remain; HU override must be added with position='after'",
        )
        self.assertIn("o.company_id.account_fiscal_country_id.code == 'HU'", combined)
        self.assertIn('name="l10n_hu_invoice_document_type_and_number"', combined)

    # -------------------------------------------------------------------------
    # TEST: RENDER HU / NON-HU
    # -------------------------------------------------------------------------

    def test_hu_company_renders_document_type_title_block(self) -> None:
        """Verify HU fiscal country renders the HU document-type title block."""
        self.assertEqual(self.company.account_fiscal_country_id.code, "HU")
        invoice = self._create_invoice_with_document_type()
        self.assertTrue(invoice.l10n_hu_document_type)
        report_html = self._render_invoice_html(invoice)
        self.assertEqual(len(self._hu_title_nodes(report_html)), 1)
        self.assertIn('name="l10n_hu_invoice_document_type_and_number"', report_html)

    def test_non_hu_company_keeps_core_title_without_hu_block(self) -> None:
        """Verify non-HU fiscal country keeps core title and omits the HU title block."""
        invoice = self._create_invoice_with_document_type()
        self.assertTrue(invoice.l10n_hu_document_type)
        self.company.write({"account_fiscal_country_id": self.env.ref("base.de").id})
        self.assertEqual(invoice.company_id.account_fiscal_country_id.code, "DE")
        report_html = self._render_invoice_html(invoice)
        self.assertFalse(
            self._hu_title_nodes(report_html),
            "Non-HU companies must not get the HU document-type title block",
        )
        self.assertNotIn('name="l10n_hu_invoice_document_type_and_number"', report_html)
        # Core layout title for draft out_invoice is "Draft Invoice"
        tree = html.fromstring(report_html)
        title_texts = [node.text_content().strip() for node in tree.xpath("//h2")]
        self.assertTrue(
            any("Draft Invoice" in text or "Invoice" in text for text in title_texts),
            f"Core invoice title missing from non-HU report; h2 texts={title_texts!r}",
        )
