"""
Generate a synthetic bank statement PDF for January 2026 demo.

Adapted from pythonmuse-workflow-kit/src/generate_sample_pdf.py.
Creates a realistic-looking statement for PythonMuse Demo Company, Acme National Bank.

All data is synthetic — no real PII. Safe to commit.

Transactions are intentionally designed to produce realistic reconciling differences
when compared against data/raw/sap/sap_cash_gl_export_jan2026_raw.csv:

  Match tier 1 (exact): 24,850 deposit, -8,500 rent, -35 bank fee, +18.42 interest,
                        +15,750 cash deposit (also triggers Form 8300 review flag).
  Match tier 2 (date tolerance): +5,200 wire — bank cleared 01/12, GL posted 01/10.
  Bank-only (need adjusting JE): -45 NSF returned item fee, -25 wire transfer fee.
  G/L-only (outstanding check): -3,000 Check #4501 (in books, not yet cleared bank).

  Bank ending:        49,213.42
  + DIT:                   0.00
  - Outstanding checks: (3,000.00)
  - Bank fees not on books: (70.00)
  Adjusted bank:      46,143.42

  G/L ending:         46,283.42
  - Bank fees not on books: (70.00) [adjusting entry needed]
  Adjusted books:     46,213.42

  Note: Adjusted bank includes the outstanding-check effect (49,213.42 - 3,000 = 46,213.42)
  which equals adjusted books (46,283.42 - 70.00 = 46,213.42). Difference: 0.00.

Usage:
    python scripts/generate_demo_bank_statement.py

Output:
    data/raw/bank/demo_bank_statement_jan2026.pdf

Requirements:
    pip install reportlab
"""

import os

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import inch
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
except ImportError:
    print("reportlab is required. Install it with: pip install reportlab")
    raise

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
OUT_DIR = os.path.join(PROJECT_DIR, "data", "raw", "bank")
os.makedirs(OUT_DIR, exist_ok=True)
OUT_PATH = os.path.join(OUT_DIR, "demo_bank_statement_jan2026.pdf")


def generate():
    doc = SimpleDocTemplate(
        OUT_PATH,
        pagesize=letter,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("BankTitle", parent=styles["Heading1"], fontSize=16, spaceAfter=6)
    subtitle_style = ParagraphStyle("BankSubtitle", parent=styles["Normal"], fontSize=10,
                                    textColor=colors.grey, spaceAfter=12)
    normal = styles["Normal"]

    elements = []

    elements.append(Paragraph("Acme National Bank", title_style))
    elements.append(Paragraph("123 Finance Street, Anytown, ST 00000", subtitle_style))
    elements.append(Spacer(1, 12))

    account_info = [
        ["Account Holder:", "PythonMuse Demo Company"],
        ["Account Number:", "XXXX-XXXX-5678"],
        ["Statement Period:", "January 1, 2026 -- January 31, 2026"],
        ["Opening Balance:", "$12,000.00"],
        ["Closing Balance:", "$49,213.42"],
    ]
    info_table = Table(account_info, colWidths=[2 * inch, 4.5 * inch])
    info_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
    ]))
    elements.append(info_table)
    elements.append(Spacer(1, 18))

    elements.append(Paragraph("Transaction Detail", styles["Heading2"]))
    elements.append(Spacer(1, 6))

    # See module docstring for the full reconciliation logic.
    transactions = [
        ["Date", "Description", "Amount", "Balance"],
        ["01/01", "Opening Balance", "", "$12,000.00"],
        ["01/02", "ACH Deposit -- Customer Deposit Batch Ref BANKDEP-1001", "$24,850.00", "$36,850.00"],
        ["01/03", "ACH Payment -- Office Rent Vendor_8842", "($8,500.00)", "$28,350.00"],
        ["01/05", "Bank Service Charge", "($35.00)", "$28,315.00"],
        ["01/07", "Interest Earned", "$18.42", "$28,333.42"],
        ["01/12", "Wire Transfer -- Client_D Project Advance", "$5,200.00", "$33,533.42"],
        ["01/15", "Cash Deposit -- Counter Deposit Currency Customer ABC", "$15,750.00", "$49,283.42"],
        ["01/22", "NSF Returned Item Fee -- Check from Customer_R", "($45.00)", "$49,238.42"],
        ["01/28", "Wire Transfer Fee", "($25.00)", "$49,213.42"],
        ["01/31", "Closing Balance", "", "$49,213.42"],
    ]

    tx_table = Table(transactions, colWidths=[0.8 * inch, 3.7 * inch, 1.2 * inch, 1.2 * inch])
    tx_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#003144")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 10),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 1), (-1, -1), 9),
        ("ALIGN", (2, 0), (3, -1), "RIGHT"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F5F5F5")]),
        ("LINEBELOW", (0, 0), (-1, 0), 1, colors.HexColor("#003144")),
        ("LINEBELOW", (0, -1), (-1, -1), 0.5, colors.grey),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    elements.append(tx_table)
    elements.append(Spacer(1, 18))

    elements.append(Paragraph(
        "This is a synthetic bank statement generated for demonstration purposes. "
        "All names, account numbers, and transactions are fictional.",
        ParagraphStyle("Footer", parent=normal, fontSize=8, textColor=colors.grey),
    ))

    doc.build(elements)
    print(f"[OK] Generated: {OUT_PATH}")


if __name__ == "__main__":
    generate()
