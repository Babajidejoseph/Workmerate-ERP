"""
Workmerate ERP Suite - Document Generation Module

Provides PDF generation capabilities for:
- Sales receipts (Tax-compliant with VAT)
- Business reports
- Consultation summaries

Uses FPDF2 library for PDF creation with professional styling.
"""

import os
from datetime import datetime
from typing import Any, Dict, Optional
import random

from fpdf import FPDF

from logger import get_logger

# Module logger
log = get_logger("document_gen")

# Constants
DEFAULT_RECEIPTS_DIR = "receipts"
LOGO_PATH = os.path.join(os.path.dirname(__file__), "workmerate_logo.png")

# Company Information
COMPANY_NAME = "WORKMERATE ERP SUITE"
COMPANY_TAGLINE = "Elite Compliance & Business Automation"
COMPANY_ADDRESS = "No 23 Ven Adefile Street, Off Lajorin Road, G.R.A Ilorin, Kwara State"
COMPANY_PHONE = "08036014972"

# Nigerian Tax Constants
VAT_RATE = 0.075  # 7.5% VAT

# Color scheme (RGB) - Dark Olive Green Theme
HEADER_BG_COLOR = (85, 107, 47)  # Dark Olive Green
HEADER_TEXT_COLOR = (255, 255, 255)  # White
BODY_TEXT_COLOR = (40, 40, 40)  # Dark Gray
TABLE_HEADER_BG = (85, 107, 47)  # Dark Olive Green
TABLE_HEADER_TEXT = (255, 255, 255)  # White
TABLE_ALT_ROW = (245, 245, 245)  # Light Gray
ACCENT_COLOR = (85, 107, 47)  # Dark Olive Green
FOOTER_TEXT_COLOR = (100, 100, 100)  # Medium Gray


class WorkmeratePDF(FPDF):
    """
    Custom PDF class with Workmerate branding.
    
    Provides consistent header and footer styling across all generated documents.
    """
    
    def __init__(self, logo_path: Optional[str] = None):
        """
        Initialize PDF with optional logo.
        
        Args:
            logo_path: Optional path to company logo image
        """
        super().__init__()
        self.logo_path = logo_path or LOGO_PATH
    
    def header(self) -> None:
        """Render professional header with company branding."""
        # Background rectangle
        self.set_fill_color(*HEADER_BG_COLOR)
        self.rect(0, 0, 210, 35, 'F')
        
        # Logo (if available)
        if self.logo_path and os.path.exists(self.logo_path):
            try:
                self.image(self.logo_path, 10, 5, 45)
            except Exception as e:
                log.warning(f"Failed to load logo: {e}")
        
        # Company name
        self.set_text_color(*HEADER_TEXT_COLOR)
        self.set_font('Arial', 'B', 18)
        self.set_xy(60, 10)
        self.cell(0, 8, COMPANY_NAME, 0, 1, 'L')
        
        # Tagline
        self.set_font('Arial', 'I', 9)
        self.set_xy(60, 18)
        self.cell(0, 5, COMPANY_TAGLINE, 0, 1, 'L')
        
        self.ln(20)
    
    def footer(self) -> None:
        """Render footer with company info and page number."""
        self.set_y(-25)
        self.set_font('Arial', '', 8)
        self.set_text_color(*FOOTER_TEXT_COLOR)
        
        # Address and contact
        self.cell(0, 4, f"{COMPANY_ADDRESS}", 0, 1, 'C')
        self.cell(0, 4, f"Tel: {COMPANY_PHONE} | www.workmerate.com", 0, 1, 'C')
        self.cell(0, 4, f"Page {self.page_no()}", 0, 0, 'C')


def _ensure_output_directory(directory: str) -> None:
    """Ensure output directory exists."""
    if not os.path.exists(directory):
        os.makedirs(directory)
        log.info(f"Created output directory: {directory}")


def _sanitize_text(text: str) -> str:
    """Sanitize text for PDF output."""
    try:
        return text.encode('latin-1', 'replace').decode('latin-1')
    except Exception:
        return text


def _generate_receipt_number() -> str:
    """Generate a unique receipt number."""
    date_part = datetime.now().strftime("%Y%m%d")
    random_part = random.randint(1000, 9999)
    return f"WM-{date_part}-{random_part}"


def generate_receipt(
    sale_data: Dict[str, Any],
    filename: str = "receipt.pdf",
    output_dir: str = DEFAULT_RECEIPTS_DIR,
    logo_path: Optional[str] = None
) -> str:
    """
    Generate a professional, tax-compliant sales receipt PDF.
    
    Args:
        sale_data: Dictionary containing sale details:
            - product: Product name
            - quantity: Number of units sold
            - unit_price: Price per unit (optional, calculated from total_price/quantity)
            - total_price: Total transaction amount
        filename: Output filename for the PDF
        output_dir: Directory to save the PDF
        logo_path: Optional path to company logo
        
    Returns:
        Absolute path to the generated PDF file
    """
    log.info(f"Generating receipt: {filename}")
    
    _ensure_output_directory(output_dir)
    
    pdf = WorkmeratePDF(logo_path=logo_path)
    pdf.add_page()
    
    # Receipt header
    pdf.set_text_color(*BODY_TEXT_COLOR)
    pdf.set_font("Arial", 'B', 16)
    pdf.cell(0, 10, "OFFICIAL SALES RECEIPT", 0, 1, 'C')
    
    # Receipt info box
    receipt_no = _generate_receipt_number()
    current_date = datetime.now().strftime("%d %B %Y")
    current_time = datetime.now().strftime("%I:%M %p")
    
    pdf.ln(5)
    pdf.set_font("Arial", '', 10)
    pdf.set_fill_color(245, 245, 245)
    pdf.cell(95, 8, f"Receipt No: {receipt_no}", 1, 0, 'L', True)
    pdf.cell(95, 8, f"Date: {current_date} | Time: {current_time}", 1, 1, 'R', True)
    pdf.ln(10)
    
    # Extract sale data
    product = sale_data.get('product', 'Item')
    quantity = sale_data.get('quantity', 1)
    total_price = sale_data.get('total_price', 0)
    unit_price = sale_data.get('unit_price', total_price / quantity if quantity > 0 else 0)
    
    # Calculate tax breakdown
    subtotal = total_price / (1 + VAT_RATE)  # Remove VAT to get subtotal
    vat_amount = total_price - subtotal
    
    # Table header
    pdf.set_font("Arial", 'B', 11)
    pdf.set_fill_color(*TABLE_HEADER_BG)
    pdf.set_text_color(*TABLE_HEADER_TEXT)
    pdf.cell(70, 10, "Description", 1, 0, 'C', True)
    pdf.cell(25, 10, "Qty", 1, 0, 'C', True)
    pdf.cell(45, 10, "Unit Price", 1, 0, 'C', True)
    pdf.cell(50, 10, "Amount", 1, 1, 'C', True)
    
    # Table data
    pdf.set_font("Arial", '', 10)
    pdf.set_text_color(*BODY_TEXT_COLOR)
    pdf.set_fill_color(*TABLE_ALT_ROW)
    pdf.cell(70, 10, _sanitize_text(str(product)), 1, 0, 'L', True)
    pdf.cell(25, 10, str(quantity), 1, 0, 'C', True)
    pdf.cell(45, 10, f"N{unit_price:,.2f}", 1, 0, 'R', True)
    pdf.cell(50, 10, f"N{subtotal:,.2f}", 1, 1, 'R', True)
    
    # Totals section
    pdf.ln(5)
    pdf.set_font("Arial", '', 10)
    
    # Subtotal
    pdf.cell(140, 8, "Subtotal:", 0, 0, 'R')
    pdf.cell(50, 8, f"N{subtotal:,.2f}", 0, 1, 'R')
    
    # VAT
    pdf.set_font("Arial", 'I', 10)
    pdf.cell(140, 8, f"VAT ({VAT_RATE*100:.1f}%):", 0, 0, 'R')
    pdf.cell(50, 8, f"N{vat_amount:,.2f}", 0, 1, 'R')
    
    # Grand Total
    pdf.set_font("Arial", 'B', 12)
    pdf.set_text_color(*ACCENT_COLOR)
    pdf.cell(140, 10, "GRAND TOTAL:", 0, 0, 'R')
    pdf.cell(50, 10, f"N{total_price:,.2f}", 0, 1, 'R')
    
    # Divider line
    pdf.set_draw_color(*ACCENT_COLOR)
    pdf.line(10, pdf.get_y() + 5, 200, pdf.get_y() + 5)
    pdf.ln(15)
    
    # Thank you note
    pdf.set_text_color(*BODY_TEXT_COLOR)
    pdf.set_font("Arial", 'I', 10)
    pdf.multi_cell(0, 6, 
        "Thank you for your business!\n"
        "This receipt is generated via the Workmerate ERP Suite - "
        "a fully compliant digital business automation platform."
    )
    
    # Tax compliance note
    pdf.ln(5)
    pdf.set_font("Arial", '', 8)
    pdf.set_text_color(*FOOTER_TEXT_COLOR)
    pdf.multi_cell(0, 5,
        "This document is digitally generated and valid for tax purposes under Nigerian Tax Law (NTAA 2025). "
        "VAT is calculated at 7.5% as mandated by the Federal Inland Revenue Service (FIRS)."
    )
    
    # Save PDF
    output_path = os.path.join(output_dir, filename)
    pdf.output(output_path)
    
    absolute_path = os.path.abspath(output_path)
    log.info(f"Receipt generated: {absolute_path}")
    
    return absolute_path


def generate_report(
    content: str,
    filename: str = "report.pdf",
    output_dir: str = DEFAULT_RECEIPTS_DIR,
    logo_path: Optional[str] = None
) -> str:
    """
    Generate a professional report PDF from text content.
    
    Supports basic markdown-style formatting:
    - Lines starting with '#' are rendered as headers
    - Empty lines are preserved as spacing
    
    Args:
        content: Text content to include in the report
        filename: Output filename for the PDF
        output_dir: Directory to save the PDF
        logo_path: Optional path to company logo
        
    Returns:
        Absolute path to the generated PDF file
    """
    log.info(f"Generating report: {filename}")
    
    _ensure_output_directory(output_dir)
    
    pdf = WorkmeratePDF(logo_path=logo_path)
    pdf.add_page()
    pdf.set_text_color(*BODY_TEXT_COLOR)
    pdf.set_font("Arial", size=11)
    
    # Page width minus margins (210mm page - 10mm left - 10mm right = 190mm)
    effective_width = 190
    
    # Process content line by line
    for line in content.split('\n'):
        try:
            safe_line = _sanitize_text(line)
            
            # Skip extremely long lines without spaces (they can't wrap)
            if len(safe_line) > 500:
                safe_line = safe_line[:500] + "..."
            
            if line.startswith("#"):
                # Header styling
                pdf.set_font("Arial", 'B', 14)
                pdf.set_text_color(*ACCENT_COLOR)
                pdf.ln(5)
                pdf.multi_cell(effective_width, 10, txt=safe_line.lstrip("# ").upper(), align='L')
                pdf.set_font("Arial", size=11)
                pdf.set_text_color(*BODY_TEXT_COLOR)
            elif line.strip() == "":
                # Preserve empty lines
                pdf.ln(4)
            else:
                # Regular paragraph - use explicit width
                pdf.multi_cell(effective_width, 8, txt=safe_line, align='L')
        except Exception as e:
            log.warning(f"Error rendering line: {e}")
            pdf.ln(8)  # Skip problematic line

    
    # Save PDF
    output_path = os.path.join(output_dir, filename)
    pdf.output(output_path)
    
    absolute_path = os.path.abspath(output_path)
    log.info(f"Report generated: {absolute_path}")
    
    return absolute_path


if __name__ == "__main__":
    # Test PDF generation
    test_sale = {
        "product": "Laptop",
        "quantity": 2,
        "total_price": 300000.0
    }
    
    receipt_path = generate_receipt(test_sale, "test_receipt.pdf")
    print(f"Test receipt created: {receipt_path}")
    
    test_content = """# Test Report
    
This is a test report generated by the Workmerate ERP Suite.

## Key Highlights
- Professional formatting
- Automatic header/footer
- Clean typography

Thank you for using Workmerate!
"""
    
    report_path = generate_report(test_content, "test_report.pdf")
    print(f"Test report created: {report_path}")
