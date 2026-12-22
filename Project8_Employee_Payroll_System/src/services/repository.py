import sqlite3
from datetime import datetime
from typing import List, Dict, Optional
from src.models.entities import Employee, User, create_user_instance, PayslipRecord
from src.services.database import DatabaseManager
from src.utils.security import hash_password, verify_password


class PayrollRepository:
    """Data access layer for Authentication, Employees, Tax Rules, Payroll, Reports, and Audit Logs."""

    def __init__(self, db: DatabaseManager):
        self.db = db

    # ---------------- AUTHENTICATION & USERS (Section G) ----------------
    def authenticate(self, username: str, password: str) -> Optional[User]:
        with self.db.get_connection() as conn:
            row = conn.execute("SELECT * FROM users WHERE username = ?", (username.strip(),)).fetchone()
            if not row:
                return None
            if not row["is_active"]:
                raise PermissionError("This user account has been deactivated. Contact HR Admin.")
            if verify_password(password, row["password_hash"]):
                user = create_user_instance(dict(row))
                self.db.log_audit(user.username, user.role, "LOGIN", "User logged into system")
                return user
            return None

    def get_all_users(self) -> List[Dict]:
        with self.db.get_connection() as conn:
            rows = conn.execute(
                "SELECT user_id, username, full_name, role, is_active, created_at FROM users ORDER BY user_id ASC"
            ).fetchall()
            return [dict(r) for r in rows]

    def create_user(self, username: str, full_name: str, password: str, role: str, actor: User):
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        pwd_hash = hash_password(password)
        try:
            with self.db.get_connection() as conn:
                conn.execute(
                    "INSERT INTO users (username, full_name, password_hash, role, is_active, created_at) VALUES (?, ?, ?, ?, 1, ?)",
                    (username.strip(), full_name.strip(), pwd_hash, role, now),
                )
                conn.commit()
            self.db.log_audit(actor.username, actor.role, "CREATE_USER", f"Created user '{username}' with role {role}")
        except sqlite3.IntegrityError:
            raise ValueError(f"Username '{username}' already exists.")

    def change_password(self, user_id: int, new_password: str, actor: User):
        pwd_hash = hash_password(new_password)
        with self.db.get_connection() as conn:
            conn.execute("UPDATE users SET password_hash = ? WHERE user_id = ?", (pwd_hash, user_id))
            conn.commit()
        self.db.log_audit(actor.username, actor.role, "CHANGE_PASSWORD", f"Updated password for user ID {user_id}")

    def toggle_user_status(self, user_id: int, is_active: int, actor: User):
        with self.db.get_connection() as conn:
            conn.execute("UPDATE users SET is_active = ? WHERE user_id = ?", (is_active, user_id))
            conn.commit()
        self.db.log_audit(actor.username, actor.role, "UPDATE_USER_STATUS", f"Set user ID {user_id} active={is_active}")

    # ---------------- EMPLOYEE MANAGEMENT (Section A) ----------------
    def get_employees(self, search_term: str = "", department: str = "All", status: str = "All", sort_by: str = "emp_code") -> List[Employee]:
        allowed_sorts = {"emp_code", "full_name", "department", "basic_salary", "employment_date"}
        if sort_by not in allowed_sorts:
            sort_by = "emp_code"

        query = "SELECT * FROM employees WHERE 1=1"
        params = []

        if search_term.strip():
            query += " AND (emp_code LIKE ? OR full_name LIKE ? OR job_title LIKE ? OR email LIKE ?)"
            like = f"%{search_term.strip()}%"
            params.extend([like, like, like, like])

        if department and department != "All":
            query += " AND department = ?"
            params.append(department)

        if status and status != "All":
            query += " AND status = ?"
            params.append(status)

        query += f" ORDER BY {sort_by} ASC"

        with self.db.get_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [
                Employee(
                    emp_id=r["emp_id"],
                    emp_code=r["emp_code"],
                    full_name=r["full_name"],
                    gender=r["gender"],
                    dob=r["dob"],
                    phone=r["phone"],
                    email=r["email"],
                    address=r["address"],
                    department=r["department"],
                    job_title=r["job_title"],
                    employment_date=r["employment_date"],
                    employment_type=r["employment_type"],
                    basic_salary=r["basic_salary"],
                    bank_name=r["bank_name"],
                    bank_account=r["bank_account"],
                    status=r["status"],
                )
                for r in rows
            ]

    def get_employee_by_id(self, emp_id: int) -> Optional[Employee]:
        with self.db.get_connection() as conn:
            r = conn.execute("SELECT * FROM employees WHERE emp_id = ?", (emp_id,)).fetchone()
            if not r:
                return None
            return Employee(
                emp_id=r["emp_id"],
                emp_code=r["emp_code"],
                full_name=r["full_name"],
                gender=r["gender"],
                dob=r["dob"],
                phone=r["phone"],
                email=r["email"],
                address=r["address"],
                department=r["department"],
                job_title=r["job_title"],
                employment_date=r["employment_date"],
                employment_type=r["employment_type"],
                basic_salary=r["basic_salary"],
                bank_name=r["bank_name"],
                bank_account=r["bank_account"],
                status=r["status"],
            )

    def get_departments(self) -> List[str]:
        with self.db.get_connection() as conn:
            rows = conn.execute("SELECT DISTINCT department FROM employees ORDER BY department ASC").fetchall()
            return [r["department"] for r in rows]

    def add_employee(self, emp: Employee, actor: User):
        try:
            with self.db.get_connection() as conn:
                conn.execute(
                    """INSERT INTO employees (
                        emp_code, full_name, gender, dob, phone, email, address,
                        department, job_title, employment_date, employment_type,
                        basic_salary, bank_name, bank_account, status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        emp.emp_code, emp.full_name, emp.gender, emp.dob, emp.phone, emp.email,
                        emp.address, emp.department, emp.job_title, emp.employment_date,
                        emp.employment_type, emp.basic_salary, emp.bank_name, emp.bank_account, emp.status,
                    ),
                )
                conn.commit()
            self.db.log_audit(actor.username, actor.role, "ADD_EMPLOYEE", f"Added employee {emp.emp_code} ({emp.full_name})")
        except sqlite3.IntegrityError as e:
            raise ValueError(f"Duplicate Employee ID or Email detected: {e}")

    def update_employee(self, emp: Employee, actor: User):
        try:
            with self.db.get_connection() as conn:
                conn.execute(
                    """UPDATE employees SET
                        emp_code=?, full_name=?, gender=?, dob=?, phone=?, email=?, address=?,
                        department=?, job_title=?, employment_date=?, employment_type=?,
                        basic_salary=?, bank_name=?, bank_account=?, status=?
                    WHERE emp_id=?""",
                    (
                        emp.emp_code, emp.full_name, emp.gender, emp.dob, emp.phone, emp.email,
                        emp.address, emp.department, emp.job_title, emp.employment_date,
                        emp.employment_type, emp.basic_salary, emp.bank_name, emp.bank_account,
                        emp.status, emp.emp_id,
                    ),
                )
                conn.commit()
            self.db.log_audit(actor.username, actor.role, "UPDATE_EMPLOYEE", f"Updated employee {emp.emp_code} ({emp.full_name})")
        except sqlite3.IntegrityError as e:
            raise ValueError(f"Conflict with existing Employee ID or Email: {e}")

    def delete_employee(self, emp_id: int, actor: User):
        emp = self.get_employee_by_id(emp_id)
        if not emp:
            raise ValueError("Employee not found.")
        try:
            with self.db.get_connection() as conn:
                conn.execute("DELETE FROM employees WHERE emp_id = ?", (emp_id,))
                conn.commit()
            self.db.log_audit(actor.username, actor.role, "DELETE_EMPLOYEE", f"Deleted employee {emp.emp_code} ({emp.full_name})")
        except sqlite3.IntegrityError:
            raise ValueError("Cannot delete employee with existing payroll history. Set status to 'Terminated' or 'Inactive' instead.")

    # ---------------- TAX & STATUTORY CONFIGURATION (Section C) ----------------
    def get_tax_brackets(self) -> List[Dict]:
        with self.db.get_connection() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM tax_brackets ORDER BY band_order ASC").fetchall()]

    def save_tax_bracket(self, bracket_id: Optional[int], band_order: int, lower_limit: float, upper_limit: Optional[float], rate_percent: float, description: str, actor: User):
        with self.db.get_connection() as conn:
            if bracket_id:
                conn.execute(
                    "UPDATE tax_brackets SET band_order=?, lower_limit=?, upper_limit=?, rate_percent=?, description=? WHERE bracket_id=?",
                    (band_order, lower_limit, upper_limit, rate_percent, description, bracket_id),
                )
            else:
                conn.execute(
                    "INSERT INTO tax_brackets (band_order, lower_limit, upper_limit, rate_percent, description) VALUES (?, ?, ?, ?, ?)",
                    (band_order, lower_limit, upper_limit, rate_percent, description),
                )
            conn.commit()
        self.db.log_audit(actor.username, actor.role, "UPDATE_TAX_BRACKET", f"Saved tax band {band_order} at {rate_percent}%")

    def delete_tax_bracket(self, bracket_id: int, actor: User):
        with self.db.get_connection() as conn:
            conn.execute("DELETE FROM tax_brackets WHERE bracket_id = ?", (bracket_id,))
            conn.commit()
        self.db.log_audit(actor.username, actor.role, "DELETE_TAX_BRACKET", f"Deleted tax bracket ID {bracket_id}")

    def get_statutory_settings_list(self) -> List[Dict]:
        with self.db.get_connection() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM statutory_settings ORDER BY setting_key ASC").fetchall()]

    def update_statutory_setting(self, setting_key: str, setting_value: float, actor: User):
        with self.db.get_connection() as conn:
            conn.execute("UPDATE statutory_settings SET setting_value = ? WHERE setting_key = ?", (setting_value, setting_key))
            conn.commit()
        self.db.log_audit(actor.username, actor.role, "UPDATE_STATUTORY_SETTING", f"Updated {setting_key} to {setting_value}")

    # ---------------- PAYROLL PROCESSING & HISTORY (Sections D & E) ----------------
    def save_payroll_record(self, payslip: PayslipRecord, actor: User):
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self.db.get_connection() as conn:
            existing = conn.execute(
                "SELECT payroll_id, status FROM payroll_records WHERE emp_id = ? AND pay_month = ?",
                (payslip.emp_id, payslip.pay_month),
            ).fetchone()

            if existing:
                conn.execute(
                    """UPDATE payroll_records SET
                        basic_salary=?, housing_allowance=?, transport_allowance=?, medical_allowance=?,
                        responsibility_allowance=?, overtime_pay=?, bonus=?, other_benefits=?,
                        total_allowances=?, gross_salary=?, income_tax=?, pension_deduction=?,
                        social_security_deduction=?, loan_deduction=?, salary_advance=?,
                        absenteeism_deduction=?, other_deductions=?, total_deductions=?,
                        net_salary=?, employer_pension=?, employer_social_security=?,
                        total_employer_contribution=?, status='Pending Approval',
                        adjustment_notes=?, prepared_by=?, approved_by=NULL, updated_at=?
                    WHERE payroll_id=?""",
                    (
                        payslip.basic_salary, payslip.allowances.housing, payslip.allowances.transport,
                        payslip.allowances.medical, payslip.allowances.responsibility, payslip.allowances.overtime_pay,
                        payslip.allowances.bonus, payslip.allowances.other_benefits, payslip.total_allowances,
                        payslip.gross_salary, payslip.deductions.income_tax, payslip.deductions.pension,
                        payslip.deductions.social_security, payslip.deductions.loan_deduction,
                        payslip.deductions.salary_advance, payslip.deductions.absenteeism,
                        payslip.deductions.other_deductions, payslip.total_deductions, payslip.net_salary,
                        payslip.employer_pension, payslip.employer_social_security,
                        payslip.total_employer_contribution, payslip.adjustment_notes, actor.username, now,
                        existing["payroll_id"],
                    ),
                )
                action = "ADJUST_PAYROLL"
            else:
                conn.execute(
                    """INSERT INTO payroll_records (
                        emp_id, pay_month, basic_salary, housing_allowance, transport_allowance,
                        medical_allowance, responsibility_allowance, overtime_pay, bonus, other_benefits,
                        total_allowances, gross_salary, income_tax, pension_deduction,
                        social_security_deduction, loan_deduction, salary_advance,
                        absenteeism_deduction, other_deductions, total_deductions, net_salary,
                        employer_pension, employer_social_security, total_employer_contribution,
                        status, adjustment_notes, prepared_by, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending Approval', ?, ?, ?, ?)""",
                    (
                        payslip.emp_id, payslip.pay_month, payslip.basic_salary, payslip.allowances.housing,
                        payslip.allowances.transport, payslip.allowances.medical, payslip.allowances.responsibility,
                        payslip.allowances.overtime_pay, payslip.allowances.bonus, payslip.allowances.other_benefits,
                        payslip.total_allowances, payslip.gross_salary, payslip.deductions.income_tax,
                        payslip.deductions.pension, payslip.deductions.social_security,
                        payslip.deductions.loan_deduction, payslip.deductions.salary_advance,
                        payslip.deductions.absenteeism, payslip.deductions.other_deductions,
                        payslip.total_deductions, payslip.net_salary, payslip.employer_pension,
                        payslip.employer_social_security, payslip.total_employer_contribution,
                        payslip.adjustment_notes, actor.username, now, now,
                    ),
                )
                action = "PROCESS_PAYROLL"
            conn.commit()
        self.db.log_audit(actor.username, actor.role, action, f"{action} for {payslip.emp_code} ({payslip.pay_month}) Net: {payslip.net_salary:,.2f}")

    def update_payroll_status(self, payroll_id: int, new_status: str, actor: User):
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self.db.get_connection() as conn:
            conn.execute(
                "UPDATE payroll_records SET status = ?, approved_by = ?, updated_at = ? WHERE payroll_id = ?",
                (new_status, actor.username, now, payroll_id),
            )
            conn.commit()
        self.db.log_audit(actor.username, actor.role, "PAYROLL_APPROVAL", f"Set payroll ID {payroll_id} status to '{new_status}'")

    def get_payroll_records(self, pay_month: str = "", department: str = "All", emp_search: str = "", status: str = "All") -> List[Dict]:
        query = """
            SELECT p.*, e.emp_code, e.full_name, e.department, e.job_title, e.bank_name, e.bank_account
            FROM payroll_records p
            JOIN employees e ON p.emp_id = e.emp_id
            WHERE 1=1
        """
        params = []
        if pay_month.strip():
            query += " AND p.pay_month LIKE ?"
            params.append(f"{pay_month.strip()}%")
        if department and department != "All":
            query += " AND e.department = ?"
            params.append(department)
        if emp_search.strip():
            query += " AND (e.emp_code LIKE ? OR e.full_name LIKE ?)"
            like = f"%{emp_search.strip()}%"
            params.extend([like, like])
        if status and status != "All":
            query += " AND p.status = ?"
            params.append(status)

        query += " ORDER BY p.pay_month DESC, e.emp_code ASC"
        with self.db.get_connection() as conn:
            return [dict(r) for r in conn.execute(query, params).fetchall()]

    def get_audit_logs(self, limit: int = 200) -> List[Dict]:
        with self.db.get_connection() as conn:
            rows = conn.execute("SELECT * FROM audit_logs ORDER BY log_id DESC LIMIT ?", (limit,)).fetchall()
            return [dict(r) for r in rows]
