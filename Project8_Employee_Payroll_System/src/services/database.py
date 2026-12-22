import sqlite3
import os
import shutil
from datetime import datetime
from src.utils.security import hash_password


class DatabaseManager:
    """Manages SQLite connection, schema creation, seeding, audit logs, and backups."""

    def __init__(self, db_path: str = "payroll_system.db"):
        self.db_path = db_path
        self.initialize_database()

    def get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def initialize_database(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # 1. Users & Role-Based Security (Section G)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    full_name TEXT NOT NULL,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL CHECK(role IN ('HR_ADMIN', 'PAYROLL_OFFICER', 'MANAGER')),
                    is_active INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL
                );
            """)

            # 2. Employees (Section A: all 14 required fields)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS employees (
                    emp_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    emp_code TEXT UNIQUE NOT NULL,
                    full_name TEXT NOT NULL,
                    gender TEXT NOT NULL,
                    dob TEXT NOT NULL,
                    phone TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    address TEXT NOT NULL,
                    department TEXT NOT NULL,
                    job_title TEXT NOT NULL,
                    employment_date TEXT NOT NULL,
                    employment_type TEXT NOT NULL,
                    basic_salary REAL NOT NULL CHECK(basic_salary >= 0),
                    bank_name TEXT NOT NULL,
                    bank_account TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Active'
                );
            """)

            # 3. Configurable Tax Bands (Section C: configurable income tax regulations)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS tax_brackets (
                    bracket_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    band_order INTEGER NOT NULL,
                    lower_limit REAL NOT NULL,
                    upper_limit REAL,
                    rate_percent REAL NOT NULL,
                    description TEXT NOT NULL
                );
            """)

            # 4. Configurable Statutory Rates & Reliefs (Section C & D)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS statutory_settings (
                    setting_key TEXT PRIMARY KEY,
                    setting_name TEXT NOT NULL,
                    setting_value REAL NOT NULL,
                    unit TEXT NOT NULL,
                    description TEXT NOT NULL
                );
            """)

            # 5. Payroll Runs & Payslips (Sections B, C, D, E)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS payroll_records (
                    payroll_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    emp_id INTEGER NOT NULL,
                    pay_month TEXT NOT NULL,
                    basic_salary REAL NOT NULL,
                    housing_allowance REAL NOT NULL DEFAULT 0,
                    transport_allowance REAL NOT NULL DEFAULT 0,
                    medical_allowance REAL NOT NULL DEFAULT 0,
                    responsibility_allowance REAL NOT NULL DEFAULT 0,
                    overtime_pay REAL NOT NULL DEFAULT 0,
                    bonus REAL NOT NULL DEFAULT 0,
                    other_benefits REAL NOT NULL DEFAULT 0,
                    total_allowances REAL NOT NULL,
                    gross_salary REAL NOT NULL,
                    income_tax REAL NOT NULL,
                    pension_deduction REAL NOT NULL,
                    social_security_deduction REAL NOT NULL,
                    loan_deduction REAL NOT NULL DEFAULT 0,
                    salary_advance REAL NOT NULL DEFAULT 0,
                    absenteeism_deduction REAL NOT NULL DEFAULT 0,
                    other_deductions REAL NOT NULL DEFAULT 0,
                    total_deductions REAL NOT NULL,
                    net_salary REAL NOT NULL,
                    employer_pension REAL NOT NULL,
                    employer_social_security REAL NOT NULL,
                    total_employer_contribution REAL NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Pending Approval',
                    adjustment_notes TEXT DEFAULT '',
                    prepared_by TEXT NOT NULL,
                    approved_by TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    UNIQUE(emp_id, pay_month),
                    FOREIGN KEY (emp_id) REFERENCES employees(emp_id) ON DELETE RESTRICT
                );
            """)

            # 6. Payroll Audit Trails (Section G)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS audit_logs (
                    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL,
                    role TEXT NOT NULL,
                    action TEXT NOT NULL,
                    details TEXT NOT NULL,
                    timestamp TEXT NOT NULL
                );
            """)

            conn.commit()
            self._seed_defaults(conn)

    def _seed_defaults(self, conn: sqlite3.Connection):
        cursor = conn.cursor()
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Seed default users if empty
        cursor.execute("SELECT COUNT(*) FROM users")
        if cursor.fetchone()[0] == 0:
            default_users = [
                ("admin", "Grace Wanjiku (HR Admin)", hash_password("admin123"), "HR_ADMIN", 1, now),
                ("payroll", "David Ochieng (Payroll Officer)", hash_password("payroll123"), "PAYROLL_OFFICER", 1, now),
                ("manager", "Sarah Kamau (Finance Manager)", hash_password("manager123"), "MANAGER", 1, now),
            ]
            cursor.executemany(
                "INSERT INTO users (username, full_name, password_hash, role, is_active, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                default_users,
            )

        # Seed configurable progressive income tax brackets (Default: Kenya PAYE Monthly Bands in KES)
        cursor.execute("SELECT COUNT(*) FROM tax_brackets")
        if cursor.fetchone()[0] == 0:
            brackets = [
                (1, 0.0, 24000.0, 10.0, "First 24,000 taxable pay"),
                (2, 24000.0, 32333.0, 25.0, "Next 8,333 taxable pay"),
                (3, 32333.0, 500000.0, 30.0, "Next 467,667 taxable pay"),
                (4, 500000.0, 800000.0, 32.5, "Next 300,000 taxable pay"),
                (5, 800000.0, None, 35.0, "Above 800,000 taxable pay"),
            ]
            cursor.executemany(
                "INSERT INTO tax_brackets (band_order, lower_limit, upper_limit, rate_percent, description) VALUES (?, ?, ?, ?, ?)",
                brackets,
            )

        # Seed configurable statutory settings (Personal Relief, Pension/NSSF, Social Security/SHIF, Employer Match)
        cursor.execute("SELECT COUNT(*) FROM statutory_settings")
        if cursor.fetchone()[0] == 0:
            settings = [
                ("personal_tax_relief", "Monthly Personal Tax Relief", 2400.0, "KES", "Fixed monthly tax relief deducted from gross PAYE"),
                ("pension_employee_rate", "Employee Pension Contribution Rate", 6.0, "%", "Employee pension deduction rate on basic/pensionable pay"),
                ("pension_cap", "Maximum Monthly Pension Contribution", 4320.0, "KES", "Maximum monthly employee/employer pension cap (0 for uncapped)"),
                ("pension_employer_rate", "Employer Pension Contribution Rate", 6.0, "%", "Employer matching pension contribution rate"),
                ("social_security_rate", "Employee Social Security / Health Rate", 2.75, "%", "Statutory social/health security percentage of gross salary"),
                ("social_security_employer_rate", "Employer Social Security Contribution Rate", 1.5, "%", "Employer statutory contribution percentage of gross salary"),
            ]
            cursor.executemany(
                "INSERT INTO statutory_settings (setting_key, setting_name, setting_value, unit, description) VALUES (?, ?, ?, ?, ?)",
                settings,
            )

        # Seed realistic sample employees so the user can test immediately
        cursor.execute("SELECT COUNT(*) FROM employees")
        if cursor.fetchone()[0] == 0:
            sample_employees = [
                ("EMP-001", "James Mwangi Kariuki", "Male", "1990-04-15", "+254712345678", "j.kariuki@company.co.ke", "Westlands, Nairobi", "Engineering", "Senior Software Engineer", "2022-01-10", "Permanent", 145000.0, "KCB Bank", "1102938475", "Active"),
                ("EMP-002", "Amina Hassan Mohamed", "Female", "1993-08-22", "+254722987654", "a.mohamed@company.co.ke", "Kilimani, Nairobi", "Finance", "Senior Accountant", "2022-06-01", "Permanent", 110000.0, "Equity Bank", "0180293847", "Active"),
                ("EMP-003", "Peter Otieno Onyango", "Male", "1988-11-03", "+254733456123", "p.onyango@company.co.ke", "South B, Nairobi", "Operations", "Operations Supervisor", "2021-03-15", "Permanent", 85000.0, "Co-operative Bank", "0112938475", "Active"),
                ("EMP-004", "Faith Chebet Rotich", "Female", "1996-02-19", "+254700112233", "f.rotich@company.co.ke", "Lavington, Nairobi", "Human Resources", "HR Officer", "2023-09-01", "Permanent", 72000.0, "NCBA Bank", "4490123456", "Active"),
                ("EMP-005", "Kevin Mutua Musyoka", "Male", "1998-07-11", "+254799887766", "k.musyoka@company.co.ke", "Kasarani, Nairobi", "ICT Support", "Junior Systems Analyst", "2024-02-01", "Contract", 48000.0, "Stanbic Bank", "0100987654", "Active"),
            ]
            cursor.executemany(
                """INSERT INTO employees (
                    emp_code, full_name, gender, dob, phone, email, address,
                    department, job_title, employment_date, employment_type,
                    basic_salary, bank_name, bank_account, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                sample_employees,
            )

        conn.commit()

    def log_audit(self, username: str, role: str, action: str, details: str):
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self.get_connection() as conn:
            conn.execute(
                "INSERT INTO audit_logs (username, role, action, details, timestamp) VALUES (?, ?, ?, ?, ?)",
                (username, role, action, details, now),
            )
            conn.commit()

    def backup_database(self, backup_dir: str = "backups") -> str:
        os.makedirs(backup_dir, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_file = os.path.join(backup_dir, f"payroll_backup_{timestamp}.db")
        src_conn = self.get_connection()
        dst_conn = sqlite3.connect(backup_file)
        with dst_conn:
            src_conn.backup(dst_conn)
        dst_conn.close()
        src_conn.close()
        return backup_file

    def restore_database(self, backup_file: str):
        if not os.path.exists(backup_file):
            raise FileNotFoundError("Selected backup file does not exist.")
        shutil.copy2(backup_file, self.db_path)
