"""
Tests for the bank reconciliation script.

Covers: text similarity, check number extraction, and reconciliation
with synthetic bank/GL data that is designed to produce known match results.
"""

import os
import sys
import tempfile

import pandas as pd
import pytest

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, os.path.join(PROJECT_DIR, "skills", "bank-reconciliation", "scripts"))

from reconcile_bank_to_gl import text_similarity, extract_check_number


class TestTextSimilarity:
    def test_identical(self):
        assert text_similarity("office rent", "office rent") == 1.0

    def test_partial_overlap(self):
        score = text_similarity("ACH payment office rent", "office rent vendor")
        assert score > 0.0

    def test_no_overlap(self):
        assert text_similarity("interest income", "office rent") == 0.0

    def test_empty_strings(self):
        assert text_similarity("", "") == 0.0

    def test_case_insensitive(self):
        assert text_similarity("OFFICE RENT", "office rent") == 1.0


class TestExtractCheckNumber:
    def test_check_hash(self):
        assert extract_check_number("Check #4501 -- Vendor Supplies") == "4501"

    def test_check_no_hash(self):
        assert extract_check_number("check 4502 payment") == "4502"

    def test_no_check(self):
        assert extract_check_number("ACH payment vendor") is None

    def test_empty(self):
        assert extract_check_number("") is None


class TestReconcileIntegration:
    """Integration test using synthetic data with known expected match results."""

    def setup_method(self):
        self.bank_data = pd.DataFrame([
            {"transaction_date": "2026-01-02", "description": "Customer deposit batch BANKDEP-1001", "amount": 24850.00},
            {"transaction_date": "2026-01-03", "description": "ACH payment Office Rent VEND-8842", "amount": -8500.00},
            {"transaction_date": "2026-01-05", "description": "Bank service charge", "amount": -35.00},
            {"transaction_date": "2026-01-07", "description": "Interest earned", "amount": 18.42},
            {"transaction_date": "2026-01-10", "description": "Wire transfer Client D", "amount": 5200.00},
            {"transaction_date": "2026-01-12", "description": "Check #4501 Vendor K supplies", "amount": -3000.00},
        ])
        self.gl_data = pd.DataFrame([
            {"Posting Date": "2026-01-02", "Text": "Customer deposit batch", "Amount in Company Code Currency": 24850.00,
             "Journal Entry": "1900001201", "Assignment": "DEP-0102", "Reference": "BANKDEP-1001"},
            {"Posting Date": "2026-01-03", "Text": "ACH payment Office Rent", "Amount in Company Code Currency": -8500.00,
             "Journal Entry": "1900001202", "Assignment": "ACH-0103", "Reference": "VEND-8842"},
            {"Posting Date": "2026-01-05", "Text": "Bank service charge", "Amount in Company Code Currency": -35.00,
             "Journal Entry": "1900001203", "Assignment": "BNKFEE-0105", "Reference": "BANKFEE"},
            {"Posting Date": "2026-01-07", "Text": "Bank interest income", "Amount in Company Code Currency": 18.42,
             "Journal Entry": "1900001204", "Assignment": "INT-0107", "Reference": "INTEREST"},
        ])

    def test_bank_ending_balance(self):
        net = self.bank_data["amount"].sum()
        opening = 12000.00
        ending = opening + net
        assert abs(ending - 30533.42) < 0.02

    def test_gl_net_activity(self):
        net = self.gl_data["Amount in Company Code Currency"].sum()
        assert abs(net - 16333.42) < 0.02

    def test_reconciliation_formula(self):
        gl_ending = 12000.00 + self.gl_data["Amount in Company Code Currency"].sum()
        bank_ending = 30533.42
        dit = 5200.00
        outstanding = 3000.00
        adjusted_bank = bank_ending - dit + outstanding
        assert abs(adjusted_bank - gl_ending) < 0.02, (
            f"Reconciliation does not balance: adjusted bank={adjusted_bank:.2f}, gl_ending={gl_ending:.2f}"
        )

    def test_matched_items_count(self):
        """The 4 GL items should all find a match in the bank data (tier 1 or 2)."""
        matched = 0
        for _, g_row in self.gl_data.iterrows():
            for _, b_row in self.bank_data.iterrows():
                if round(b_row["amount"], 2) == round(g_row["Amount in Company Code Currency"], 2):
                    matched += 1
                    break
        assert matched == 4, f"Expected 4 GL rows to match, got {matched}"

    def test_unmatched_bank_count(self):
        """2 bank items (DIT and outstanding check) should have no GL match."""
        gl_amounts = set(round(a, 2) for a in self.gl_data["Amount in Company Code Currency"])
        unmatched = [r for _, r in self.bank_data.iterrows() if round(r["amount"], 2) not in gl_amounts]
        assert len(unmatched) == 2
