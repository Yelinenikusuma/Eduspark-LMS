import io
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill


def build_report_excel(*, title: str, headers: list[str], rows: list[list]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = title[:31] or "Report"

    ws.append([f"EduSpark — {title}"])
    ws.cell(row=1, column=1).font = Font(size=14, bold=True, color="123B78")
    ws.append([])

    ws.append(headers)
    header_fill = PatternFill(start_color="123B78", end_color="123B78", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    for idx in range(1, len(headers) + 1):
        cell = ws.cell(row=3, column=idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="left", vertical="center")

    for row in rows:
        ws.append(["" if v is None else v for v in row])

    for col in ws.columns:
        max_len = 12
        col_letter = col[0].column_letter
        for cell in col:
            try:
                max_len = max(max_len, min(48, len(str(cell.value or "")) + 2))
            except Exception:
                pass
        ws.column_dimensions[col_letter].width = max_len

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
