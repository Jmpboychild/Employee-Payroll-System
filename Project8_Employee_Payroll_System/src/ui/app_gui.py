import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
from src.models.entities import Employee, AllowancePackage, DeductionPackage, User
from src.services.database import DatabaseManager
from src.services.repository import PayrollRepository
from src.services.payroll_engine import TaxAndStatutoryCalculator
from src.services.reports_exporter import ReportsAndPayslipExporter
from src.utils.validators import (
    ValidationError,
    validate_non_empty,
    validate_email,
    validate_phone,
    validate_date,
    validate_positive_float,
    validate_pay_month,
)


class PayrollDesktopApp(tk.Tk):
    """Main Tkinter Desktop Application for Employee Payroll Management System (Project 8)."""

    def __init__(self):
        super().__init__()
        self.title("BIT 2203 - Employee Payroll Management System")
        self.geometry("1280x780")
        self.minsize(800, 450)
        self.configure(bg="#2D2648")

        self.db = DatabaseManager("payroll_system.db")
        self.repo = PayrollRepository(self.db)
        self.calculator = TaxAndStatutoryCalculator(self.db)
        self.exporter = ReportsAndPayslipExporter("exports")
        self.current_user: User = None

        self._setup_styles()
        self.show_login_screen()

    def _setup_styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background="#F4F6F9")
        style.configure("Card.TFrame", background="#FFFFFF", relief="flat")
        style.configure("TLabel", background="#F4F6F9", foreground="#1E293B", font=("Segoe UI", 10))
        style.configure("Card.TLabel", background="#FFFFFF", foreground="#1E293B", font=("Segoe UI", 10))
        style.configure("Header.TLabel", background="#0F172A", foreground="#FFFFFF", font=("Segoe UI", 13, "bold"))
        style.configure("SubHeader.TLabel", background="#F4F6F9", foreground="#0F172A", font=("Segoe UI", 12, "bold"))
        style.configure("Primary.TButton", font=("Segoe UI", 10, "bold"), padding=6)
        style.configure("Treeview", font=("Segoe UI", 9), rowheight=26)
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))

    def _clear_window(self):
        for widget in self.winfo_children():
            widget.destroy()

    # =========================================================================
    # LOGIN SCREEN (Authentication & Role-Based Entry)
    # =========================================================================
    def show_login_screen(self):
        self._clear_window()
        outer = ttk.Frame(self)
        outer.pack(expand=True, fill="both")

        card = ttk.Frame(outer, style="Card.TFrame", padding=35)
        card.place(relx=0.5, rely=0.5, anchor="center")

        ttk.Label(card, text="EMPLOYEE PAYROLL MANAGEMENT SYSTEM", style="Card.TLabel", font=("Segoe UI", 14, "bold")).pack(pady=(0, 5))
        

        ttk.Label(card, text="Username:", style="Card.TLabel", padding=(80,5)).pack(anchor="w")
        username_var = tk.StringVar(value="")
        username_entry = ttk.Entry(card, textvariable=username_var, width=36, font=("Segoe UI", 10))
        username_entry.pack(pady=(2, 12))

        ttk.Label(card, text="Password:", style="Card.TLabel", padding=(80,5)).pack(anchor="w")
        password_var = tk.StringVar(value="")
        password_entry = ttk.Entry(card, textvariable=password_var, show="*", width=36, font=("Segoe UI", 10))
        password_entry.pack(pady=(2, 18))

        def handle_login(event=None):
            try:
                user = self.repo.authenticate(username_var.get(), password_var.get())
                if user:
                    self.current_user = user
                    self.show_main_dashboard()
                else:
                    messagebox.showerror("Authentication Failed", "Invalid username or password.")
            except PermissionError as pe:
                messagebox.showerror("Account Disabled", str(pe))
            except Exception as ex:
                messagebox.showerror("System Error", f"Login error: {ex}")

        password_entry.bind("<Return>", handle_login)
        ttk.Button(card, text="Sign In", style="Primary.TButton", command=handle_login, width=32).pack(pady=(0, 15))

        hint = (
            "Default Test Accounts:\n"
            "• HR Admin: admin / admin123\n"
            "• Payroll Officer: payroll / payroll123\n"
            "• Finance Manager: manager / manager123"
        )
        ttk.Label(card, text=hint, style="Card.TLabel", foreground="#475569", font=("Segoe UI", 9), padding=(100,5)).pack(anchor="w")

    # =========================================================================
    # MAIN APPLICATION SHELL
    # =========================================================================
    def show_main_dashboard(self):
        self._clear_window()

        # Top Navigation Bar
        top_bar = tk.Frame(self, bg="#0F172A", height=54)
        top_bar.pack(fill="x", side="top")
        top_bar.pack_propagate(False)

        tk.Label(
            top_bar,
            text="  PAYROLL PRO  |  Employee Payroll Management System",
            bg="#0F172A",
            fg="#FFFFFF",
            font=("Segoe UI", 12, "bold"),
        ).pack(side="left", padx=12)

        user_badge = f"{self.current_user.full_name}  [{self.current_user.role}]"
        tk.Label(top_bar, text=user_badge, bg="#0F172A", fg="#94A3B8", font=("Segoe UI", 10)).pack(side="right", padx=15)

        ttk.Button(top_bar, text="Logout", command=self._logout).pack(side="right", padx=6, pady=10)
        ttk.Button(top_bar, text="Change Password", command=self._open_change_password_dialog).pack(side="right", padx=6, pady=10)

        # Notebook Tabs based on Role Permissions
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=12, pady=12)

        # Tab 1: Overview Dashboard
        self.tab_overview = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_overview, text="  Dashboard Overview  ")
        self._build_overview_tab()

        # Tab 2: Employee Management (Section A)
        if self.current_user.can("MANAGE_EMPLOYEES") or self.current_user.can("VIEW_EMPLOYEES"):
            self.tab_employees = ttk.Frame(self.notebook)
            self.notebook.add(self.tab_employees, text="  Employee Management  ")
            self._build_employees_tab()

        # Tab 3: Payroll Processing & Calculation (Sections B, C, D, E)
        if self.current_user.can("PREPARE_PAYROLL"):
            self.tab_process = ttk.Frame(self.notebook)
            self.notebook.add(self.tab_process, text="  Process Payroll  ")
            self._build_process_payroll_tab()

        # Tab 4: Payroll History, Approval & Payslips (Section E)
        self.tab_history = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_history, text="  Payroll Approval & Payslips  ")
        self._build_payroll_history_tab()

        # Tab 5: Management & Statutory Reports (Section F)
        if self.current_user.can("VIEW_REPORTS"):
            self.tab_reports = ttk.Frame(self.notebook)
            self.notebook.add(self.tab_reports, text="  Payroll Reports  ")
            self._build_reports_tab()

        # Tab 6: Tax & Statutory Configuration (Section C)
        if self.current_user.can("CONFIGURE_TAX"):
            self.tab_tax = ttk.Frame(self.notebook)
            self.notebook.add(self.tab_tax, text="  Tax & Statutory Config  ")
            self._build_tax_config_tab()

        # Tab 7: Security, Users, Audit Trails & Backup (Section G)
        if self.current_user.can("MANAGE_USERS") or self.current_user.can("VIEW_AUDIT_LOGS"):
            self.tab_security = ttk.Frame(self.notebook)
            self.notebook.add(self.tab_security, text="  Security & Audit Logs  ")
            self._build_security_tab()

    def _logout(self):
        if self.current_user:
            self.db.log_audit(self.current_user.username, self.current_user.role, "LOGOUT", "User logged out")
        self.current_user = None
        self.show_login_screen()

    def _open_change_password_dialog(self):
        win = tk.Toplevel(self)
        win.title("Change Own Password")
        win.geometry("360x210")
        win.resizable(False, False)

        frm = ttk.Frame(win, padding=20)
        frm.pack(fill="both", expand=True)
        ttk.Label(frm, text="New Password (min 4 chars):").pack(anchor="w")
        p1 = tk.StringVar()
        ttk.Entry(frm, textvariable=p1, show="*", width=34).pack(pady=(2, 10))
        ttk.Label(frm, text="Confirm New Password:").pack(anchor="w")
        p2 = tk.StringVar()
        ttk.Entry(frm, textvariable=p2, show="*", width=34).pack(pady=(2, 15))

        def save():
            try:
                if p1.get() != p2.get():
                    raise ValueError("Passwords do not match.")
                self.repo.change_password(self.current_user.user_id, p1.get(), self.current_user)
                messagebox.showinfo("Success", "Password updated successfully.")
                win.destroy()
            except Exception as ex:
                messagebox.showerror("Error", str(ex))

        ttk.Button(frm, text="Update Password", command=save).pack()

    # =========================================================================
    # TAB 1: DASHBOARD OVERVIEW
    # =========================================================================
    def _build_overview_tab(self):
        frm = ttk.Frame(self.tab_overview, padding=20)
        frm.pack(fill="both", expand=True)

        header_row = ttk.Frame(frm)
        header_row.pack(fill="x", pady=(0, 15))
        ttk.Label(header_row, text="Executive Payroll Summary", style="SubHeader.TLabel").pack(side="left")
        ttk.Button(header_row, text="Refresh Metrics", command=self._refresh_overview).pack(side="right")

        self.kpi_frame = ttk.Frame(frm)
        self.kpi_frame.pack(fill="x", pady=(0, 20))

        self.overview_table_frame = ttk.Frame(frm)
        self.overview_table_frame.pack(fill="both", expand=True)
        self._refresh_overview()

    def _refresh_overview(self):
        for w in self.kpi_frame.winfo_children():
            w.destroy()
        for w in self.overview_table_frame.winfo_children():
            w.destroy()

        emps = self.repo.get_employees()
        active_emps = [e for e in emps if e.status == "Active"]
        records = self.repo.get_payroll_records()

        latest_month = records[0]["pay_month"] if records else datetime.now().strftime("%Y-%m")
        month_recs = [r for r in records if r["pay_month"] == latest_month]
        total_gross = sum(r["gross_salary"] for r in month_recs)
        total_net = sum(r["net_salary"] for r in month_recs)
        total_tax = sum(r["income_tax"] for r in month_recs)

        kpis = [
            ("Active Employees", f"{len(active_emps)} / {len(emps)}"),
            (f"Gross Payroll ({latest_month})", f"KES {total_gross:,.2f}"),
            (f"Net Payable ({latest_month})", f"KES {total_net:,.2f}"),
            (f"Total PAYE Tax ({latest_month})", f"KES {total_tax:,.2f}"),
        ]

        for idx, (title, val) in enumerate(kpis):
            card = tk.Frame(self.kpi_frame, bg="#FFFFFF", bd=1, relief="solid", padx=18, pady=15)
            card.grid(row=0, column=idx, padx=8, sticky="nsew")
            self.kpi_frame.columnconfigure(idx, weight=1)
            tk.Label(card, text=title, bg="#FFFFFF", fg="#64748B", font=("Segoe UI", 9, "bold")).pack(anchor="w")
            tk.Label(card, text=val, bg="#FFFFFF", fg="#0F172A", font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(6, 0))

        ttk.Label(self.overview_table_frame, text="Recent Payroll Transactions", style="SubHeader.TLabel").pack(anchor="w", pady=(0, 8))
        cols = ("pay_month", "emp_code", "full_name", "department", "gross", "deductions", "net", "status")
        tree = ttk.Treeview(self.overview_table_frame, columns=cols, show="headings", height=14)
        for c, h, w in [
            ("pay_month", "Month", 90),
            ("emp_code", "Emp ID", 90),
            ("full_name", "Full Name", 190),
            ("department", "Department", 130),
            ("gross", "Gross Salary", 120),
            ("deductions", "Total Deductions", 120),
            ("net", "Net Salary", 120),
            ("status", "Approval Status", 140),
        ]:
            tree.heading(c, text=h)
            tree.column(c, width=w)
        tree.pack(fill="both", expand=True)

        for r in records[:25]:
            tree.insert("", "end", values=(
                r["pay_month"], r["emp_code"], r["full_name"], r["department"],
                f"{r['gross_salary']:,.2f}", f"{r['total_deductions']:,.2f}",
                f"{r['net_salary']:,.2f}", r["status"],
            ))

    # =========================================================================
    # TAB 2: EMPLOYEE MANAGEMENT (Section A: All 14 fields + Search/Sort/CRUD)
    # =========================================================================
    def _build_employees_tab(self):
        container = ttk.Frame(self.tab_employees, padding=12)
        container.pack(fill="both", expand=True)

        filter_bar = ttk.Frame(container)
        filter_bar.pack(fill="x", pady=(0, 10))

        ttk.Label(filter_bar, text="Search:").pack(side="left")
        self.emp_search_var = tk.StringVar()
        ttk.Entry(filter_bar, textvariable=self.emp_search_var, width=24).pack(side="left", padx=5)

        ttk.Label(filter_bar, text="Department:").pack(side="left", padx=(8, 2))
        self.emp_dept_filter = tk.StringVar(value="All")
        self.emp_dept_combo = ttk.Combobox(filter_bar, textvariable=self.emp_dept_filter, width=16, state="readonly")
        self.emp_dept_combo.pack(side="left", padx=4)

        ttk.Label(filter_bar, text="Status:").pack(side="left", padx=(8, 2))
        self.emp_status_filter = tk.StringVar(value="All")
        ttk.Combobox(
            filter_bar, textvariable=self.emp_status_filter,
            values=["All", "Active", "On Leave", "Suspended", "Terminated"], width=12, state="readonly"
        ).pack(side="left", padx=4)

        ttk.Label(filter_bar, text="Sort By:").pack(side="left", padx=(8, 2))
        self.emp_sort_var = tk.StringVar(value="emp_code")
        ttk.Combobox(
            filter_bar, textvariable=self.emp_sort_var,
            values=["emp_code", "full_name", "department", "basic_salary", "employment_date"], width=15, state="readonly"
        ).pack(side="left", padx=4)

        ttk.Button(filter_bar, text="Filter / Refresh", command=self._load_employees_table).pack(side="left", padx=8)

        if self.current_user.can("MANAGE_EMPLOYEES"):
            ttk.Button(filter_bar, text="+ Add Employee", style="Primary.TButton", command=lambda: self._open_employee_form(None)).pack(side="right", padx=4)
            ttk.Button(filter_bar, text="Edit Selected", command=self._edit_selected_employee).pack(side="right", padx=4)
            ttk.Button(filter_bar, text="Delete Selected", command=self._delete_selected_employee).pack(side="right", padx=4)

        cols = ("emp_id", "emp_code", "full_name", "gender", "phone", "email", "department", "job_title", "emp_type", "basic_salary", "bank", "status")
        self.emp_tree = ttk.Treeview(container, columns=cols, show="headings")
        headings = [
            ("emp_id", "DB#", 45),
            ("emp_code", "Emp ID", 80),
            ("full_name", "Full Name", 160),
            ("gender", "Gender", 65),
            ("phone", "Telephone", 110),
            ("email", "Email Address", 165),
            ("department", "Department", 110),
            ("job_title", "Job Title", 140),
            ("emp_type", "Type", 85),
            ("basic_salary", "Basic Salary", 105),
            ("bank", "Bank & Account", 150),
            ("status", "Status", 80),
        ]
        for c, h, w in headings:
            self.emp_tree.heading(c, text=h)
            self.emp_tree.column(c, width=w)
        self.emp_tree.pack(fill="both", expand=True)
        self._load_employees_table()

    def _load_employees_table(self):
        depts = ["All"] + self.repo.get_departments()
        self.emp_dept_combo["values"] = depts
        for item in self.emp_tree.get_children():
            self.emp_tree.delete(item)
        employees = self.repo.get_employees(
            self.emp_search_var.get(),
            self.emp_dept_filter.get(),
            self.emp_status_filter.get(),
            self.emp_sort_var.get(),
        )
        for e in employees:
            self.emp_tree.insert("", "end", values=(
                e.emp_id, e.emp_code, e.full_name, e.gender, e.phone, e.email,
                e.department, e.job_title, e.employment_type,
                f"{e.basic_salary:,.2f}", f"{e.bank_name} ({e.bank_account})", e.status,
            ))

    def _edit_selected_employee(self):
        sel = self.emp_tree.selection()
        if not sel:
            messagebox.showwarning("Selection Required", "Please select an employee record first.")
            return
        emp_id = int(self.emp_tree.item(sel[0])["values"][0])
        emp = self.repo.get_employee_by_id(emp_id)
        self._open_employee_form(emp)

    def _delete_selected_employee(self):
        sel = self.emp_tree.selection()
        if not sel:
            messagebox.showwarning("Selection Required", "Please select an employee record first.")
            return
        emp_id = int(self.emp_tree.item(sel[0])["values"][0])
        emp_name = self.emp_tree.item(sel[0])["values"][2]
        if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete employee '{emp_name}'?"):
            try:
                self.repo.delete_employee(emp_id, self.current_user)
                self._load_employees_table()
                messagebox.showinfo("Deleted", "Employee record deleted.")
            except Exception as ex:
                messagebox.showerror("Cannot Delete", str(ex))

    def _open_employee_form(self, emp: Employee = None):
        win = tk.Toplevel(self)
        win.title("Edit Employee" if emp else "Register New Employee")
        win.geometry("680x560")
        win.resizable(False, False)

        frm = ttk.Frame(win, padding=20)
        frm.pack(fill="both", expand=True)

        fields = {
            "emp_code": tk.StringVar(value=emp.emp_code if emp else "EMP-006"),
            "full_name": tk.StringVar(value=emp.full_name if emp else ""),
            "gender": tk.StringVar(value=emp.gender if emp else "Male"),
            "dob": tk.StringVar(value=emp.dob if emp else "1995-01-01"),
            "phone": tk.StringVar(value=emp.phone if emp else ""),
            "email": tk.StringVar(value=emp.email if emp else ""),
            "address": tk.StringVar(value=emp.address if emp else ""),
            "department": tk.StringVar(value=emp.department if emp else "Engineering"),
            "job_title": tk.StringVar(value=emp.job_title if emp else ""),
            "employment_date": tk.StringVar(value=emp.employment_date if emp else datetime.now().strftime("%Y-%m-%d")),
            "employment_type": tk.StringVar(value=emp.employment_type if emp else "Permanent"),
            "basic_salary": tk.StringVar(value=str(emp.basic_salary) if emp else "60000"),
            "bank_name": tk.StringVar(value=emp.bank_name if emp else ""),
            "bank_account": tk.StringVar(value=emp.bank_account if emp else ""),
            "status": tk.StringVar(value=emp.status if emp else "Active"),
        }

        layout = [
            ("1. Employee ID *", "emp_code", "entry", None),
            ("2. Full Name *", "full_name", "entry", None),
            ("3. Gender *", "gender", "combo", ["Male", "Female", "Other"]),
            ("4. Date of Birth (YYYY-MM-DD) *", "dob", "entry", None),
            ("5. Telephone Number *", "phone", "entry", None),
            ("6. Email Address *", "email", "entry", None),
            ("7. Residential Address *", "address", "entry", None),
            ("8. Department *", "department", "entry", None),
            ("9. Job Title *", "job_title", "entry", None),
            ("10. Employment Date (YYYY-MM-DD) *", "employment_date", "entry", None),
            ("11. Employment Type *", "employment_type", "combo", ["Permanent", "Contract", "Probation", "Casual"]),
            ("12. Basic Salary (KES) *", "basic_salary", "entry", None),
            ("13a. Bank Name *", "bank_name", "entry", None),
            ("13b. Bank Account Number *", "bank_account", "entry", None),
            ("14. Employment Status *", "status", "combo", ["Active", "On Leave", "Suspended", "Terminated"]),
        ]

        for idx, (label, key, widget_type, options) in enumerate(layout):
            r = idx // 2
            c = (idx % 2) * 2
            ttk.Label(frm, text=label).grid(row=r, column=c, sticky="w", padx=6, pady=6)
            if widget_type == "combo":
                ttk.Combobox(frm, textvariable=fields[key], values=options, state="readonly", width=24).grid(row=r, column=c + 1, padx=6, pady=6)
            else:
                ttk.Entry(frm, textvariable=fields[key], width=27).grid(row=r, column=c + 1, padx=6, pady=6)

        def save_emp():
            try:
                new_emp = Employee(
                    emp_id=emp.emp_id if emp else None,
                    emp_code=validate_non_empty(fields["emp_code"].get(), "Employee ID"),
                    full_name=validate_non_empty(fields["full_name"].get(), "Full Name"),
                    gender=validate_non_empty(fields["gender"].get(), "Gender"),
                    dob=validate_date(fields["dob"].get(), "Date of Birth"),
                    phone=validate_phone(fields["phone"].get()),
                    email=validate_email(fields["email"].get()),
                    address=validate_non_empty(fields["address"].get(), "Residential Address"),
                    department=validate_non_empty(fields["department"].get(), "Department"),
                    job_title=validate_non_empty(fields["job_title"].get(), "Job Title"),
                    employment_date=validate_date(fields["employment_date"].get(), "Employment Date"),
                    employment_type=validate_non_empty(fields["employment_type"].get(), "Employment Type"),
                    basic_salary=validate_positive_float(fields["basic_salary"].get(), "Basic Salary", allow_zero=False),
                    bank_name=validate_non_empty(fields["bank_name"].get(), "Bank Name"),
                    bank_account=validate_non_empty(fields["bank_account"].get(), "Bank Account Number"),
                    status=validate_non_empty(fields["status"].get(), "Employment Status"),
                )
                if emp:
                    self.repo.update_employee(new_emp, self.current_user)
                else:
                    self.repo.add_employee(new_emp, self.current_user)
                self._load_employees_table()
                messagebox.showinfo("Saved", "Employee record saved successfully.")
                win.destroy()
            except (ValidationError, ValueError) as ve:
                messagebox.showerror("Validation Error", str(ve))
            except Exception as ex:
                messagebox.showerror("Database Error", str(ex))

        ttk.Button(frm, text="Save Employee Record", style="Primary.TButton", command=save_emp).grid(row=9, column=0, columnspan=4, pady=18)

    # =========================================================================
    # TAB 3: PAYROLL PROCESSING & CALCULATION (Sections B, C, D, E)
    # =========================================================================
    def _build_process_payroll_tab(self):
        container = ttk.Frame(self.tab_process, padding=15)
        container.pack(fill="both", expand=True)

        top = ttk.Frame(container)
        top.pack(fill="x", pady=(0, 12))

        ttk.Label(top, text="Select Employee:").pack(side="left")
        self.proc_emp_var = tk.StringVar()
        self.proc_emp_combo = ttk.Combobox(top, textvariable=self.proc_emp_var, width=38, state="readonly")
        self.proc_emp_combo.pack(side="left", padx=6)
        self.proc_emp_combo.bind("<<ComboboxSelected>>", self._on_select_proc_employee)

        ttk.Label(top, text="Pay Month (YYYY-MM):").pack(side="left", padx=(12, 4))
        self.proc_month_var = tk.StringVar(value=datetime.now().strftime("%Y-%m"))
        ttk.Entry(top, textvariable=self.proc_month_var, width=12).pack(side="left", padx=4)

        ttk.Button(top, text="Reload Employees", command=self._refresh_proc_employees).pack(side="left", padx=8)

        body = ttk.Frame(container)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, weight=1)
        body.columnconfigure(2, weight=1)

        # Col 1: Allowances (Section B)
        col1 = ttk.LabelFrame(body, text="1. Salary & Allowances (Section B)", padding=12)
        col1.grid(row=0, column=0, sticky="nsew", padx=6)

        self.proc_basic_var = tk.StringVar(value="0.00")
        ttk.Label(col1, text="Basic Salary (Read-only):").grid(row=0, column=0, sticky="w", pady=4)
        ttk.Entry(col1, textvariable=self.proc_basic_var, state="readonly", width=18).grid(row=0, column=1, pady=4)

        self.allow_vars = {}
        allow_fields = [
            ("Housing Allowance:", "housing"),
            ("Transport Allowance:", "transport"),
            ("Medical Allowance:", "medical"),
            ("Responsibility Allowance:", "responsibility"),
            ("Overtime Payments:", "overtime_pay"),
            ("Bonuses:", "bonus"),
            ("Other Benefits:", "other_benefits"),
        ]
        for idx, (lbl, key) in enumerate(allow_fields, start=1):
            ttk.Label(col1, text=lbl).grid(row=idx, column=0, sticky="w", pady=4)
            var = tk.StringVar(value="0")
            self.allow_vars[key] = var
            ttk.Entry(col1, textvariable=var, width=18).grid(row=idx, column=1, pady=4)

        # Col 2: Deductions (Section C)
        col2 = ttk.LabelFrame(body, text="2. Salary Deductions (Section C)", padding=12)
        col2.grid(row=0, column=1, sticky="nsew", padx=6)

        self.override_stat_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            col2,
            text="Manual Statutory Override (uncheck for auto-tax)",
            variable=self.override_stat_var,
            command=self._toggle_statutory_entries,
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 6))

        self.ded_vars = {}
        self.stat_entries = []
        ded_fields = [
            ("Income Tax (PAYE):", "income_tax", True),
            ("Pension Contribution:", "pension", True),
            ("Social Security:", "social_security", True),
            ("Loan Deductions:", "loan_deduction", False),
            ("Salary Advances:", "salary_advance", False),
            ("Absenteeism Deductions:", "absenteeism", False),
            ("Other Authorized Deductions:", "other_deductions", False),
        ]
        for idx, (lbl, key, is_stat) in enumerate(ded_fields, start=1):
            ttk.Label(col2, text=lbl).grid(row=idx, column=0, sticky="w", pady=4)
            var = tk.StringVar(value="0")
            self.ded_vars[key] = var
            ent = ttk.Entry(col2, textvariable=var, width=18)
            ent.grid(row=idx, column=1, pady=4)
            if is_stat:
                ent.configure(state="readonly")
                self.stat_entries.append(ent)

        ttk.Label(col2, text="Payroll / Adjustment Notes:").grid(row=8, column=0, sticky="w", pady=(8, 2))
        self.proc_notes_var = tk.StringVar()
        ttk.Entry(col2, textvariable=self.proc_notes_var, width=32).grid(row=9, column=0, columnspan=2, sticky="ew")

        # Col 3: Live Summary & Action Buttons (Section D & E)
        col3 = ttk.LabelFrame(body, text="3. Calculation Preview & Save (Section D & E)", padding=12)
        col3.grid(row=0, column=2, sticky="nsew", padx=6)

        self.preview_text = tk.Text(col3, height=20, width=42, font=("Consolas", 9), bg="#F8FAFC", relief="solid", bd=1)
        self.preview_text.pack(fill="both", expand=True, pady=(0, 10))

        btn_row = ttk.Frame(col3)
        btn_row.pack(fill="x")
        ttk.Button(btn_row, text="Calculate Preview", command=self._calculate_payroll_preview).pack(side="left", expand=True, fill="x", padx=2)
        ttk.Button(btn_row, text="Save / Process Payroll", style="Primary.TButton", command=self._save_processed_payroll).pack(side="left", expand=True, fill="x", padx=2)

        self._refresh_proc_employees()

    def _toggle_statutory_entries(self):
        state = "normal" if self.override_stat_var.get() else "readonly"
        for ent in self.stat_entries:
            ent.configure(state=state)

    def _refresh_proc_employees(self):
        self.active_emp_map = {}
        emps = self.repo.get_employees(status="Active")
        items = []
        for e in emps:
            label = f"{e.emp_code} - {e.full_name} ({e.department})"
            self.active_emp_map[label] = e
            items.append(label)
        self.proc_emp_combo["values"] = items
        if items:
            self.proc_emp_combo.current(0)
            self._on_select_proc_employee()

    def _on_select_proc_employee(self, event=None):
        label = self.proc_emp_var.get()
        emp = self.active_emp_map.get(label)
        if emp:
            self.proc_basic_var.set(f"{emp.basic_salary:.2f}")
            self._calculate_payroll_preview()

    def _build_payslip_from_inputs(self):
        label = self.proc_emp_var.get()
        emp = self.active_emp_map.get(label)
        if not emp:
            raise ValidationError("Please select an active employee.")
        pay_month = validate_pay_month(self.proc_month_var.get())

        allowances = AllowancePackage(
            housing=validate_positive_float(self.allow_vars["housing"].get(), "Housing Allowance"),
            transport=validate_positive_float(self.allow_vars["transport"].get(), "Transport Allowance"),
            medical=validate_positive_float(self.allow_vars["medical"].get(), "Medical Allowance"),
            responsibility=validate_positive_float(self.allow_vars["responsibility"].get(), "Responsibility Allowance"),
            overtime_pay=validate_positive_float(self.allow_vars["overtime_pay"].get(), "Overtime Pay"),
            bonus=validate_positive_float(self.allow_vars["bonus"].get(), "Bonuses"),
            other_benefits=validate_positive_float(self.allow_vars["other_benefits"].get(), "Other Benefits"),
        )

        manual_ded = DeductionPackage(
            income_tax=validate_positive_float(self.ded_vars["income_tax"].get(), "Income Tax"),
            pension=validate_positive_float(self.ded_vars["pension"].get(), "Pension"),
            social_security=validate_positive_float(self.ded_vars["social_security"].get(), "Social Security"),
            loan_deduction=validate_positive_float(self.ded_vars["loan_deduction"].get(), "Loan Deduction"),
            salary_advance=validate_positive_float(self.ded_vars["salary_advance"].get(), "Salary Advance"),
            absenteeism=validate_positive_float(self.ded_vars["absenteeism"].get(), "Absenteeism Deduction"),
            other_deductions=validate_positive_float(self.ded_vars["other_deductions"].get(), "Other Deductions"),
        )

        payslip = self.calculator.compute_payslip(
            employee=emp,
            pay_month=pay_month,
            allowances=allowances,
            manual_deductions=manual_ded,
            override_statutory=self.override_stat_var.get(),
            adjustment_notes=self.proc_notes_var.get().strip(),
        )

        if not self.override_stat_var.get():
            self.ded_vars["income_tax"].set(f"{payslip.deductions.income_tax:.2f}")
            self.ded_vars["pension"].set(f"{payslip.deductions.pension:.2f}")
            self.ded_vars["social_security"].set(f"{payslip.deductions.social_security:.2f}")

        return payslip

    def _calculate_payroll_preview(self):
        try:
            ps = self._build_payslip_from_inputs()
            summary = (
                f"EMPLOYEE: {ps.emp_code} - {ps.full_name}\n"
                f"PERIOD  : {ps.pay_month}\n"
                f"{'-'*40}\n"
                f"Basic Salary       : KES {ps.basic_salary:>12,.2f}\n"
                f"Total Allowances   : KES {ps.total_allowances:>12,.2f}\n"
                f"GROSS SALARY       : KES {ps.gross_salary:>12,.2f}\n"
                f"{'-'*40}\n"
                f"Income Tax (PAYE)  : KES {ps.deductions.income_tax:>12,.2f}\n"
                f"Pension Deduction  : KES {ps.deductions.pension:>12,.2f}\n"
                f"Social Security    : KES {ps.deductions.social_security:>12,.2f}\n"
                f"Loan / Advance     : KES {(ps.deductions.loan_deduction + ps.deductions.salary_advance):>12,.2f}\n"
                f"Absenteeism / Other: KES {(ps.deductions.absenteeism + ps.deductions.other_deductions):>12,.2f}\n"
                f"TOTAL DEDUCTIONS   : KES {ps.total_deductions:>12,.2f}\n"
                f"{'='*40}\n"
                f"NET SALARY PAYABLE : KES {ps.net_salary:>12,.2f}\n"
                f"{'='*40}\n"
                f"Employer Pension   : KES {ps.employer_pension:>12,.2f}\n"
                f"Employer Soc. Sec. : KES {ps.employer_social_security:>12,.2f}\n"
                f"Total Employer Cost: KES {(ps.gross_salary + ps.total_employer_contribution):>12,.2f}\n"
            )
            self.preview_text.delete("1.0", tk.END)
            self.preview_text.insert("1.0", summary)
        except ValidationError as ve:
            messagebox.showerror("Input Validation Error", str(ve))

    def _save_processed_payroll(self):
        try:
            ps = self._build_payslip_from_inputs()
            if ps.net_salary < 0:
                if not messagebox.askyesno("Negative Net Pay Warning", "Total deductions exceed gross salary. Continue saving?"):
                    return
            self.repo.save_payroll_record(ps, self.current_user)
            self._calculate_payroll_preview()
            self._load_payroll_history_table()
            messagebox.showinfo("Payroll Processed", f"Payroll for {ps.full_name} ({ps.pay_month}) saved and queued for approval.")
        except ValidationError as ve:
            messagebox.showerror("Validation Error", str(ve))
        except Exception as ex:
            messagebox.showerror("Error", str(ex))

    # =========================================================================
    # TAB 4: PAYROLL HISTORY, APPROVAL & PAYSLIPS (Section E)
    # =========================================================================
    def _build_payroll_history_tab(self):
        container = ttk.Frame(self.tab_history, padding=12)
        container.pack(fill="both", expand=True)

        bar = ttk.Frame(container)
        bar.pack(fill="x", pady=(0, 10))

        ttk.Label(bar, text="Month (YYYY-MM):").pack(side="left")
        self.hist_month_var = tk.StringVar()
        ttk.Entry(bar, textvariable=self.hist_month_var, width=12).pack(side="left", padx=4)

        ttk.Label(bar, text="Employee:").pack(side="left", padx=(8, 2))
        self.hist_emp_var = tk.StringVar()
        ttk.Entry(bar, textvariable=self.hist_emp_var, width=18).pack(side="left", padx=4)

        ttk.Label(bar, text="Status:").pack(side="left", padx=(8, 2))
        self.hist_status_var = tk.StringVar(value="All")
        ttk.Combobox(bar, textvariable=self.hist_status_var, values=["All", "Pending Approval", "Approved", "Paid"], width=16, state="readonly").pack(side="left", padx=4)

        ttk.Button(bar, text="Search", command=self._load_payroll_history_table).pack(side="left", padx=6)

        ttk.Button(bar, text="View / Export Payslip", style="Primary.TButton", command=self._view_or_export_payslip).pack(side="right", padx=4)
        if self.current_user.can("APPROVE_PAYROLL"):
            ttk.Button(bar, text="Mark as Paid", command=lambda: self._change_selected_payroll_status("Paid")).pack(side="right", padx=4)
            ttk.Button(bar, text="Approve Selected", command=lambda: self._change_selected_payroll_status("Approved")).pack(side="right", padx=4)

        cols = ("payroll_id", "pay_month", "emp_code", "full_name", "department", "basic", "allowances", "gross", "tax", "deductions", "net", "status")
        self.hist_tree = ttk.Treeview(container, columns=cols, show="headings")
        for c, h, w in [
            ("payroll_id", "ID", 45),
            ("pay_month", "Month", 80),
            ("emp_code", "Emp ID", 75),
            ("full_name", "Employee Name", 155),
            ("department", "Department", 105),
            ("basic", "Basic", 90),
            ("allowances", "Allowances", 90),
            ("gross", "Gross", 95),
            ("tax", "PAYE Tax", 85),
            ("deductions", "Deductions", 90),
            ("net", "Net Pay", 95),
            ("status", "Status", 115),
        ]:
            self.hist_tree.heading(c, text=h)
            self.hist_tree.column(c, width=w)
        self.hist_tree.pack(fill="both", expand=True)
        self._load_payroll_history_table()

    def _load_payroll_history_table(self):
        for item in self.hist_tree.get_children():
            self.hist_tree.delete(item)
        self.payroll_cache = {}
        records = self.repo.get_payroll_records(
            pay_month=self.hist_month_var.get(),
            emp_search=self.hist_emp_var.get(),
            status=self.hist_status_var.get(),
        )
        for r in records:
            self.payroll_cache[r["payroll_id"]] = r
            self.hist_tree.insert("", "end", values=(
                r["payroll_id"], r["pay_month"], r["emp_code"], r["full_name"], r["department"],
                f"{r['basic_salary']:,.2f}", f"{r['total_allowances']:,.2f}",
                f"{r['gross_salary']:,.2f}", f"{r['income_tax']:,.2f}",
                f"{r['total_deductions']:,.2f}", f"{r['net_salary']:,.2f}", r["status"],
            ))

    def _change_selected_payroll_status(self, target_status: str):
        sel = self.hist_tree.selection()
        if not sel:
            messagebox.showwarning("Select Record", "Please select a payroll record first.")
            return
        pid = int(self.hist_tree.item(sel[0])["values"][0])
        self.repo.update_payroll_status(pid, target_status, self.current_user)
        self._load_payroll_history_table()
        messagebox.showinfo("Updated", f"Payroll record #{pid} marked as '{target_status}'.")

    def _view_or_export_payslip(self):
        sel = self.hist_tree.selection()
        if not sel:
            messagebox.showwarning("Select Record", "Please select a payroll record to generate a payslip.")
            return
        pid = int(self.hist_tree.item(sel[0])["values"][0])
        rec = self.payroll_cache.get(pid)
        if not rec:
            return

        win = tk.Toplevel(self)
        win.title(f"Payslip - {rec['emp_code']} ({rec['pay_month']})")
        win.geometry("620x620")

        txt = tk.Text(win, font=("Consolas", 10), padx=12, pady=12)
        txt.pack(fill="both", expand=True)
        txt.insert("1.0", self.exporter.format_payslip_text(rec))
        txt.configure(state="disabled")

        def export_file():
            path = self.exporter.export_payslip_file(rec)
            self.db.log_audit(self.current_user.username, self.current_user.role, "EXPORT_PAYSLIP", f"Exported payslip {path}")
            messagebox.showinfo("Payslip Exported", f"Payslip saved to:\n{path}")

        ttk.Button(win, text="Export Printable Payslip File (PDF/TXT)", style="Primary.TButton", command=export_file).pack(pady=10)

    # =========================================================================
    # TAB 5: PAYROLL REPORTS (Section F: All 8 required report types)
    # =========================================================================
    def _build_reports_tab(self):
        container = ttk.Frame(self.tab_reports, padding=15)
        container.pack(fill="both", expand=True)

        bar = ttk.Frame(container)
        bar.pack(fill="x", pady=(0, 12))

        ttk.Label(bar, text="Report Type:").pack(side="left")
        self.rep_type_var = tk.StringVar(value="Employee Payroll Report")
        report_types = [
            "Employee Payroll Report",
            "Departmental Salary Report",
            "Monthly Payroll Summary",
            "Gross Salary Report",
            "Net Salary Report",
            "Tax Deduction Report",
            "Pension Contribution Report",
            "Annual Payroll Report",
        ]
        ttk.Combobox(bar, textvariable=self.rep_type_var, values=report_types, width=28, state="readonly").pack(side="left", padx=6)

        ttk.Label(bar, text="Period Filter (YYYY-MM or YYYY):").pack(side="left", padx=(10, 4))
        self.rep_period_var = tk.StringVar(value=datetime.now().strftime("%Y"))
        ttk.Entry(bar, textvariable=self.rep_period_var, width=14).pack(side="left", padx=4)

        ttk.Button(bar, text="Generate Report", style="Primary.TButton", command=self._generate_report_view).pack(side="left", padx=8)
        ttk.Button(bar, text="Export Report (Excel/CSV)", command=self._export_current_report).pack(side="right", padx=4)

        self.rep_tree_frame = ttk.Frame(container)
        self.rep_tree_frame.pack(fill="both", expand=True)
        self.current_report_data = ("Report", [], [])
        self._generate_report_view()

    def _generate_report_view(self):
        for w in self.rep_tree_frame.winfo_children():
            w.destroy()

        rtype = self.rep_type_var.get()
        period = self.rep_period_var.get().strip()
        records = self.repo.get_payroll_records(pay_month=period)

        headers = []
        rows = []

        if rtype == "Employee Payroll Report":
            headers = ["Month", "Emp ID", "Full Name", "Department", "Basic", "Allowances", "Gross", "Deductions", "Net Pay", "Status"]
            rows = [
                [r["pay_month"], r["emp_code"], r["full_name"], r["department"], r["basic_salary"], r["total_allowances"], r["gross_salary"], r["total_deductions"], r["net_salary"], r["status"]]
                for r in records
            ]
        elif rtype == "Departmental Salary Report":
            headers = ["Department", "Payslips Count", "Total Basic", "Total Allowances", "Total Gross", "Total Deductions", "Total Net Pay"]
            grouped = {}
            for r in records:
                d = r["department"]
                grouped.setdefault(d, [0, 0.0, 0.0, 0.0, 0.0, 0.0])
                grouped[d][0] += 1
                grouped[d][1] += r["basic_salary"]
                grouped[d][2] += r["total_allowances"]
                grouped[d][3] += r["gross_salary"]
                grouped[d][4] += r["total_deductions"]
                grouped[d][5] += r["net_salary"]
            rows = [[dept, v[0], round(v[1], 2), round(v[2], 2), round(v[3], 2), round(v[4], 2), round(v[5], 2)] for dept, v in sorted(grouped.items())]
        elif rtype == "Monthly Payroll Summary":
            headers = ["Pay Month", "Employees Paid", "Total Gross", "Total PAYE Tax", "Total Deductions", "Total Net Salary", "Employer Contributions"]
            grouped = {}
            for r in records:
                m = r["pay_month"]
                grouped.setdefault(m, [0, 0.0, 0.0, 0.0, 0.0, 0.0])
                grouped[m][0] += 1
                grouped[m][1] += r["gross_salary"]
                grouped[m][2] += r["income_tax"]
                grouped[m][3] += r["total_deductions"]
                grouped[m][4] += r["net_salary"]
                grouped[m][5] += r["total_employer_contribution"]
            rows = [[m, v[0], round(v[1], 2), round(v[2], 2), round(v[3], 2), round(v[4], 2), round(v[5], 2)] for m, v in sorted(grouped.items(), reverse=True)]
        elif rtype == "Gross Salary Report":
            headers = ["Month", "Emp ID", "Full Name", "Department", "Basic Salary", "Total Allowances", "Gross Salary"]
            rows = [[r["pay_month"], r["emp_code"], r["full_name"], r["department"], r["basic_salary"], r["total_allowances"], r["gross_salary"]] for r in records]
        elif rtype == "Net Salary Report":
            headers = ["Month", "Emp ID", "Full Name", "Bank Name", "Account Number", "Net Salary Payable", "Status"]
            rows = [[r["pay_month"], r["emp_code"], r["full_name"], r["bank_name"], r["bank_account"], r["net_salary"], r["status"]] for r in records]
        elif rtype == "Tax Deduction Report":
            headers = ["Month", "Emp ID", "Full Name", "Gross Salary", "Pension", "Social Security", "Income Tax (PAYE)"]
            rows = [[r["pay_month"], r["emp_code"], r["full_name"], r["gross_salary"], r["pension_deduction"], r["social_security_deduction"], r["income_tax"]] for r in records]
        elif rtype == "Pension Contribution Report":
            headers = ["Month", "Emp ID", "Full Name", "Basic Salary", "Employee Pension", "Employer Pension", "Total Pension"]
            rows = [[r["pay_month"], r["emp_code"], r["full_name"], r["basic_salary"], r["pension_deduction"], r["employer_pension"], round(r["pension_deduction"] + r["employer_pension"], 2)] for r in records]
        elif rtype == "Annual Payroll Report":
            headers = ["Year", "Total Payslips", "Annual Gross Salary", "Annual Income Tax", "Annual Deductions", "Annual Net Salary", "Annual Employer Contributions"]
            grouped = {}
            for r in records:
                yr = r["pay_month"][:4]
                grouped.setdefault(yr, [0, 0.0, 0.0, 0.0, 0.0, 0.0])
                grouped[yr][0] += 1
                grouped[yr][1] += r["gross_salary"]
                grouped[yr][2] += r["income_tax"]
                grouped[yr][3] += r["total_deductions"]
                grouped[yr][4] += r["net_salary"]
                grouped[yr][5] += r["total_employer_contribution"]
            rows = [[yr, v[0], round(v[1], 2), round(v[2], 2), round(v[3], 2), round(v[4], 2), round(v[5], 2)] for yr, v in sorted(grouped.items(), reverse=True)]

        self.current_report_data = (rtype, headers, rows)

        tree = ttk.Treeview(self.rep_tree_frame, columns=headers, show="headings")
        for h in headers:
            tree.heading(h, text=h)
            tree.column(h, width=130)
        tree.pack(fill="both", expand=True)

        for row in rows:
            formatted = [f"{val:,.2f}" if isinstance(val, float) else val for val in row]
            tree.insert("", "end", values=formatted)

    def _export_current_report(self):
        title, headers, rows = self.current_report_data
        if not rows:
            messagebox.showwarning("No Data", "No report records available to export.")
            return
        path = self.exporter.export_report(title, headers, rows)
        self.db.log_audit(self.current_user.username, self.current_user.role, "EXPORT_REPORT", f"Exported {title} to {path}")
        messagebox.showinfo("Report Exported", f"Report successfully saved to:\n{path}")

    # =========================================================================
    # TAB 6: CONFIGURABLE TAX & STATUTORY SETTINGS (Section C)
    # =========================================================================
    def _build_tax_config_tab(self):
        container = ttk.Frame(self.tab_tax, padding=15)
        container.pack(fill="both", expand=True)
        container.columnconfigure(0, weight=1)
        container.columnconfigure(1, weight=1)

        left = ttk.LabelFrame(container, text="Progressive Income Tax Brackets (PAYE)", padding=12)
        left.grid(row=0, column=0, sticky="nsew", padx=6)

        tbar = ttk.Frame(left)
        tbar.pack(fill="x", pady=(0, 8))
        ttk.Button(tbar, text="+ Add Bracket", command=lambda: self._open_bracket_dialog(None)).pack(side="left", padx=2)
        ttk.Button(tbar, text="Edit Selected", command=self._edit_selected_bracket).pack(side="left", padx=2)
        ttk.Button(tbar, text="Delete Selected", command=self._delete_selected_bracket).pack(side="left", padx=2)

        cols = ("id", "order", "lower", "upper", "rate", "desc")
        self.tax_tree = ttk.Treeview(left, columns=cols, show="headings", height=14)
        for c, h, w in [
            ("id", "ID", 40),
            ("order", "Band", 50),
            ("lower", "Lower Limit", 95),
            ("upper", "Upper Limit", 95),
            ("rate", "Rate %", 65),
            ("desc", "Description", 170),
        ]:
            self.tax_tree.heading(c, text=h)
            self.tax_tree.column(c, width=w)
        self.tax_tree.pack(fill="both", expand=True)

        right = ttk.LabelFrame(container, text="Statutory Rates & Tax Reliefs", padding=12)
        right.grid(row=0, column=1, sticky="nsew", padx=6)

        sbar = ttk.Frame(right)
        sbar.pack(fill="x", pady=(0, 8))
        ttk.Button(sbar, text="Edit Selected Setting", style="Primary.TButton", command=self._edit_selected_statutory).pack(side="left")

        scols = ("key", "name", "val", "unit", "desc")
        self.stat_tree = ttk.Treeview(right, columns=scols, show="headings", height=14)
        for c, h, w in [
            ("key", "Key", 120),
            ("name", "Parameter Name", 180),
            ("val", "Value", 75),
            ("unit", "Unit", 50),
            ("desc", "Description", 200),
        ]:
            self.stat_tree.heading(c, text=h)
            self.stat_tree.column(c, width=w)
        self.stat_tree.pack(fill="both", expand=True)

        self._load_tax_and_statutory_tables()

    def _load_tax_and_statutory_tables(self):
        for i in self.tax_tree.get_children():
            self.tax_tree.delete(i)
        for b in self.repo.get_tax_brackets():
            upper = f"{b['upper_limit']:,.2f}" if b["upper_limit"] is not None else "Unlimited"
            self.tax_tree.insert("", "end", values=(b["bracket_id"], b["band_order"], f"{b['lower_limit']:,.2f}", upper, f"{b['rate_percent']}%", b["description"]))

        for i in self.stat_tree.get_children():
            self.stat_tree.delete(i)
        for s in self.repo.get_statutory_settings_list():
            self.stat_tree.insert("", "end", values=(s["setting_key"], s["setting_name"], s["setting_value"], s["unit"], s["description"]))

    def _edit_selected_bracket(self):
        sel = self.tax_tree.selection()
        if not sel:
            messagebox.showwarning("Select Band", "Select a tax bracket first.")
            return
        bid = int(self.tax_tree.item(sel[0])["values"][0])
        bracket = next((b for b in self.repo.get_tax_brackets() if b["bracket_id"] == bid), None)
        self._open_bracket_dialog(bracket)

    def _delete_selected_bracket(self):
        sel = self.tax_tree.selection()
        if not sel:
            return
        bid = int(self.tax_tree.item(sel[0])["values"][0])
        if messagebox.askyesno("Confirm", "Delete selected tax bracket?"):
            self.repo.delete_tax_bracket(bid, self.current_user)
            self._load_tax_and_statutory_tables()

    def _open_bracket_dialog(self, bracket=None):
        win = tk.Toplevel(self)
        win.title("Tax Bracket Configuration")
        win.geometry("380x290")
        frm = ttk.Frame(win, padding=18)
        frm.pack(fill="both", expand=True)

        v_order = tk.StringVar(value=str(bracket["band_order"]) if bracket else "6")
        v_lower = tk.StringVar(value=str(bracket["lower_limit"]) if bracket else "0")
        v_upper = tk.StringVar(value=str(bracket["upper_limit"]) if (bracket and bracket["upper_limit"] is not None) else "")
        v_rate = tk.StringVar(value=str(bracket["rate_percent"]) if bracket else "10")
        v_desc = tk.StringVar(value=bracket["description"] if bracket else "Custom tax band")

        for idx, (lbl, var) in enumerate([
            ("Band Order:", v_order),
            ("Lower Limit:", v_lower),
            ("Upper Limit (blank = unlimited):", v_upper),
            ("Tax Rate (%):", v_rate),
            ("Description:", v_desc),
        ]):
            ttk.Label(frm, text=lbl).grid(row=idx, column=0, sticky="w", pady=5)
            ttk.Entry(frm, textvariable=var, width=22).grid(row=idx, column=1, pady=5)

        def save():
            try:
                order = int(validate_positive_float(v_order.get(), "Band Order", allow_zero=False))
                lower = validate_positive_float(v_lower.get(), "Lower Limit")
                upper = validate_positive_float(v_upper.get(), "Upper Limit") if v_upper.get().strip() else None
                rate = validate_positive_float(v_rate.get(), "Tax Rate")
                desc = validate_non_empty(v_desc.get(), "Description")
                self.repo.save_tax_bracket(bracket["bracket_id"] if bracket else None, order, lower, upper, rate, desc, self.current_user)
                self._load_tax_and_statutory_tables()
                win.destroy()
            except Exception as ex:
                messagebox.showerror("Validation Error", str(ex))

        ttk.Button(frm, text="Save Bracket", style="Primary.TButton", command=save).grid(row=6, column=0, columnspan=2, pady=12)

    def _edit_selected_statutory(self):
        sel = self.stat_tree.selection()
        if not sel:
            messagebox.showwarning("Select Setting", "Select a statutory parameter first.")
            return
        vals = self.stat_tree.item(sel[0])["values"]
        key, name, current_val, unit = vals[0], vals[1], vals[2], vals[3]

        win = tk.Toplevel(self)
        win.title(f"Edit {name}")
        win.geometry("360x170")
        frm = ttk.Frame(win, padding=18)
        frm.pack(fill="both", expand=True)

        ttk.Label(frm, text=f"{name} ({unit}):").pack(anchor="w")
        v_val = tk.StringVar(value=str(current_val))
        ttk.Entry(frm, textvariable=v_val, width=28).pack(pady=8)

        def save():
            try:
                num = validate_positive_float(v_val.get(), name)
                self.repo.update_statutory_setting(key, num, self.current_user)
                self._load_tax_and_statutory_tables()
                win.destroy()
            except Exception as ex:
                messagebox.showerror("Error", str(ex))

        ttk.Button(frm, text="Save Setting", style="Primary.TButton", command=save).pack(pady=6)

    # =========================================================================
    # TAB 7: SECURITY, USERS, AUDIT TRAILS & DATABASE BACKUP (Section G)
    # =========================================================================
    def _build_security_tab(self):
        container = ttk.Frame(self.tab_security, padding=15)
        container.pack(fill="both", expand=True)
        container.columnconfigure(0, weight=1)
        container.columnconfigure(1, weight=1)

        left = ttk.LabelFrame(container, text="System User Accounts & Database Backup", padding=12)
        left.grid(row=0, column=0, sticky="nsew", padx=6)

        ubar = ttk.Frame(left)
        ubar.pack(fill="x", pady=(0, 8))
        if self.current_user.can("MANAGE_USERS"):
            ttk.Button(ubar, text="+ New System User", style="Primary.TButton", command=self._open_create_user_dialog).pack(side="left", padx=2)
            ttk.Button(ubar, text="Toggle Active", command=self._toggle_selected_user).pack(side="left", padx=2)
        if self.current_user.can("BACKUP_DB"):
            ttk.Button(ubar, text="Backup Database", command=self._backup_db).pack(side="right", padx=2)
            ttk.Button(ubar, text="Restore DB", command=self._restore_db).pack(side="right", padx=2)

        ucols = ("id", "username", "full_name", "role", "status")
        self.user_tree = ttk.Treeview(left, columns=ucols, show="headings", height=14)
        for c, h, w in [("id", "ID", 40), ("username", "Username", 100), ("full_name", "Full Name", 170), ("role", "Role", 120), ("status", "Status", 75)]:
            self.user_tree.heading(c, text=h)
            self.user_tree.column(c, width=w)
        self.user_tree.pack(fill="both", expand=True)

        right = ttk.LabelFrame(container, text="Payroll Security Audit Trail", padding=12)
        right.grid(row=0, column=1, sticky="nsew", padx=6)

        abar = ttk.Frame(right)
        abar.pack(fill="x", pady=(0, 8))
        ttk.Button(abar, text="Refresh Audit Logs", command=self._load_security_tables).pack(side="left")

        acols = ("time", "user", "role", "action", "details")
        self.audit_tree = ttk.Treeview(right, columns=acols, show="headings", height=14)
        for c, h, w in [("time", "Timestamp", 130), ("user", "User", 85), ("role", "Role", 105), ("action", "Action", 120), ("details", "Details", 210)]:
            self.audit_tree.heading(c, text=h)
            self.audit_tree.column(c, width=w)
        self.audit_tree.pack(fill="both", expand=True)

        self._load_security_tables()

    def _load_security_tables(self):
        for i in self.user_tree.get_children():
            self.user_tree.delete(i)
        for u in self.repo.get_all_users():
            self.user_tree.insert("", "end", values=(u["user_id"], u["username"], u["full_name"], u["role"], "Active" if u["is_active"] else "Disabled"))

        for i in self.audit_tree.get_children():
            self.audit_tree.delete(i)
        for log in self.repo.get_audit_logs():
            self.audit_tree.insert("", "end", values=(log["timestamp"], log["username"], log["role"], log["action"], log["details"]))

    def _open_create_user_dialog(self):
        win = tk.Toplevel(self)
        win.title("Create System Account")
        win.geometry("380x270")
        frm = ttk.Frame(win, padding=18)
        frm.pack(fill="both", expand=True)

        v_user = tk.StringVar()
        v_name = tk.StringVar()
        v_pwd = tk.StringVar()
        v_role = tk.StringVar(value="PAYROLL_OFFICER")

        ttk.Label(frm, text="Username:").grid(row=0, column=0, sticky="w", pady=5)
        ttk.Entry(frm, textvariable=v_user, width=24).grid(row=0, column=1, pady=5)
        ttk.Label(frm, text="Full Name:").grid(row=1, column=0, sticky="w", pady=5)
        ttk.Entry(frm, textvariable=v_name, width=24).grid(row=1, column=1, pady=5)
        ttk.Label(frm, text="Initial Password:").grid(row=2, column=0, sticky="w", pady=5)
        ttk.Entry(frm, textvariable=v_pwd, show="*", width=24).grid(row=2, column=1, pady=5)
        ttk.Label(frm, text="Account Role:").grid(row=3, column=0, sticky="w", pady=5)
        ttk.Combobox(frm, textvariable=v_role, values=["HR_ADMIN", "PAYROLL_OFFICER", "MANAGER"], state="readonly", width=21).grid(row=3, column=1, pady=5)

        def save():
            try:
                self.repo.create_user(
                    validate_non_empty(v_user.get(), "Username"),
                    validate_non_empty(v_name.get(), "Full Name"),
                    v_pwd.get(),
                    v_role.get(),
                    self.current_user,
                )
                self._load_security_tables()
                win.destroy()
            except Exception as ex:
                messagebox.showerror("Error", str(ex))

        ttk.Button(frm, text="Create Account", style="Primary.TButton", command=save).grid(row=4, column=0, columnspan=2, pady=14)

    def _toggle_selected_user(self):
        sel = self.user_tree.selection()
        if not sel:
            return
        vals = self.user_tree.item(sel[0])["values"]
        uid, status_str = int(vals[0]), vals[4]
        if uid == self.current_user.user_id:
            messagebox.showwarning("Action Denied", "You cannot disable your own active session.")
            return
        new_active = 0 if status_str == "Active" else 1
        self.repo.toggle_user_status(uid, new_active, self.current_user)
        self._load_security_tables()

    def _backup_db(self):
        try:
            path = self.db.backup_database("backups")
            self.db.log_audit(self.current_user.username, self.current_user.role, "DB_BACKUP", f"Created backup {path}")
            self._load_security_tables()
            messagebox.showinfo("Backup Successful", f"Database backup saved to:\n{path}")
        except Exception as ex:
            messagebox.showerror("Backup Failed", str(ex))

    def _restore_db(self):
        file_path = filedialog.askopenfilename(title="Select SQLite Backup File", initialdir="backups", filetypes=[("SQLite DB", "*.db")])
        if not file_path:
            return
        if messagebox.askyesno("Confirm Restore", "Restoring will overwrite current database records. Continue?"):
            try:
                self.db.restore_database(file_path)
                self.db.log_audit(self.current_user.username, self.current_user.role, "DB_RESTORE", f"Restored from {file_path}")
                messagebox.showinfo("Restore Complete", "Database restored successfully. Please refresh views.")
            except Exception as ex:
                messagebox.showerror("Restore Failed", str(ex))
