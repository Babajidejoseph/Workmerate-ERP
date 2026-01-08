"""
Workmerate ERP Suite - Document Generation Module

Provides PDF generation capabilities for:
- Sales receipts
- Business reports
- Consultation summaries

Uses FPDF2 library for PDF creation with professional styling.
"""

import os
from typing import Any, Dict, Optional

from fpdf import FPDF

from logger import get_logger

# Module logger
log = get_logger("document_gen")

# Constants
DEFAULT_RECEIPTS_DIR = "receipts"
COMPANY_NAME = "WORKMERATE ERP SUITE"
COMPANY_TAGLINE = "Elite Compliance & Business Automation"

# Color scheme (RGB)
HEADER_BG_COLOR = (30, 58, 138)  # Deep Blue
HEADER_TEXT_COLOR = (255, 255, 255)  # White
BODY_TEXT_COLOR = (40, 40, 40)  # Dark Gray
TABLE_HEADER_BG = (240, 240, 240)  # Light Gray
FOOTER_TEXT_COLOR = (128, 128, 128)  # Medium Gray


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
        self.logo_path = logo_path
    
    def header(self) -> None:
        """Render professional header with company branding."""
        # Background rectangle
        self.set_fill_color(*HEADER_BG_COLOR)
        self.rect(0, 0, 210, 40, 'F')
        
        # Logo (if available)
        if self.logo_path and os.path.exists(self.logo_path):
            try:
                self.image(self.logo_path, 10, 8, 25)
            except Exception as e:
                log.warning(f"Failed to load logo: {e}")
        
        # Company name
        self.set_text_color(*HEADER_TEXT_COLOR)
        self.set_font('Arial', 'B', 22)
        self.cell(40)  # Spacer for logo
        self.cell(0, 15, COMPANY_NAME, 0, 1, 'L')
        
        # Tagline
        self.set_font('Arial', 'I', 10)
        self.cell(40)
        self.cell(0, 5, COMPANY_TAGLINE, 0, 1, 'L')
        
        self.ln(20)
    
    def footer(self) -> None:
        """Render footer with page number."""
        self.set_y(-15)
        self.set_font('Arial', 'I', 8)
        self.set_text_color(*FOOTER_TEXT_COLOR)
        self.cell(0, 10, f'{COMPANY_NAME} - Professional Report | Page {self.page_no()}', 0, 0, 'C')


def _ensure_output_directory(directory: str) -> None:
    """
    Ensure output directory exists.
    
    Args:
        directory: Path to directory to create if needed
    """
    if not os.path.exists(directory):
        os.makedirs(directory)
        log.info(f"Created output directory: {directory}")


def _sanitize_text(text: str) -> str:
    """
    Sanitize text for PDF output.
    
    Handles encoding issues that may arise with special characters.
    
    Args:
        text: Input text to sanitize
        
    Returns:
        Sanitized text safe for PDF rendering
    """
    try:
        return text.encode('latin-1', 'replace').decode('latin-1')
    except Exception:
        return text


def generate_receipt(
    sale_data: Dict[str, Any],
    filename: str = "receipt.pdf",
    output_dir: str = DEFAULT_RECEIPTS_DIR,
    logo_path: Optional[str] = None
) -> str:
    """
    Generate a professional sales receipt PDF.
    
    Args:
        sale_data: Dictionary containing sale details:
            - product: Product name
            - quantity: Number of units sold
            - total_price: Total transaction amount
        filename: Output filename for the PDF
        output_dir: Directory to save the PDF
        logo_path: Optional path to company logo
        
    Returns:
        Absolute path to the generated PDF file
        
    Raises:
        IOError: If file cannot be written
    """
    log.info(f"Generating receipt: {filename}")
    
    _ensure_output_directory(output_dir)
    
    pdf = WorkmeratePDF(logo_path=logo_path)
    pdf.add_page()
    
    # Title
    pdf.set_text_color(*BODY_TEXT_COLOR)
    pdf.set_font("Arial", 'B', 16)
    pdf.cell(0, 10, "OFFICIAL SALES RECEIPT", 0, 1, 'C')
    pdf.ln(10)
    
    # Table header
    pdf.set_font("Arial", 'B', 12)
    pdf.set_fill_color(*TABLE_HEADER_BG)
    pdf.cell(100, 10, "Description", 1, 0, 'C', True)
    pdf.cell(40, 10, "Quantity", 1, 0, 'C', True)
    pdf.cell(50, 10, "Total", 1, 1, 'C', True)
    
    # Table data
    pdf.set_font("Arial", '', 11)
    product = sale_data.get('product', 'Item')
    quantity = sale_data.get('quantity', 1)
    total_price = sale_data.get('total_price', 0)
    
    pdf.cell(100, 10, _sanitize_text(str(product)), 1, 0, 'L')
    pdf.cell(40, 10, str(quantity), 1, 0, 'C')
    pdf.cell(50, 10, f"N{total_price:,.2f}", 1, 1, 'R')
    
    # Footer note
    pdf.ln(10)
    pdf.set_font("Arial", 'I', 10)
    pdf.multi_cell(
        0, 8,
        "This document confirms the transaction was processed through the "
        "Workmerate ERP secure compliance gateway. Digital copy issued via WhatsApp."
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
        
    Raises:
        IOError: If file cannot be written
    """
    log.info(f"Generating report: {filename}")
    
    _ensure_output_directory(output_dir)
    
    pdf = WorkmeratePDF(logo_path=logo_path)
    pdf.add_page()
    pdf.set_text_color(*BODY_TEXT_COLOR)
    pdf.set_font("Arial", size=11)
    
    # Process content line by line
    for line in content.split('\n'):
        safe_line = _sanitize_text(line)
        
        if line.startswith("#"):
            # Header styling
            pdf.set_font("Arial", 'B', 14)
            pdf.ln(5)
            pdf.multi_cell(0, 10, txt=safe_line.lstrip("# ").upper(), align='L')
            pdf.set_font("Arial", size=11)
        elif line.strip() == "":
            # Preserve empty lines
            pdf.ln(4)
        else:
            # Regular paragraph
            pdf.multi_cell(0, 8, txt=safe_line, align='L')
    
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
