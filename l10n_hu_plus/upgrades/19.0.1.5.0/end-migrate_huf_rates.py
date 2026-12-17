# -*- coding: utf-8 -*-
# author: Online ERP
import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    """Backfill stored ``l10n_hu_huf_rate`` on posted/cancelled non-HUF company HU invoices."""
    env = api.Environment(cr, SUPERUSER_ID, {})
    updated_count = env["account.move"]._l10n_hu_migrate_huf_rates()
    _logger.info("Migrated l10n_hu_huf_rate on %s account.move record(s)", updated_count)
