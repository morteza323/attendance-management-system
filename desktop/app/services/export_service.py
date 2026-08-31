"""Export attendance to Excel / HTML / PDF and batch import helpers."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

import pandas as pd


class ExportService:
    def __init__(self, output_dir: str | Path | None = None):
        self.output_dir = Path(output_dir or ".")
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def to_excel(self, records: Sequence[dict], filename: str | None = None) -> Path:
        date_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = self.output_dir / (filename or f"attendance_{date_str}.xlsx")
        rows = []
        for r in records:
            rows.append({
                "Date": r.get("session_date") or "",
                "Student ID": r.get("student_code") or "",
                "Name": r.get("student_name") or r.get("sname") or "",
                "Class": r.get("class_name") or "",
                "Status": r.get("status") or "",
                "Marked By": r.get("marked_by") or "",
                "Marked At": r.get("marked_at") or "",
            })
        pd.DataFrame(rows).to_excel(path, index=False, engine="openpyxl")
        return path

    def to_html(self, records: Sequence[dict], filename: str | None = None) -> Path:
        date_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = self.output_dir / (filename or f"attendance_{date_str}.html")
        html = [
            "<!DOCTYPE html><html><head><meta charset='utf-8'><title>Attendance Report</title>",
            "<style>body{font-family:system-ui,sans-serif;margin:2rem;background:#f8fafc}",
            "h1{color:#0f172a}table{border-collapse:collapse;width:100%;background:#fff;",
            "box-shadow:0 1px 3px rgba(0,0,0,.08);border-radius:8px;overflow:hidden}",
            "th,td{padding:10px 14px;text-align:left;border-bottom:1px solid #e2e8f0}",
            "th{background:#0ea5e9;color:#fff}tr:hover{background:#f1f5f9}</style></head><body>",
            f"<h1>Attendance Report</h1><p>Generated: {datetime.now():%Y-%m-%d %H:%M}</p>",
            "<table><tr><th>Date</th><th>ID</th><th>Name</th><th>Class</th><th>Status</th><th>By</th></tr>",
        ]
        for r in records:
            html.append(
                "<tr>"
                f"<td>{r.get('session_date') or ''}</td>"
                f"<td>{r.get('student_code') or ''}</td>"
                f"<td>{r.get('student_name') or r.get('sname') or ''}</td>"
                f"<td>{r.get('class_name') or ''}</td>"
                f"<td>{r.get('status') or ''}</td>"
                f"<td>{r.get('marked_by') or ''}</td>"
                "</tr>"
            )
        html.append("</table></body></html>")
        path.write_text("\n".join(html), encoding="utf-8")
        return path

    def to_pdf(
        self,
        records: Sequence[dict],
        filename: str | None = None,
        school_name: str = "Attendance Management System",
        logo_path: str | Path | None = None,
    ) -> Path:
        date_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = self.output_dir / (filename or f"attendance_{date_str}.pdf")
        try:
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import A4, landscape
            from reportlab.lib.units import mm
            from reportlab.platypus import (
                SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image, HRFlowable,
            )
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.enums import TA_CENTER
        except ImportError:
            return self.to_html(records, (filename or f"attendance_{date_str}.html").replace(".pdf", ".html"))

        doc = SimpleDocTemplate(
            str(path),
            pagesize=landscape(A4),
            leftMargin=12 * mm,
            rightMargin=12 * mm,
            topMargin=12 * mm,
            bottomMargin=12 * mm,
        )
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "SchoolTitle",
            parent=styles["Title"],
            fontSize=18,
            textColor=colors.HexColor("#0f172a"),
            alignment=TA_CENTER,
            spaceAfter=4,
        )
        sub_style = ParagraphStyle(
            "Sub",
            parent=styles["Normal"],
            fontSize=10,
            textColor=colors.HexColor("#64748b"),
            alignment=TA_CENTER,
            spaceAfter=8,
        )
        story = []
        # Header with optional logo
        logo = Path(logo_path) if logo_path else None
        if logo and logo.exists():
            try:
                story.append(Image(str(logo), width=28 * mm, height=28 * mm))
            except Exception:
                pass
        story.append(Paragraph(school_name, title_style))
        story.append(Paragraph(
            f"Official Attendance Report · Generated {datetime.now():%Y-%m-%d %H:%M}",
            sub_style,
        ))
        story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor("#0ea5e9"), spaceAfter=10))

        # Summary line
        present = sum(1 for r in records if (r.get("status") or "") == "Present")
        absent = sum(1 for r in records if (r.get("status") or "") == "Absent")
        late = sum(1 for r in records if (r.get("status") or "") == "Late")
        story.append(Paragraph(
            f"Total: {len(records)} &nbsp;&nbsp; Present: {present} &nbsp;&nbsp; "
            f"Absent: {absent} &nbsp;&nbsp; Late: {late}",
            sub_style,
        ))
        story.append(Spacer(1, 8))

        data = [["Date", "Student ID", "Name", "Class", "Status", "By"]]
        for r in records:
            data.append([
                str(r.get("session_date") or ""),
                str(r.get("student_code") or ""),
                str(r.get("student_name") or r.get("sname") or ""),
                str(r.get("class_name") or ""),
                str(r.get("status") or ""),
                str(r.get("marked_by") or ""),
            ])
        table = Table(data, repeatRows=1, colWidths=[70, 80, 140, 120, 60, 80])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0ea5e9")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#cbd5e1")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(table)
        story.append(Spacer(1, 16))
        story.append(Paragraph(
            "This document was generated by Attendance Management System · Portable local report",
            sub_style,
        ))
        doc.build(story)
        return path

    def export(self, records: List[dict], fmt: str = "Excel", **kwargs) -> Path:
        f = fmt.lower()
        if f in ("excel", "xlsx"):
            return self.to_excel(records)
        if f in ("pdf",):
            return self.to_pdf(records, **kwargs)
        return self.to_html(records)

    @staticmethod
    def parse_batch_excel(path: str | Path) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """
        Standard Excel template:
          Sheet 'Classes': name | code | description | department
          Sheet 'Students': student_id | name | class_name  (or class_code)
        If only one sheet: treat as Students (student_id, name, class_name).
        Returns (classes, students).
        """
        path = Path(path)
        xl = pd.ExcelFile(path, engine="openpyxl")
        classes: List[Dict[str, Any]] = []
        students: List[Dict[str, Any]] = []

        sheet_names = {s.lower(): s for s in xl.sheet_names}

        if "classes" in sheet_names:
            df = pd.read_excel(xl, sheet_name=sheet_names["classes"])
            df.columns = [str(c).strip().lower() for c in df.columns]
            for _, row in df.iterrows():
                name = str(row.get("name") or row.get("class_name") or "").strip()
                if not name or name == "nan":
                    continue
                classes.append({
                    "name": name,
                    "code": str(row.get("code") or "").strip().replace("nan", ""),
                    "description": str(row.get("description") or "").strip().replace("nan", ""),
                    "department": str(row.get("department") or "").strip().replace("nan", ""),
                })

        stu_sheet = sheet_names.get("students") or xl.sheet_names[0]
        df = pd.read_excel(xl, sheet_name=stu_sheet)
        df.columns = [str(c).strip().lower() for c in df.columns]
        for _, row in df.iterrows():
            name = str(row.get("name") or row.get("student_name") or "").strip()
            if not name or name == "nan":
                continue
            students.append({
                "student_id": str(row.get("student_id") or row.get("id") or "").strip().replace("nan", ""),
                "name": name,
                "class_name": str(row.get("class_name") or row.get("class") or "").strip().replace("nan", ""),
                "class_code": str(row.get("class_code") or "").strip().replace("nan", ""),
            })
        return classes, students
