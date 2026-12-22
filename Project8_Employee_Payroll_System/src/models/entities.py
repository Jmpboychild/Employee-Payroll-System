from dataclasses import dataclass
from typing import List, Dict


class User:
    """Base User class demonstrating encapsulation and role-based polymorphism."""

    def __init__(self, user_id: int, username: str, full_name: str, role: str, is_active: bool = True):
        self._user_id = user_id
        self._username = username
        self._full_name = full_name
        self._role = role
        self._is_active = is_active

    @property
    def user_id(self) -> int:
        return self._user_id

    @property
    def username(self) -> str:
        return self._username

    @property
    def full_name(self) -> str:
        return self._full_name

    @property
    def role(self) -> str:
        return self._role

    @property
    def is_active(self) -> bool:
        return self._is_active

    def get_permissions(self) -> List[str]:
        """Polymorphic method overridden by specific role subclasses."""
        return ["VIEW_SELF"]

    def can(self, permission: str) -> bool:
        return permission in self.get_permissions()


class HRAdmin(User):
    """HR Administrator with full employee, tax config, user, and backup privileges."""

    def __init__(self, user_id: int, username: str, full_name: str, is_active: bool = True):
        super().__init__(user_id, username, full_name, "HR_ADMIN", is_active)

    def get_permissions(self) -> List[str]:
        return [
            "MANAGE_EMPLOYEES",
            "VIEW_RESTRICTED_SALARY",
            "CONFIGURE_TAX",
            "PREPARE_PAYROLL",
            "APPROVE_PAYROLL",
            "VIEW_REPORTS",
            "MANAGE_USERS",
            "VIEW_AUDIT_LOGS",
            "BACKUP_DB",
        ]


class PayrollOfficer(User):
    """Payroll Officer responsible for preparing salaries, allowances, deductions, and payslips."""

    def __init__(self, user_id: int, username: str, full_name: str, is_active: bool = True):
        super().__init__(user_id, username, full_name, "PAYROLL_OFFICER", is_active)

    def get_permissions(self) -> List[str]:
        return [
            "VIEW_EMPLOYEES",
            "VIEW_RESTRICTED_SALARY",
            "PREPARE_PAYROLL",
            "VIEW_REPORTS",
        ]


class Manager(User):
    """Manager responsible for reviewing and approving monthly payroll and viewing management reports."""

    def __init__(self, user_id: int, username: str, full_name: str, is_active: bool = True):
        super().__init__(user_id, username, full_name, "MANAGER", is_active)

    def get_permissions(self) -> List[str]:
        return [
            "VIEW_EMPLOYEES",
            "VIEW_RESTRICTED_SALARY",
            "APPROVE_PAYROLL",
            "VIEW_REPORTS",
            "VIEW_AUDIT_LOGS",
        ]


def create_user_instance(row: Dict) -> User:
    """Factory function returning the appropriate User subclass."""
    role = row["role"]
    uid = row["user_id"]
    uname = row["username"]
    fname = row["full_name"]
    active = bool(row["is_active"])
    if role == "HR_ADMIN":
        return HRAdmin(uid, uname, fname, active)
    elif role == "PAYROLL_OFFICER":
        return PayrollOfficer(uid, uname, fname, active)
    elif role == "MANAGER":
        return Manager(uid, uname, fname, active)
    return User(uid, uname, fname, role, active)


@dataclass
class Employee:
    """Represents all 14 required employee properties in Project 8 Section A."""
    emp_code: str
    full_name: str
    gender: str
    dob: str
    phone: str
    email: str
    address: str
    department: str
    job_title: str
    employment_date: str
    employment_type: str
    basic_salary: float
    bank_name: str
    bank_account: str
    status: str = "Active"
    emp_id: int = None


@dataclass
class AllowancePackage:
    """Represents Section B: Salary & Allowances."""
    housing: float = 0.0
    transport: float = 0.0
    medical: float = 0.0
    responsibility: float = 0.0
    overtime_pay: float = 0.0
    bonus: float = 0.0
    other_benefits: float = 0.0

    @property
    def total_allowances(self) -> float:
        return round(
            self.housing
            + self.transport
            + self.medical
            + self.responsibility
            + self.overtime_pay
            + self.bonus
            + self.other_benefits,
            2,
        )


@dataclass
class DeductionPackage:
    """Represents Section C: Salary Deductions."""
    income_tax: float = 0.0
    pension: float = 0.0
    social_security: float = 0.0
    loan_deduction: float = 0.0
    salary_advance: float = 0.0
    absenteeism: float = 0.0
    other_deductions: float = 0.0

    @property
    def total_deductions(self) -> float:
        return round(
            self.income_tax
            + self.pension
            + self.social_security
            + self.loan_deduction
            + self.salary_advance
            + self.absenteeism
            + self.other_deductions,
            2,
        )


@dataclass
class PayslipRecord:
    """Represents Section D & E: Calculated Payroll & Payslip."""
    emp_id: int
    emp_code: str
    full_name: str
    department: str
    job_title: str
    bank_name: str
    bank_account: str
    pay_month: str
    basic_salary: float
    allowances: AllowancePackage
    deductions: DeductionPackage
    gross_salary: float
    total_allowances: float
    total_deductions: float
    net_salary: float
    employer_pension: float
    employer_social_security: float
    total_employer_contribution: float
    status: str = "Pending Approval"
    payroll_id: int = None
    adjustment_notes: str = ""
