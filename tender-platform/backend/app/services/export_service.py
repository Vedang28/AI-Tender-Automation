"""Export Service — Word (.docx), Excel (.xlsx), and PDF document generation.
Populates ADQ's Word templates with extracted field data, generates
styled Excel summaries, and renders PDF reviews via WeasyPrint.

Sprint 5 — Phase 2
"""
import io
import os
from datetime import datetime
from typing import Dict, List, Optional

import openpyxl
from docx import Document
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from jinja2 import Environment, FileSystemLoader
from weasyprint import HTML

import structlog

log = structlog.get_logger()

# Resolve template directory relative to the project root
_TEMPLATE_DIR = os.path.join(
    os.path.dirname(__file__), "..", "..", "..", "templates"
)
TEMPLATE_DIR = os.path.normpath(_TEMPLATE_DIR)


class ExportService:
    """Generates Word and Excel exports from verified tender fields."""

    # ── Word Document Generation ───────────────────────────────────────

    def generate_technical_review(
        self,
        tender_id: str,
        fields: Dict[str, str],
        reviewer_name: str,
        manager_name: str,
        version: int = 1,
    ) -> bytes:
        """
        Load templates/technical_review.docx, replace all {{placeholder}}
        tokens with actual field values, and return the document as bytes.
        """
        template_path = os.path.join(TEMPLATE_DIR, "technical_review.docx")
        doc = Document(template_path)

        replacements = {
            "{{nit_number}}": fields.get("nit_number", "N/A"),
            "{{issuing_authority}}": fields.get("issuing_authority", "N/A"),
            "{{work_description}}": fields.get("work_description", "N/A"),
            "{{location_of_work}}": fields.get("location_of_work", "N/A"),
            "{{estimated_cost}}": fields.get("estimated_cost", "N/A"),
            "{{completion_period}}": fields.get("completion_period", "N/A"),
            "{{scope_of_work}}": fields.get("scope_of_work", "N/A"),
            "{{technical_eligibility}}": fields.get("technical_eligibility", "N/A"),
            "{{experience_required}}": fields.get("experience_required", "N/A"),
            "{{turnover_requirement}}": fields.get("turnover_requirement", "N/A"),
            "{{defect_liability_period}}": fields.get("defect_liability_period", "N/A"),
            "{{special_conditions}}": fields.get("special_conditions", "N/A"),
            "{{key_dates}}": fields.get("key_dates", "N/A"),
            "{{reviewer_name}}": reviewer_name,
            "{{manager_name}}": manager_name,
            "{{version_number}}": str(version),
            "{{date_generated}}": datetime.now().strftime("%d %B %Y"),
        }

        self._replace_in_document(doc, replacements)

        buffer = io.BytesIO()
        doc.save(buffer)
        log.info(
            "Technical review generated",
            tender_id=tender_id,
            version=version,
        )
        return buffer.getvalue()

    def generate_commercial_review(
        self,
        tender_id: str,
        fields: Dict[str, str],
        reviewer_name: str,
        manager_name: str,
        version: int = 1,
    ) -> bytes:
        """
        Load templates/commercial_review.docx and populate with
        commercial / financial extracted fields.
        """
        template_path = os.path.join(TEMPLATE_DIR, "commercial_review.docx")
        doc = Document(template_path)

        replacements = {
            "{{nit_number}}": fields.get("nit_number", "N/A"),
            "{{issuing_authority}}": fields.get("issuing_authority", "N/A"),
            "{{estimated_cost}}": fields.get("estimated_cost", "N/A"),
            "{{emd_amount}}": fields.get("emd_amount", "N/A"),
            "{{performance_security}}": fields.get("performance_security", "N/A"),
            "{{mobilisation_advance}}": fields.get("mobilisation_advance", "N/A"),
            "{{retention_money}}": fields.get("retention_money", "N/A"),
            "{{payment_terms}}": fields.get("payment_terms", "N/A"),
            "{{price_escalation}}": fields.get("price_escalation", "N/A"),
            "{{liquidated_damages}}": fields.get("liquidated_damages", "N/A"),
            "{{arbitration_clause}}": fields.get("arbitration_clause", "N/A"),
            "{{gst_applicability}}": fields.get("gst_applicability", "N/A"),
            "{{income_tax_tds}}": fields.get("income_tax_tds", "N/A"),
            "{{bid_validity}}": fields.get("bid_validity", "N/A"),
            "{{key_dates}}": fields.get("key_dates", "N/A"),
            "{{tender_fee}}": fields.get("tender_fee", "N/A"),
            "{{defect_liability_period}}": fields.get("defect_liability_period", "N/A"),
            "{{reviewer_name}}": reviewer_name,
            "{{manager_name}}": manager_name,
            "{{version_number}}": str(version),
            "{{date_generated}}": datetime.now().strftime("%d %B %Y"),
        }

        self._replace_in_document(doc, replacements)

        buffer = io.BytesIO()
        doc.save(buffer)
        log.info(
            "Commercial review generated",
            tender_id=tender_id,
            version=version,
        )
        return buffer.getvalue()

    # ── Excel Export ───────────────────────────────────────────────────

    def generate_excel_export(
        self,
        tender_id: str,
        fields: List[dict],
        tender_meta: dict,
    ) -> bytes:
        """
        Generate .xlsx with two sheets:
          Sheet 1: Field Extractions — all fields with AI value, human value,
                   confidence, source, and status.
          Sheet 2: Tender Summary — key commercial fields in a clean
                   2-column layout.
        """
        wb = openpyxl.Workbook()

        # ── Colour palette ────────────────────────────────────────────
        NAVY = "0F2347"
        GREEN = "D1FAE5"
        AMBER = "FEF3C7"
        GRAY = "F3F4F6"

        thin_border = Border(
            left=Side(style="thin", color="D1D5DB"),
            right=Side(style="thin", color="D1D5DB"),
            top=Side(style="thin", color="D1D5DB"),
            bottom=Side(style="thin", color="D1D5DB"),
        )

        # ── Sheet 1: Field Extractions ────────────────────────────────
        ws1 = wb.active
        ws1.title = "Field Extractions"

        headers = [
            "Field Key",
            "Field Label",
            "AI Extracted Value",
            "Human Corrected Value",
            "Confidence %",
            "Status",
            "Source Page",
            "Source Text",
        ]

        for col, header in enumerate(headers, 1):
            cell = ws1.cell(row=1, column=col, value=header)
            cell.font = Font(bold=True, color="FFFFFF", name="Arial", size=10)
            cell.fill = PatternFill("solid", fgColor=NAVY)
            cell.alignment = Alignment(horizontal="center", wrap_text=True)
            cell.border = thin_border

        for row_idx, field in enumerate(fields, 2):
            confidence = field.get("confidence_score", 0) or 0
            field_status = field.get("status", "")

            # Row colour coding
            row_fill = GRAY if row_idx % 2 == 0 else "FFFFFF"
            if confidence < 70:
                row_fill = AMBER
            if field_status == "NOT_FOUND":
                row_fill = "F9FAFB"
            if field_status == "VERIFIED":
                row_fill = GREEN

            values = [
                field.get("field_key", ""),
                field.get("field_label", ""),
                field.get("ai_value", ""),
                field.get("human_value", "") or "",
                confidence,
                field_status,
                field.get("source_page", ""),
                field.get("source_text", ""),
            ]
            for col, value in enumerate(values, 1):
                cell = ws1.cell(row=row_idx, column=col, value=value)
                cell.fill = PatternFill("solid", fgColor=row_fill)
                cell.font = Font(name="Arial", size=10)
                cell.alignment = Alignment(wrap_text=True, vertical="top")
                cell.border = thin_border

        # Column widths
        ws1.column_dimensions["A"].width = 22
        ws1.column_dimensions["B"].width = 28
        ws1.column_dimensions["C"].width = 40
        ws1.column_dimensions["D"].width = 40
        ws1.column_dimensions["E"].width = 14
        ws1.column_dimensions["F"].width = 16
        ws1.column_dimensions["G"].width = 12
        ws1.column_dimensions["H"].width = 50
        ws1.freeze_panes = "A2"

        # ── Sheet 2: Tender Summary ───────────────────────────────────
        ws2 = wb.create_sheet("Tender Summary")
        summary_fields = [
            ("NIT Number", tender_meta.get("nit_number", "")),
            ("Title", tender_meta.get("title", "")),
            ("Client", tender_meta.get("client_name", "")),
            ("Estimated Cost", tender_meta.get("estimated_cost", "")),
            ("EMD Amount", tender_meta.get("emd_amount", "")),
            ("Performance Security", tender_meta.get("performance_security", "")),
            ("Completion Period", tender_meta.get("completion_period", "")),
            ("Bid Validity", tender_meta.get("bid_validity", "")),
            ("Key Dates", tender_meta.get("key_dates", "")),
            ("Tender Fee", tender_meta.get("tender_fee", "")),
        ]
        for row_idx, (label, value) in enumerate(summary_fields, 1):
            lc = ws2.cell(row=row_idx, column=1, value=label)
            vc = ws2.cell(row=row_idx, column=2, value=value)
            lc.font = Font(bold=True, name="Arial", size=11, color="FFFFFF")
            lc.fill = PatternFill("solid", fgColor=NAVY)
            lc.border = thin_border
            vc.font = Font(name="Arial", size=11)
            vc.fill = PatternFill(
                "solid", fgColor=GRAY if row_idx % 2 == 0 else "FFFFFF"
            )
            vc.border = thin_border
            lc.alignment = Alignment(wrap_text=True)
            vc.alignment = Alignment(wrap_text=True)

        ws2.column_dimensions["A"].width = 28
        ws2.column_dimensions["B"].width = 60

        buffer = io.BytesIO()
        wb.save(buffer)
        log.info("Excel export generated", tender_id=tender_id)
        return buffer.getvalue()

    # ── PDF Export via WeasyPrint ──────────────────────────────────────

    def generate_pdf_technical(
        self,
        tender_id: str,
        fields: Dict[str, str],
        reviewer_name: str,
        manager_name: str,
        version: int = 1,
    ) -> bytes:
        """Render the Technical Review as a professional PDF."""
        sections = [
            {
                "title": "1. Tender Overview",
                "rows": [
                    {"label": "NIT Number", "value": fields.get("nit_number", "N/A")},
                    {"label": "Issuing Authority", "value": fields.get("issuing_authority", "N/A")},
                    {"label": "Work Description", "value": fields.get("work_description", "N/A")},
                    {"label": "Location of Work", "value": fields.get("location_of_work", "N/A")},
                    {"label": "Estimated Cost", "value": fields.get("estimated_cost", "N/A")},
                    {"label": "Completion Period", "value": fields.get("completion_period", "N/A")},
                ],
            },
            {
                "title": "2. Scope of Work",
                "rows": [
                    {"label": "Scope of Work", "value": fields.get("scope_of_work", "N/A")},
                    {"label": "Work Description", "value": fields.get("work_description", "N/A")},
                ],
            },
            {
                "title": "3. Technical Eligibility Criteria",
                "rows": [
                    {"label": "Technical Eligibility", "value": fields.get("technical_eligibility", "N/A")},
                    {"label": "Experience Required", "value": fields.get("experience_required", "N/A")},
                    {"label": "Turnover Requirement", "value": fields.get("turnover_requirement", "N/A")},
                ],
            },
            {
                "title": "4. Project Timeline & Duration",
                "rows": [
                    {"label": "Completion Period", "value": fields.get("completion_period", "N/A")},
                    {"label": "Defect Liability Period", "value": fields.get("defect_liability_period", "N/A")},
                    {"label": "Key Dates", "value": fields.get("key_dates", "N/A")},
                ],
            },
            {
                "title": "5. Special Conditions & Deviations",
                "rows": [
                    {"label": "Special Conditions", "value": fields.get("special_conditions", "N/A")},
                ],
            },
        ]
        return self._render_pdf(
            doc_type="Technical",
            fields=fields,
            sections=sections,
            reviewer_name=reviewer_name,
            manager_name=manager_name,
            version=version,
            tender_id=tender_id,
        )

    def generate_pdf_commercial(
        self,
        tender_id: str,
        fields: Dict[str, str],
        reviewer_name: str,
        manager_name: str,
        version: int = 1,
    ) -> bytes:
        """Render the Commercial Review as a professional PDF."""
        sections = [
            {
                "title": "1. Tender Overview",
                "rows": [
                    {"label": "NIT Number", "value": fields.get("nit_number", "N/A")},
                    {"label": "Issuing Authority", "value": fields.get("issuing_authority", "N/A")},
                    {"label": "Estimated Cost", "value": fields.get("estimated_cost", "N/A")},
                    {"label": "Tender Fee", "value": fields.get("tender_fee", "N/A")},
                    {"label": "Bid Validity", "value": fields.get("bid_validity", "N/A")},
                ],
            },
            {
                "title": "2. Financial Requirements",
                "rows": [
                    {"label": "Estimated Cost", "value": fields.get("estimated_cost", "N/A")},
                    {"label": "EMD Amount", "value": fields.get("emd_amount", "N/A")},
                    {"label": "Performance Security", "value": fields.get("performance_security", "N/A")},
                    {"label": "Mobilisation Advance", "value": fields.get("mobilisation_advance", "N/A")},
                    {"label": "Retention Money", "value": fields.get("retention_money", "N/A")},
                    {"label": "Tender Fee", "value": fields.get("tender_fee", "N/A")},
                ],
            },
            {
                "title": "3. Payment Terms & Conditions",
                "rows": [
                    {"label": "Payment Terms", "value": fields.get("payment_terms", "N/A")},
                    {"label": "Price Escalation", "value": fields.get("price_escalation", "N/A")},
                ],
            },
            {
                "title": "4. Tax & Statutory Compliance",
                "rows": [
                    {"label": "GST Applicability", "value": fields.get("gst_applicability", "N/A")},
                    {"label": "Income Tax / TDS", "value": fields.get("income_tax_tds", "N/A")},
                ],
            },
            {
                "title": "5. Risk Clauses & Legal Terms",
                "rows": [
                    {"label": "Liquidated Damages", "value": fields.get("liquidated_damages", "N/A")},
                    {"label": "Arbitration Clause", "value": fields.get("arbitration_clause", "N/A")},
                    {"label": "Defect Liability Period", "value": fields.get("defect_liability_period", "N/A")},
                ],
            },
            {
                "title": "6. Key Submission Dates",
                "rows": [
                    {"label": "Bid Validity", "value": fields.get("bid_validity", "N/A")},
                    {"label": "Key Dates", "value": fields.get("key_dates", "N/A")},
                ],
            },
        ]
        return self._render_pdf(
            doc_type="Commercial",
            fields=fields,
            sections=sections,
            reviewer_name=reviewer_name,
            manager_name=manager_name,
            version=version,
            tender_id=tender_id,
        )

    def _render_pdf(
        self,
        doc_type: str,
        fields: Dict[str, str],
        sections: list,
        reviewer_name: str,
        manager_name: str,
        version: int,
        tender_id: str,
    ) -> bytes:
        """Render an HTML template to PDF via WeasyPrint."""
        pdf_template_dir = os.path.join(TEMPLATE_DIR, "pdf")
        env = Environment(loader=FileSystemLoader(pdf_template_dir))
        template = env.get_template("review_template.html")

        html_str = template.render(
            doc_type=doc_type,
            nit_number=fields.get("nit_number", "N/A"),
            issuing_authority=fields.get("issuing_authority", "N/A"),
            date_generated=datetime.now().strftime("%d %B %Y"),
            reviewer_name=reviewer_name,
            manager_name=manager_name,
            version_number=str(version),
            sections=sections,
        )

        pdf_bytes = HTML(string=html_str).write_pdf()
        log.info(
            f"{doc_type} PDF generated",
            tender_id=tender_id,
            version=version,
        )
        return pdf_bytes

    # ── Internal: placeholder replacement engine ──────────────────────

    def _replace_in_document(self, doc: Document, replacements: dict):
        """
        Replace placeholder tokens in all text across the entire document:
        body paragraphs, tables, headers, and footers.
        """
        # Body paragraphs
        for para in doc.paragraphs:
            self._replace_in_paragraph(para, replacements)

        # Tables
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    for para in cell.paragraphs:
                        self._replace_in_paragraph(para, replacements)

        # Headers & footers in every section
        for section in doc.sections:
            for para in section.header.paragraphs:
                self._replace_in_paragraph(para, replacements)
            for para in section.footer.paragraphs:
                self._replace_in_paragraph(para, replacements)

    @staticmethod
    def _replace_in_paragraph(para, replacements: dict):
        """
        Join all runs, do replacement on full text, then redistribute back.
        This handles cases where {{field}} is split across multiple runs
        by Word's internal XML representation.
        """
        if not para.runs:
            return

        full_text = "".join(run.text for run in para.runs)
        new_text = full_text

        for placeholder, value in replacements.items():
            new_text = new_text.replace(placeholder, str(value))

        if new_text != full_text:
            # Keep the formatting of the first run, clear the rest
            para.runs[0].text = new_text
            for run in para.runs[1:]:
                run.text = ""
