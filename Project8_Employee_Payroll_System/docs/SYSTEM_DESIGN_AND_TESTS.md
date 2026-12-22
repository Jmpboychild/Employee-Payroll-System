# System Design, Database ERD & Test Documentation (BIT 2203 – Project 8)

## 1. Entity-Relationship Diagram (Database Schema)

```text
+-----------------------+       +-----------------------------------+
|        users          |       |            employees              |
+-----------------------+       +-----------------------------------+
| PK user_id            |       | PK emp_id                         |
|    username (UNIQUE)  |       |    emp_code (UNIQUE)              |
|    full_name          |       |    full_name                      |
|    password_hash      |       |    gender, dob, phone, email      |
|    role               |       |    address, department, job_title |
|    is_active          |       |    employment_date, employment_type|
|    created_at         |       |    basic_salary, bank_name        |
+-----------------------+       |    bank_account, status           |
                                +-----------------+-----------------+
                                                  | 1
                                                  |
                                                  | *
+-----------------------+       +-----------------+-----------------+
|     tax_brackets      |       |         payroll_records           |
+-----------------------+       +-----------------------------------+
| PK bracket_id         |       | PK payroll_id                     |
|    band_order         |       | FK emp_id -> employees.emp_id     |
|    lower_limit        |       |    pay_month (UNIQUE w/ emp_id)   |
|    upper_limit        |       |    basic_salary                   |
|    rate_percent       |       |    housing..other_benefits        |
|    description        |       |    total_allowances, gross_salary |
+-----------------------+       |    income_tax, pension, soc_sec   |
                                |    loan, advance, absenteeism     |
+-----------------------+       |    total_deductions, net_salary   |
|  statutory_settings   |       |    employer_pension, employer_ss  |
+-----------------------+       |    status, prepared_by, approved_by|
| PK setting_key        |       +-----------------------------------+
|    setting_name       |
|    setting_value      |       +-----------------------------------+
|    unit, description  |       |            audit_logs             |
+-----------------------+       +-----------------------------------+
                                | PK log_id                         |
                                |    username, role, action         |
                                |    details, timestamp             |
                                +-----------------------------------+
```

## 2. Automated & Manual Test Cases

| Test ID | Module | Test Scenario | Expected Result | Status |
| :--- | :--- | :--- | :--- | :--- |
| TC-01 | Authentication | Valid HR Admin login (`admin` / `admin123`) | Grants full access and records `LOGIN` audit entry | Pass |
| TC-02 | Access Control | Payroll Officer login (`payroll` / `payroll123`) | Restricts `Tax & Statutory Config` and `Security` tabs | Pass |
| TC-03 | Validation | Invalid email or phone format | Raises `ValidationError` and blocks database write | Pass |
| TC-04 | Payroll Engine | Compute Gross, PAYE, Pension, and Net Pay | Accurate progressive bracket calculation | Pass |
| TC-05 | Reporting | Generate payslip and departmental report | Exports files to `exports/` directory | Pass |
| TC-06 | Backup | Online SQLite backup snapshot | Saves timestamped `.db` file in `backups/` | Pass |
