"""
Tests for the SAP G/L cleaning script.

Covers: header detection, blank row removal, subtotal removal,
date normalization, amount cleaning (commas, parentheses, trailing minus).
"""

import os
import sys
import tempfile
from io import StringIO

import pandas as pd
import pytest

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, os.path.join(PROJECT_DIR, "skills", "sap-cash-gl-cleaning", "scripts"))

from clean_sap_cash_gl import clean_amount, clean_date, find_header_row, is_subtotal_row


class TestCleanAmount:
    def test_plain_positive(self):
        assert clean_amount("24850.00") == 24850.00

    def test_comma_separated(self):
        assert clean_amount("24,850.00") == 24850.00

    def test_parentheses_negative(self):
        assert clean_amount("(8,500.00)") == -8500.00

    def test_trailing_minus(self):
        assert clean_amount("35.00-") == -35.00

    def test_leading_minus(self):
        assert clean_amount("-35.00") == -35.00

    def test_empty_string(self):
        assert clean_amount("") == 0.0

    def test_nan(self):
        assert clean_amount(float("nan")) == 0.0

    def test_small_amount(self):
        assert clean_amount("18.42") == 18.42


class TestCleanDate:
    def test_dot_format(self):
        assert clean_date("01.02.2026") == "2026-01-02"

    def test_slash_format(self):
        assert clean_date("01/02/2026") == "2026-01-02"

    def test_iso_format_passthrough(self):
        assert clean_date("2026-01-02") == "2026-01-02"

    def test_empty_string(self):
        assert clean_date("") == ""

    def test_invalid_returns_original(self):
        result = clean_date("not-a-date")
        assert result == "not-a-date"


class TestFindHeaderRow:
    def test_header_found(self):
        # Header row must contain the anchor column AND at least 2 sibling columns
        # to distinguish it from report title rows like "Company Code: 1000 - Demo Co".
        lines = [
            "SAP Report Title,,,\n",
            "Company Code: 1000 - Demo Co,,,\n",
            "Company Code,Journal Entry,Posting Date,Amount in Company Code Currency\n",
            "1000,1900001,01.02.2026,100.00\n",
        ]
        assert find_header_row(lines) == 2

    def test_header_not_found(self):
        lines = ["No header here\n", "Also no header\n"]
        with pytest.raises(ValueError):
            find_header_row(lines)

    def test_report_title_row_is_not_header(self):
        # Regression: report title rows that contain 'Company Code' as a substring
        # must NOT be mistaken for the data header row.
        lines = [
            "Company Code: 1000 - PythonMuse Demo Company,,,\n",
            "Company Code,Journal Entry,Posting Date,Amount in Company Code Currency\n",
            "1000,1900001,01.02.2026,100.00\n",
        ]
        assert find_header_row(lines) == 1


class TestIsSubtotalRow:
    def test_subtotal_row_with_amount(self):
        # SAP footer subtotal: blank Journal Entry, real amount
        row = {"Journal Entry": "", "Amount in Company Code Currency": "16,333.42"}
        assert is_subtotal_row(row) is True

    def test_normal_row(self):
        row = {"Journal Entry": "1900001201", "Amount in Company Code Currency": "24850.00"}
        assert is_subtotal_row(row) is False

    def test_blank_journal_entry_is_subtotal(self):
        # Any row with a blank Journal Entry is treated as a non-transaction row
        # (subtotal, footer, or stray blank) and dropped from cleaned output.
        row = {"Journal Entry": "", "Amount in Company Code Currency": ""}
        assert is_subtotal_row(row) is True

    def test_nan_journal_entry_is_subtotal(self):
        # Regression: pandas reads blank cells as NaN; str(NaN) == 'nan'
        # — must still be recognized as a non-transaction row.
        row = {"Journal Entry": float("nan"), "Amount in Company Code Currency": "1,000.00"}
        assert is_subtotal_row(row) is True

    def test_subtotal_label_in_company_code_column(self):
        # SAP sometimes writes "Subtotal for G/L Account 100100" into the first column
        row = {"Journal Entry": "", "Company Code": "Subtotal for G/L Account 100100"}
        assert is_subtotal_row(row) is True


class TestCleanIntegration:
    """Integration test: run clean() on the actual raw SAP CSV."""

    def test_clean_actual_file(self, tmp_path):
        raw_file = os.path.join(PROJECT_DIR, "data", "raw", "sap", "sap_cash_gl_export_jan2026_raw.csv")
        if not os.path.exists(raw_file):
            pytest.skip("Raw SAP file not found")

        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "clean_sap_cash_gl",
            os.path.join(PROJECT_DIR, "skills", "sap-cash-gl-cleaning", "scripts", "clean_sap_cash_gl.py")
        )
        mod = importlib.util.module_from_spec(spec)
        # Temporarily redirect PROCESSED_DIR to tmp_path
        import clean_sap_cash_gl as csgl
        original = csgl.PROCESSED_DIR
        csgl.PROCESSED_DIR = str(tmp_path)
        try:
            out = csgl.clean(raw_file)
            df = pd.read_csv(out)
        finally:
            csgl.PROCESSED_DIR = original

        assert len(df) == 7, f"Expected 7 transaction rows, got {len(df)}"
        assert "Posting Date" in df.columns
        assert all(df["Posting Date"].str.match(r"\d{4}-\d{2}-\d{2}"))
        assert df["Amount in Company Code Currency"].dtype in (float, "float64")
        debit_sum = df["Debit Amount"].sum()
        # Credits are stored as negative (outflows) by the cleaner — use abs()
        credit_sum = df["Credit Amount"].abs().sum()
        net_sum = df["Amount in Company Code Currency"].sum()
        assert abs((debit_sum - credit_sum) - net_sum) < 0.02
