import csv
import os
from datetime import datetime
from typing import List, Dict

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    HAS_REPORTLAB = True
except ImportError:
    HAS_REPORTLAB = False

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment
    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False


class ReportsAndPayslipExporter:
    """Generates formatted Payslips (PDF/TXT) and Management Reports (CSV/Excel)."""

    def __init__(self, export_dir: str = "exports"):
        self.export_dir = export_dir
        os.makedirs(self.export_dir, exist_ok=True)

    def format_payslip_text(self, rec: Dict) -> str:
        lines = [
            "=" * 68,
            "                 EMPLOYEE OFFICIAL PAYSLIP",
            "=" * 68,
            f"Pay Period     : {rec['pay_month']}           Status: {rec['status']}",
            f"Employee ID    : {rec['emp_code']}              Department: {rec['department']}",
            f"Employee Name  : {rec['full_name']}     Job Title : {rec['job_title']}",
            f"Bank Details   : {rec['bank_name']} - Acc: {rec['bank_account']}",
            "-" * 68,
            f"{'EARNINGS':<36} {'AMOUNT (KES)':>28}",
            "-" * 68,
            f"{'Basic Salary':<36} {rec['basic_salary']:>28,.2f}",
            f"{'Housing Allowance':<36} {rec['housing_allowance']:>28,.2f}",
            f"{'Transport Allowance':<36} {rec['transport_allowance']:>28,.2f}",
            f"{'Medical Allowance':<36} {rec['medical_allowance']:>28,.2f}",
            f"{'Responsibility Allowance':<36} {rec['responsibility_allowance']:>28,.2f}",
            f"{'Overtime Pay':<36} {rec['overtime_pay']:>28,.2f}",
            f"{'Bonuses':<36} {rec['bonus']:>28,.2f}",
            f"{'Other Benefits':<36} {rec['other_benefits']:>28,.2f}",
            "-" * 68,
            f"{'TOTAL ALLOWANCES':<36} {rec['total_allowances']:>28,.2f}",
            f"{'GROSS SALARY':<36} {rec['gross_salary']:>28,.2f}",
            "-" * 68,
            f"{'DEDUCTIONS':<36} {'AMOUNT (KES)':>28}",
            "-" * 68,
            f"{'Income Tax (PAYE)':<36} {rec['income_tax']:>28,.2f}",
            f"{'Pension Contribution':<36} {rec['pension_deduction']:>28,.2f}",
            f"{'Social Security / Health':<36} {rec['social_security_deduction']:>28,.2f}",
            f"{'Loan Deduction':<36} {rec['loan_deduction']:>28,.2f}",
            f"{'Salary Advance':<36} {rec['salary_advance']:>28,.2f}",
            f"{'Absenteeism Deduction':<36} {rec['absenteeism_deduction']:>28,.2f}",
            f"{'Other Authorized Deductions':<36} {rec['other_deductions']:>28,.2f}",
            "-" * 68,
            f"{'TOTAL DEDUCTIONS':<36} {rec['total_deductions']:>28,.2f}",
            "=" * 68,
            f"{'NET SALARY PAYABLE':<36} {rec['net_salary']:>28,.2f}",
            "=" * 68,
            "EMPLOYER STATUTORY CONTRIBUTIONS (Non-Deductible):",
            f"  Employer Pension : {rec['employer_pension']:,.2f} | Employer Social Security: {rec['employer_social_security']:,.2f}",
            f"  Total Employer Contribution: {rec['total_employer_contribution']:,.2f}",
            "-" * 68,
            f"Notes: {rec.get('adjustment_notes') or 'None'}",
            f"Prepared By: {rec['prepared_by']} | Approved By: {rec.get('approved_by') or 'Pending'}",
            f"Generated On: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "=" * 68,
        ]
        return "\n".join(lines)

    def export_payslip_file(self, rec: Dict) -> str:
        safe_code = rec["emp_code"].replace("/", "_")
        if HAS_REPORTLAB:
            filename = os.path.join(self.export_dir, f"Payslip_{safe_code}_{rec['pay_month']}.pdf")
            c = canvas.Canvas(filename, pagesize=A4)
            width, height = A4
            y = height - 50

            c.setFont("Helvetica-Bold", 15)
            c.drawString(50, y, "OFFICIAL EMPLOYEE PAYSLIP")
            y -= 22
            c.setFont("Helvetica", 10)
            c.drawString(50, y, f"Pay Period: {rec['pay_month']}   |   Status: {rec['status']}")
            y -= 16
            c.drawString(50, y, f"Employee: {rec['emp_code']} - {rec['full_name']} ({rec['job_title']})")
            y -= 16
            c.drawString(50, y, f"Department: {rec['department']}   |   Bank: {rec['bank_name']} ({rec['bank_account']})")
            y -= 15
            c.line(50, y, width - 50, y)
            y -= 20

            def draw_row(label, amount, bold=False):
                nonlocal y
                c.setFont("Helvetica-Bold" if bold else "Helvetica", 10)
                c.drawString(60, y, label)
                c.drawRightString(width - 60, y, f"KES {amount:,.2f}")
                y -= 16

            c.setFont("Helvetica-Bold", 11)
            c.drawString(50, y, "EARNINGS")
            y -= 18
            draw_row("Basic Salary", rec["basic_salary"])
            draw_row("Housing Allowance", rec["housing_allowance"])
            draw_row("Transport Allowance", rec["transport_allowance"])
            draw_row("Medical Allowance", rec["medical_allowance"])
            draw_row("Responsibility Allowance", rec["responsibility_allowance"])
            draw_row("Overtime Pay", rec["overtime_pay"])
            draw_row("Bonuses", rec["bonus"])
            draw_row("Other Benefits", rec["other_benefits"])
            c.line(50, y + 6, width - 50, y + 6)
            draw_row("Total Allowances", rec["total_allowances"], bold=True)
            draw_row("GROSS SALARY", rec["gross_salary"], bold=True)
            y -= 10

            c.setFont("Helvetica-Bold", 11)
            c.drawString(50, y, "DEDUCTIONS")
            y -= 18
            draw_row("Income Tax (PAYE)", rec["income_tax"])
            draw_row("Pension Contribution", rec["pension_deduction"])
            draw_row("Social Security / Health", rec["social_security_deduction"])
            draw_row("Loan Deduction", rec["loan_deduction"])
            draw_row("Salary Advance", rec["salary_advance"])
            draw_row("Absenteeism Deduction", rec["absenteeism_deduction"])
            draw_row("Other Authorized Deductions", rec["other_deductions"])
            c.line(50, y + 6, width - 50, y + 6)
            draw_row("TOTAL DEDUCTIONS", rec["total_deductions"], bold=True)
            y -= 12

            c.setFillColorRGB(0.92, 0.96, 0.93)
            c.rect(50, y - 6, width - 100, 24, fill=1, stroke=1)
            c.setFillColorRGB(0, 0, 0)
            c.setFont("Helvetica-Bold", 12)
            c.drawString(60, y + 2, "NET SALARY PAYABLE")
            c.drawRightString(width - 60, y + 2, f"KES {rec['net_salary']:,.2f}")
            y -= 30

            c.setFont("Helvetica", 9)
            c.drawString(50, y, f"Employer Contributions -> Pension: KES {rec['employer_pension']:,.2f} | Social Security: KES {rec['employer_social_security']:,.2f}")
            y -= 15
            c.drawString(50, y, f"Prepared By: {rec['prepared_by']}   |   Approved By: {rec.get('approved_by') or 'Pending'}")
            c.save()
            return filename
        else:
            filename = os.path.join(self.export_dir, f"Payslip_{safe_code}_{rec['pay_month']}.txt")
            with open(filename, "w", encoding="utf-8") as f:
                f.write(self.format_payslip_text(rec))
            return filename

    def export_report(self, report_title: str, headers: List[str], rows: List[List]) -> str:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_title = report_title.replace(" ", "_")

        if HAS_OPENPYXL:
            filename = os.path.join(self.export_dir, f"{safe_title}_{timestamp}.xlsx")
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Report"
            ws.append([report_title])
            ws["A1"].font = Font(size=14, bold=True)
            ws.append([f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"])
            ws.append([])
            ws.append(headers)

            header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
            header_font = Font(color="FFFFFF", bold=True)
            for col_idx in range(1, len(headers) + 1):
                cell = ws.cell(row=4, column=col_idx)
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center")

            for r in rows:
                ws.append(r)

            for col in ws.columns:
                max_len = max(len(str(c.value or "")) for c in col)
                ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 35)

            wb.save(filename)
            return filename
        else:
            filename = os.path.join(self.export_dir, f"{safe_title}_{timestamp}.csv")
            with open(filename, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow([report_title])
                writer.writerow(headers)
                writer.writerows(rows)
            return filename
