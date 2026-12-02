# -*- coding: utf-8 -*-
# author: Online ERP
from __future__ import annotations

from typing import TYPE_CHECKING
from odoo.tests.common import tagged
from .common import L10nHuPlusTestCommon

if TYPE_CHECKING:
    from odoo.addons.account.models.account_move import AccountMove


@tagged("l10n_hu_plus", "post_install_l10n", "post_install", "-at_install")
class TestProformaPdfFilename(L10nHuPlusTestCommon):
    """Test suite for proforma PDF download filenames.

    Tests cover:
    - Unnumbered drafts with proforma names get unique filenames based on the proforma name only
    - Slash and space characters in proforma names are replaced for filesystem safety
    - Unnumbered drafts without proforma name get unique filenames based on the record ID
    - Numbered invoices keep the standard filename, even with a proforma name
    """

    # -------------------------------------------------------------------------
    # HELPERS
    # -------------------------------------------------------------------------

    def _create_draft_proforma(self, proforma_name: str) -> AccountMove:
        """Create a draft invoice with the given HU+ proforma name.

        :param str proforma_name: value for ``l10n_hu_proforma_name``
        :return: draft customer invoice
        :rtype: AccountMove
        """
        invoice = self._create_hu_invoice()
        invoice.write({"l10n_hu_proforma_name": proforma_name})
        return invoice

    # -------------------------------------------------------------------------
    # TEST: UNIQUE PROFORMA FILENAMES
    # -------------------------------------------------------------------------

    def test_proforma_pdf_filenames_are_unique_per_proforma_name(self) -> None:
        """Verify two draft proformas get distinct PDF filenames from their proforma names."""
        invoice_a = self._create_draft_proforma("PROF-001")
        invoice_b = self._create_draft_proforma("PROF-002")
        filename_a = invoice_a._get_invoice_proforma_pdf_report_filename()
        filename_b = invoice_b._get_invoice_proforma_pdf_report_filename()
        self.assertEqual(filename_a, "PROF-001.pdf")
        self.assertEqual(filename_b, "PROF-002.pdf")
        self.assertNotEqual(filename_a, filename_b)

    def test_proforma_pdf_filename_omits_company_vat(self) -> None:
        """Verify the proforma filename is the same with and without a company VAT number."""
        invoice = self._create_draft_proforma("PROF-001")
        invoice.company_id.vat = False
        self.assertEqual(invoice._get_invoice_proforma_pdf_report_filename(), "PROF-001.pdf")

    # -------------------------------------------------------------------------
    # TEST: CHARACTER REPLACEMENT
    # -------------------------------------------------------------------------

    def test_proforma_pdf_filename_replaces_slash_in_proforma_name(self) -> None:
        """Verify slash characters in the proforma name become underscores in the filename."""
        invoice = self._create_draft_proforma("PROF/2026/001")
        self.assertEqual(invoice._get_invoice_proforma_pdf_report_filename(), "PROF_2026_001.pdf")

    def test_proforma_pdf_filename_replaces_space_in_proforma_name(self) -> None:
        """Verify space characters in the proforma name become underscores in the filename."""
        invoice = self._create_draft_proforma("PROF 2026 001")
        self.assertEqual(invoice._get_invoice_proforma_pdf_report_filename(), "PROF_2026_001.pdf")

    # -------------------------------------------------------------------------
    # TEST: DRAFT WITHOUT PROFORMA
    # -------------------------------------------------------------------------

    def test_proforma_pdf_filename_without_proforma_uses_record_id(self) -> None:
        """Verify unnumbered drafts without proforma name get the record ID in the standard draft filename."""
        invoice = self._create_hu_invoice()
        self.assertFalse(invoice.l10n_hu_proforma_name)
        self.assertEqual(invoice._get_invoice_proforma_pdf_report_filename(), f"Draft_Invoice_{invoice.id}_proforma.pdf")

    def test_proforma_pdf_filenames_without_proforma_are_unique(self) -> None:
        """Verify two unnumbered drafts without proforma name get distinct PDF filenames."""
        invoice_a = self._create_hu_invoice()
        invoice_b = self._create_hu_invoice()
        self.assertNotEqual(invoice_a._get_invoice_proforma_pdf_report_filename(), invoice_b._get_invoice_proforma_pdf_report_filename())

    # -------------------------------------------------------------------------
    # TEST: NUMBERED INVOICES
    # -------------------------------------------------------------------------

    def test_proforma_pdf_filename_of_posted_invoice_uses_invoice_name(self) -> None:
        """Verify posted invoices keep the standard filename based on the invoice number."""
        invoice = self._create_hu_invoice()
        invoice.action_post()
        self.assertEqual(invoice._get_invoice_proforma_pdf_report_filename(), f"{invoice.name.replace('/', '_')}_proforma.pdf")

    def test_proforma_pdf_filename_of_numbered_draft_ignores_proforma_name(self) -> None:
        """Verify drafts that already have an invoice number keep the standard filename despite a proforma name."""
        invoice = self._create_draft_proforma("PROF-001")
        invoice.action_post()
        invoice.button_draft()
        self.assertEqual(invoice.state, "draft")
        expected_filename = f"Draft_Invoice_{invoice.name.replace('/', '_')}_proforma.pdf"
        self.assertEqual(invoice._get_invoice_proforma_pdf_report_filename(), expected_filename)
