import os
import unittest
from src.services.database import DatabaseManager
from src.services.repository import PayrollRepository
from src.services.payroll_engine import TaxAndStatutoryCalculator
from src.services.reports_exporter import ReportsAndPayslipExporter
from src.models.entities import Employee, AllowancePackage, DeductionPackage
from src.utils.validators import validate_email, validate_phone, ValidationError


class TestPayrollSystem(unittest.TestCase):
    def setUp(self):
        self.test_db = "test_payroll.db"
        if os.path.exists(self.test_db):
            os.remove(self.test_db)
        self.db = DatabaseManager(self.test_db)
        self.repo = PayrollRepository(self.db)
        self.calc = TaxAndStatutoryCalculator(self.db)
        self.admin = self.repo.authenticate("admin", "admin123")

    def tearDown(self):
        if os.path.exists(self.test_db):
            os.remove(self.test_db)

    def test_authentication_and_roles(self):
        self.assertIsNotNone(self.admin)
        self.assertEqual(self.admin.role, "HR_ADMIN")
        self.assertTrue(self.admin.can("CONFIGURE_TAX"))

        officer = self.repo.authenticate("payroll", "payroll123")
        self.assertEqual(officer.role, "PAYROLL_OFFICER")
        self.assertFalse(officer.can("CONFIGURE_TAX"))

        bad_user = self.repo.authenticate("admin", "wrongpassword")
        self.assertIsNone(bad_user)

    def test_employee_crud_and_validation(self):
        emp = Employee(
            emp_code="EMP-999",
            full_name="Test Employee",
            gender="Female",
            dob="1994-05-10",
            phone="+254711000111",
            email="test.emp@company.co.ke",
            address="Nairobi",
            department="IT",
            job_title="Developer",
            employment_date="2025-01-01",
            employment_type="Permanent",
            basic_salary=100000.0,
            bank_name="KCB",
            bank_account="1234567890",
        )
        self.repo.add_employee(emp, self.admin)
        fetched = self.repo.get_employees(search_term="EMP-999")
        self.assertEqual(len(fetched), 1)
        self.assertEqual(fetched[0].basic_salary, 100000.0)

        with self.assertRaises(ValidationError):
            validate_email("invalid-email")
        with self.assertRaises(ValidationError):
            validate_phone("abc")

    def test_payroll_calculation_and_payslip_formatting(self):
        emp = self.repo.get_employees(search_term="EMP-001")[0]
        allow = AllowancePackage(housing=15000.0, transport=5000.0, overtime_pay=3000.0)
        ded = DeductionPackage(loan_deduction=4000.0, salary_advance=2000.0)

        payslip = self.calc.compute_payslip(emp, "2026-12", allow, ded)
        self.assertEqual(payslip.gross_salary, 168000.0)
        self.assertGreater(payslip.deductions.income_tax, 0)
        self.assertEqual(payslip.net_salary, round(payslip.gross_salary - payslip.total_deductions, 2))

        self.repo.save_payroll_record(payslip, self.admin)
        records = self.repo.get_payroll_records(pay_month="2026-12", emp_search="EMP-001")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["status"], "Pending Approval")

        exporter = ReportsAndPayslipExporter("test_exports")
        txt = exporter.format_payslip_text(records[0])
        self.assertIn("OFFICIAL PAYSLIP", txt)
        if os.path.exists("test_exports"):
            import shutil
            shutil.rmtree("test_exports")


if __name__ == "__main__":
    unittest.main()
