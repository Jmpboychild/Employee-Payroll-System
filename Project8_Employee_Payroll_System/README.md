# BIT 2203 – Project 8: Employee Payroll Management System (Desktop Application)

A complete Object-Oriented Python Desktop Application built with **Tkinter** and **SQLite** implementing every functional and technical requirement specified in **Project 8 (Sections A–G)** and **Section 16 (Common Technical Requirements)**.

---

## 1. Quick Start & Installation Guide

### Prerequisites
* **Python 3.9 or higher** (includes `tkinter` and `sqlite3` out of the box).
* *(Optional)* Install `reportlab` and `openpyxl` for PDF payslips and styled Excel (`.xlsx`) reports. If omitted, the app automatically falls back to clean `.txt` payslips and `.csv` reports with zero errors.

### Running the Application
1. Extract this ZIP archive to a folder on your computer.
2. Open a terminal / Command Prompt inside the extracted `Project8_Employee_Payroll_System` directory.
3. *(Optional)* Install optional export libraries:
   ```bash
   pip install -r requirements.txt
   ```
4. Run the desktop application:
   ```bash
   python main.py
   ```
5. Run the automated unit & functional test suite:
   ```bash
   python -m unittest discover -s tests -v
   ```

---

## 2. Default Login Credentials (Role-Based Access Control)

On first launch, the system automatically creates `payroll_system.db`, populates 5 sample employees, configures progressive tax bands and statutory rates, and creates three role accounts:

| Role | Username | Password | Allowed Permissions |
| :--- | :--- | :--- | :--- |
| **HR Administrator** | `admin` | `admin123` | Full access: Employee CRUD, Tax/Statutory Config, Payroll Processing, Approvals, Reports, User Management, Audit Logs, DB Backup/Restore |
| **Payroll Officer** | `payroll` | `payroll123` | View Employees, Prepare/Calculate Monthly Payroll, Generate Payslips, View Reports |
| **Finance Manager** | `manager` | `manager123` | View Employees, Approve/Reject/Pay Payroll Runs, View Reports, View Audit Logs |

---

## 3. Step-by-Step User Interaction Manual

1. **Employee Management (`Employee Management` Tab):** Register staff with all 14 required properties, search/filter by department or status, sort records, edit, or delete.
2. **Configure Tax & Statutory Rules (`Tax & Statutory Config` Tab - HR Admin):** Add/edit progressive PAYE brackets, personal tax relief, pension rates/caps, and social security rates.
3. **Process Monthly Payroll (`Process Payroll` Tab):** Select an active employee and pay month (`YYYY-MM`), enter allowances and deductions, preview live Gross/Tax/Net calculations, and save.
4. **Payroll Approval & Payslips (`Payroll Approval & Payslips` Tab):** Managers/Admins approve or mark runs as Paid; any authorized user can view and export printable PDF/TXT payslips to `exports/`.
5. **Management & Statutory Reports (`Payroll Reports` Tab):** Generate and export all 8 required payroll reports to Excel/CSV.
6. **Security, Audit Logs & Backup (`Security & Audit Logs` Tab):** Manage user accounts, review audit trails, and create/restore SQLite database snapshots in `backups/`.
