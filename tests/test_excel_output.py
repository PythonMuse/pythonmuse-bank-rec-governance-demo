"""
Tests for the Excel export script.

Covers: workbook creation, tab count, formula presence,
disclaimer text, and README tab content.
"""

import os
import sys
import tempfile

import pandas as pd
import pytest

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)

try:
    from openpyxl import load_workbook
    from openpyxl.utils import get_column_letter
    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False


EXPECTED_TABS = [
    "README",
    "Bank Statement Clean",
    "SAP Cash GL Clean",
    "Reconciliation Summary",
    "Matched Items",
    "Unmatched Bank Items",
    "Unmatched GL Items",
    "Tax Review Flags",
    "Validation Report",
    "Metadata",
]


@pytest.mark.skipif(not HAS_OPENPYXL, reason="openpyxl not installed")
class TestExcelExport:
    @pytest.fixture(autouse=True)
    def setup(self, tmp_path):
        """Run the export script with a temporary output path, if source files exist."""
        bank_clean = os.path.join(PROJECT_DIR, "data", "processed", "bank_statement_transactions_clean.csv")
        gl_clean = os.path.join(PROJECT_DIR, "data", "processed", "sap_cash_gl_jan2026_clean.csv")

        if not os.path.exists(bank_clean) or not os.path.exists(gl_clean):
            pytest.skip("Processed files not found — run the workflow first")

        sys.path.insert(0, os.path.join(PROJECT_DIR, "skills", "excel-export-standard", "scripts"))
        import export_bank_rec_to_excel as ex

        original_dir = ex.EXCEL_DIR
        original_out = ex.OUT_FILE
        ex.EXCEL_DIR = str(tmp_path)
        ex.OUT_FILE = str(tmp_path / "test_workpaper.xlsx")
        try:
            ex.export()
            self.out_file = ex.OUT_FILE
        finally:
            ex.EXCEL_DIR = original_dir
            ex.OUT_FILE = original_out

    def test_file_created(self):
        assert os.path.exists(self.out_file), "Excel file was not created"

    def test_tab_count(self):
        wb = load_workbook(self.out_file)
        assert len(wb.sheetnames) == 10, f"Expected 10 tabs, got {len(wb.sheetnames)}: {wb.sheetnames}"

    def test_all_expected_tabs_present(self):
        wb = load_workbook(self.out_file)
        for tab in EXPECTED_TABS:
            assert tab in wb.sheetnames, f"Missing tab: {tab}"

    def test_reconciliation_summary_has_formulas(self):
        wb = load_workbook(self.out_file)
        ws = wb["Reconciliation Summary"]
        formula_cells = []
        for row in ws.iter_rows():
            for cell in row:
                if cell.value and str(cell.value).startswith("="):
                    formula_cells.append(cell.coordinate)
        assert len(formula_cells) >= 3, (
            f"Expected at least 3 formula cells in Reconciliation Summary, found {len(formula_cells)}: {formula_cells}"
        )

    def test_readme_tab_has_disclaimer(self):
        wb = load_workbook(self.out_file)
        ws = wb["README"]
        all_text = " ".join(
            str(cell.value) for row in ws.iter_rows() for cell in row if cell.value
        )
        assert "disclaimer" in all_text.lower() or "AI assistance" in all_text, (
            "README tab missing disclaimer text"
        )

    def test_tax_flags_tab_has_disclaimer(self):
        wb = load_workbook(self.out_file)
        ws = wb["Tax Review Flags"]
        all_text = " ".join(
            str(cell.value) for row in ws.iter_rows() for cell in row if cell.value
        )
        assert "review flags only" in all_text.lower() or "not tax advice" in all_text.lower(), (
            "Tax Review Flags tab missing disclaimer"
        )

    def test_no_hardcoded_totals_in_rec_summary(self):
        """All total cells in Reconciliation Summary should use formulas, not hardcoded numbers."""
        wb = load_workbook(self.out_file)
        ws = wb["Reconciliation Summary"]
        total_labels = {"Adjusted Bank Balance", "G/L Ending Balance", "DIFFERENCE (should be zero)"}
        for row in ws.iter_rows():
            label_cell = row[0]
            if label_cell.value in total_labels:
                amount_cell = row[2] if len(row) > 2 else None
                if amount_cell and amount_cell.value:
                    assert str(amount_cell.value).startswith("="), (
                        f"Cell {amount_cell.coordinate} for '{label_cell.value}' contains hardcoded value: {amount_cell.value}"
                    )
