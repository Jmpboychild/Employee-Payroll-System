from typing import Dict, List, Tuple
from src.models.entities import AllowancePackage, DeductionPackage, PayslipRecord, Employee
from src.services.database import DatabaseManager


class TaxAndStatutoryCalculator:
    """Configurable tax and statutory deduction engine (Section C & D)."""

    def __init__(self, db: DatabaseManager):
        self.db = db

    def get_tax_brackets(self) -> List[Dict]:
        with self.db.get_connection() as conn:
            rows = conn.execute("SELECT * FROM tax_brackets ORDER BY band_order ASC").fetchall()
            return [dict(r) for r in rows]

    def get_statutory_settings(self) -> Dict[str, float]:
        with self.db.get_connection() as conn:
            rows = conn.execute("SELECT setting_key, setting_value FROM statutory_settings").fetchall()
            return {r["setting_key"]: float(r["setting_value"]) for r in rows}

    def calculate_pension(self, basic_salary: float, settings: Dict[str, float]) -> Tuple[float, float]:
        emp_rate = settings.get("pension_employee_rate", 6.0) / 100.0
        empr_rate = settings.get("pension_employer_rate", 6.0) / 100.0
        cap = settings.get("pension_cap", 0.0)

        emp_pension = basic_salary * emp_rate
        empr_pension = basic_salary * empr_rate

        if cap > 0:
            emp_pension = min(emp_pension, cap)
            empr_pension = min(empr_pension, cap)

        return round(emp_pension, 2), round(empr_pension, 2)

    def calculate_social_security(self, gross_salary: float, settings: Dict[str, float]) -> Tuple[float, float]:
        emp_rate = settings.get("social_security_rate", 2.75) / 100.0
        empr_rate = settings.get("social_security_employer_rate", 1.5) / 100.0
        return round(gross_salary * emp_rate, 2), round(gross_salary * empr_rate, 2)

    def calculate_income_tax(self, taxable_pay: float, brackets: List[Dict], personal_relief: float) -> float:
        if taxable_pay <= 0:
            return 0.0

        gross_tax = 0.0
        for b in brackets:
            lower = float(b["lower_limit"])
            upper = float(b["upper_limit"]) if b["upper_limit"] is not None else float("inf")
            rate = float(b["rate_percent"]) / 100.0

            if taxable_pay > lower:
                taxable_in_band = min(taxable_pay, upper) - lower
                gross_tax += taxable_in_band * rate

        net_tax = max(0.0, gross_tax - personal_relief)
        return round(net_tax, 2)

    def compute_payslip(
        self,
        employee: Employee,
        pay_month: str,
        allowances: AllowancePackage,
        manual_deductions: DeductionPackage,
        override_statutory: bool = False,
        adjustment_notes: str = "",
    ) -> PayslipRecord:
        settings = self.get_statutory_settings()
        brackets = self.get_tax_brackets()

        basic = round(float(employee.basic_salary), 2)
        total_allow = allowances.total_allowances
        gross = round(basic + total_allow, 2)

        emp_pension, empr_pension = self.calculate_pension(basic, settings)
        emp_ss, empr_ss = self.calculate_social_security(gross, settings)

        if override_statutory:
            emp_pension = round(manual_deductions.pension, 2)
            emp_ss = round(manual_deductions.social_security, 2)
            income_tax = round(manual_deductions.income_tax, 2)
        else:
            taxable_pay = max(0.0, gross - emp_pension - emp_ss)
            relief = settings.get("personal_tax_relief", 2400.0)
            income_tax = self.calculate_income_tax(taxable_pay, brackets, relief)

        final_deductions = DeductionPackage(
            income_tax=income_tax,
            pension=emp_pension,
            social_security=emp_ss,
            loan_deduction=round(manual_deductions.loan_deduction, 2),
            salary_advance=round(manual_deductions.salary_advance, 2),
            absenteeism=round(manual_deductions.absenteeism, 2),
            other_deductions=round(manual_deductions.other_deductions, 2),
        )

        total_ded = final_deductions.total_deductions
        net_salary = round(gross - total_ded, 2)
        total_empr_contrib = round(empr_pension + empr_ss, 2)

        return PayslipRecord(
            emp_id=employee.emp_id,
            emp_code=employee.emp_code,
            full_name=employee.full_name,
            department=employee.department,
            job_title=employee.job_title,
            bank_name=employee.bank_name,
            bank_account=employee.bank_account,
            pay_month=pay_month,
            basic_salary=basic,
            allowances=allowances,
            deductions=final_deductions,
            gross_salary=gross,
            total_allowances=total_allow,
            total_deductions=total_ded,
            net_salary=net_salary,
            employer_pension=empr_pension,
            employer_social_security=empr_ss,
            total_employer_contribution=total_empr_contrib,
            status="Pending Approval",
            adjustment_notes=adjustment_notes,
        )
