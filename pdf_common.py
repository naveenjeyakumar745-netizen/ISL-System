"""
Common utilities, styles, and custom canvas for 22CSPC601 PDF generation.
"""

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (
    Paragraph, Spacer, Table, TableStyle, PageBreak, HRFlowable, KeepTogether
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY, TA_RIGHT
from reportlab.pdfgen import canvas

class NumberedCanvas(canvas.Canvas):
    """
    Two-pass canvas to dynamically compute and print total page count
    with professional headers and footers.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_header_footer(num_pages)
            super().showPage()
        super().save()

    def draw_header_footer(self, page_count):
        if self._pageNumber > 1:  # Skip cover page
            self.saveState()
            self.setFont("Helvetica", 8)
            self.setFillColor(colors.HexColor('#546e7a'))
            
            # Running header
            header_text = getattr(self, '_custom_header', "22CSPC601 – AI & ML | EXAM PREPARATION ANSWER BANK")
            self.drawString(54, 805, header_text)
            self.setStrokeColor(colors.HexColor('#b0bec5'))
            self.setLineWidth(0.5)
            self.line(54, 798, 540, 798)
            
            # Running footer
            self.line(54, 45, 540, 45)
            self.drawString(54, 32, "P.A. College of Engg & Tech | Regulation 2022 | Anna University")
            self.drawRightString(540, 32, f"Page {self._pageNumber} of {page_count}")
            self.restoreState()


def get_common_styles():
    base = getSampleStyleSheet()
    styles = {}

    styles['cover_title'] = ParagraphStyle(
        'cover_title', fontSize=22, leading=28, alignment=TA_CENTER,
        fontName='Helvetica-Bold', textColor=colors.HexColor('#1a237e'),
        spaceAfter=10
    )
    styles['cover_sub'] = ParagraphStyle(
        'cover_sub', fontSize=13, leading=18, alignment=TA_CENTER,
        fontName='Helvetica', textColor=colors.HexColor('#37474f'),
        spaceAfter=6
    )
    styles['cover_badge'] = ParagraphStyle(
        'cover_badge', fontSize=14, leading=20, alignment=TA_CENTER,
        fontName='Helvetica-Bold', textColor=colors.HexColor('#bf360c'),
        spaceAfter=8
    )
    styles['cover_meta'] = ParagraphStyle(
        'cover_meta', fontSize=10, leading=15, alignment=TA_CENTER,
        fontName='Helvetica', textColor=colors.HexColor('#546e7a'),
        spaceAfter=4
    )
    styles['toc_title'] = ParagraphStyle(
        'toc_title', fontSize=15, leading=20, alignment=TA_CENTER,
        fontName='Helvetica-Bold', textColor=colors.HexColor('#1a237e'),
        spaceAfter=12
    )
    styles['toc_item'] = ParagraphStyle(
        'toc_item', fontSize=10, leading=16, alignment=TA_LEFT,
        fontName='Helvetica', textColor=colors.HexColor('#263238'),
        leftIndent=15, spaceAfter=2
    )
    styles['unit_banner'] = ParagraphStyle(
        'unit_banner', fontSize=13, leading=18, alignment=TA_LEFT,
        fontName='Helvetica-Bold', textColor=colors.white,
        spaceBefore=12, spaceAfter=8,
        leftIndent=8, rightIndent=8,
        backColor=colors.HexColor('#1a237e'),
        borderPad=6
    )
    styles['q_title'] = ParagraphStyle(
        'q_title', fontSize=11, leading=16, alignment=TA_LEFT,
        fontName='Helvetica-Bold', textColor=colors.HexColor('#bf360c'),
        spaceBefore=10, spaceAfter=4
    )
    styles['pyq_tag'] = ParagraphStyle(
        'pyq_tag', fontSize=8.5, leading=12, alignment=TA_LEFT,
        fontName='Helvetica-Bold', textColor=colors.HexColor('#6a1b9a'),
        spaceBefore=1, spaceAfter=4,
        backColor=colors.HexColor('#f3e5f5'),
        borderPad=3
    )
    styles['sec_head'] = ParagraphStyle(
        'sec_head', fontSize=10.5, leading=14, alignment=TA_LEFT,
        fontName='Helvetica-Bold', textColor=colors.HexColor('#0d47a1'),
        spaceBefore=7, spaceAfter=3
    )
    styles['body'] = ParagraphStyle(
        'body', fontSize=9, leading=13.5, alignment=TA_JUSTIFY,
        fontName='Helvetica', textColor=colors.HexColor('#212121'),
        spaceBefore=2, spaceAfter=4
    )
    styles['bullet'] = ParagraphStyle(
        'bullet', fontSize=9, leading=13.5, alignment=TA_LEFT,
        fontName='Helvetica', textColor=colors.HexColor('#212121'),
        leftIndent=14, spaceBefore=1, spaceAfter=2
    )
    styles['formula_box'] = ParagraphStyle(
        'formula_box', fontSize=9, leading=13, alignment=TA_LEFT,
        fontName='Helvetica-Bold', textColor=colors.HexColor('#1b5e20'),
        leftIndent=14, rightIndent=14, spaceBefore=4, spaceAfter=4,
        backColor=colors.HexColor('#f1f8e9'),
        borderPad=5
    )
    styles['code_box'] = ParagraphStyle(
        'code_box', fontSize=8, leading=11, alignment=TA_LEFT,
        fontName='Courier', textColor=colors.HexColor('#263238'),
        leftIndent=10, rightIndent=10, spaceBefore=4, spaceAfter=4,
        backColor=colors.HexColor('#eceff1'),
        borderPad=5
    )
    styles['diagram_box'] = ParagraphStyle(
        'diagram_box', fontSize=7.5, leading=10.5, alignment=TA_LEFT,
        fontName='Courier', textColor=colors.HexColor('#1a237e'),
        leftIndent=12, rightIndent=12, spaceBefore=4, spaceAfter=4,
        backColor=colors.HexColor('#e8eaf6'),
        borderPad=6
    )
    styles['table_head'] = ParagraphStyle(
        'table_head', fontSize=8.5, leading=11, alignment=TA_CENTER,
        fontName='Helvetica-Bold', textColor=colors.white
    )
    styles['table_cell'] = ParagraphStyle(
        'table_cell', fontSize=8, leading=11, alignment=TA_LEFT,
        fontName='Helvetica', textColor=colors.HexColor('#263238')
    )
    styles['table_cell_bold'] = ParagraphStyle(
        'table_cell_bold', fontSize=8, leading=11, alignment=TA_LEFT,
        fontName='Helvetica-Bold', textColor=colors.HexColor('#1a237e')
    )
    return styles
