from datetime import date
import tkinter as tk
from tkinter import messagebox, ttk
import requests

DEFAULT_BASE_URL = "http://127.0.0.1:8000"

BG_MAIN = "#0f172a"
BG_CARD = "#1e293b"
BG_INPUT = "#0b1220"
BORDER_COLOR = "#334155"
FG_TEXT = "#f8fafc"
FG_MUTED = "#94a3b8"
ACCENT = "#38bdf8"
ACCENT_HOVER = "#0284c7"
SUCCESS_BG = "#166534"
SUCCESS_FG = "#dcfce7"
DANGER = "#ef4444"


class EmployeeAdminApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("EMS Admin Studio — Django API + Tkinter")
        self.root.geometry("1200x770")
        self.root.minsize(1020, 660)
        self.root.configure(bg=BG_MAIN)

        self.base_url = DEFAULT_BASE_URL
        self.auth = None
        self.records_by_id = {}
        self.selected_emp_id = None

        self._setup_styles()
        self._build_header()
        self._build_workspace()

    def _setup_styles(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")

        style.configure(".", background=BG_MAIN, foreground=FG_TEXT, font=("Segoe UI", 10))
        style.configure(
            "TEntry",
            fieldbackground=BG_INPUT,
            foreground=FG_TEXT,
            insertcolor=FG_TEXT,
            bordercolor=BORDER_COLOR,
            lightcolor=BORDER_COLOR,
            darkcolor=BORDER_COLOR,
            padding=(8, 5),
        )
        style.map("TEntry", bordercolor=[("focus", ACCENT)])

        style.configure(
            "TCombobox",
            fieldbackground=BG_INPUT,
            foreground=FG_TEXT,
            insertcolor=FG_TEXT,
            selectbackground=BG_INPUT,
            selectforeground=FG_TEXT,
            bordercolor=BORDER_COLOR,
            arrowcolor=FG_TEXT,
            padding=(6, 4),
        )
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", BG_INPUT)],
            foreground=[("readonly", FG_TEXT)],
            bordercolor=[("focus", ACCENT)],
        )

        style.configure(
            "Primary.TButton",
            background=ACCENT,
            foreground="#041322",
            font=("Segoe UI", 9, "bold"),
            padding=(12, 6),
            borderwidth=0,
        )
        style.map("Primary.TButton", background=[("active", ACCENT_HOVER)])

        style.configure(
            "Success.TButton",
            background=SUCCESS_BG,
            foreground=SUCCESS_FG,
            font=("Segoe UI", 9, "bold"),
            padding=(12, 6),
            borderwidth=0,
        )
        style.map("Success.TButton", background=[("active", "#15803d")])

        style.configure(
            "Secondary.TButton",
            background="#334155",
            foreground=FG_TEXT,
            font=("Segoe UI", 9),
            padding=(10, 6),
            borderwidth=0,
        )
        style.map("Secondary.TButton", background=[("active", "#475569")])

        style.configure(
            "Danger.TButton",
            background="#7f1d1d",
            foreground="#fecaca",
            font=("Segoe UI", 9, "bold"),
            padding=(10, 6),
            borderwidth=0,
        )
        style.map("Danger.TButton", background=[("active", DANGER)])

        style.configure(
            "Treeview",
            background=BG_INPUT,
            foreground=FG_TEXT,
            fieldbackground=BG_INPUT,
            bordercolor=BORDER_COLOR,
            rowheight=28,
            font=("Segoe UI", 9),
        )
        style.configure(
            "Treeview.Heading",
            background="#162033",
            foreground=ACCENT,
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            padding=(6, 6),
        )
        style.map(
            "Treeview",
            background=[("selected", "#1d4ed8")],
            foreground=[("selected", "#ffffff")],
        )

    def _headers(self):
        return {"Content-Type": "application/json"}

    def _parse_json(self, resp: requests.Response):
        if not resp.content:
            return {}
        try:
            return resp.json()
        except ValueError:
            snippet = (resp.text or "").strip().replace("\n", " ")[:180]
            raise ValueError(f"Invalid JSON response (HTTP {resp.status_code}): {snippet or 'Empty body'}")

    def _build_header(self):
        top_outer = tk.Frame(self.root, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1)
        top_outer.pack(fill="x", padx=16, pady=(12, 8))

        title_row = tk.Frame(top_outer, bg=BG_CARD)
        title_row.pack(fill="x", padx=14, pady=(10, 6))

        tk.Label(
            title_row,
            text="Employee Management System",
            bg=BG_CARD,
            fg=FG_TEXT,
            font=("Segoe UI", 14, "bold"),
        ).pack(side="left")
        tk.Label(
            title_row,
            text="  •  Tkinter Admin Console connected to Django REST API",
            bg=BG_CARD,
            fg=FG_MUTED,
            font=("Segoe UI", 9),
        ).pack(side="left", pady=(3, 0))

        self.status_badge = tk.Label(
            title_row,
            text="● Disconnected",
            bg="#2a1215",
            fg="#f87171",
            font=("Segoe UI", 9, "bold"),
            padx=10,
            pady=3,
        )
        self.status_badge.pack(side="right")

        conn_row = tk.Frame(top_outer, bg=BG_CARD)
        conn_row.pack(fill="x", padx=14, pady=(2, 10))

        tk.Label(conn_row, text="Username", bg=BG_CARD, fg=FG_MUTED, font=("Segoe UI", 9)).pack(side="left")
        self.user_var = tk.StringVar()
        ttk.Entry(conn_row, textvariable=self.user_var, width=22).pack(side="left", padx=(6, 14))

        tk.Label(conn_row, text="Password", bg=BG_CARD, fg=FG_MUTED, font=("Segoe UI", 9)).pack(side="left")
        self.pass_var = tk.StringVar()
        ttk.Entry(conn_row, textvariable=self.pass_var, show="*", width=22).pack(side="left", padx=(6, 14))

        ttk.Button(conn_row, text="Connect & Sync", style="Primary.TButton", command=self.connect_and_load).pack(
            side="left"
        )

    def _build_workspace(self):
        body = tk.Frame(self.root, bg=BG_MAIN)
        body.pack(fill="both", expand=True, padx=16, pady=(2, 14))

        left_card = tk.Frame(body, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1, width=380)
        left_card.pack(side="left", fill="y", padx=(0, 14))
        left_card.pack_propagate(False)

        tk.Label(
            left_card,
            text="Employee Form",
            bg=BG_CARD,
            fg=FG_TEXT,
            font=("Segoe UI", 12, "bold"),
        ).pack(anchor="w", padx=16, pady=(12, 2))
        tk.Label(
            left_card,
            text="Complete employee details below and click Add to save.",
            bg=BG_CARD,
            fg=FG_MUTED,
            font=("Segoe UI", 8),
        ).pack(anchor="w", padx=16, pady=(0, 8))

        form_grid = tk.Frame(left_card, bg=BG_CARD)
        form_grid.pack(fill="x", padx=16)

        self.code_var = tk.StringVar()
        self.fname_var = tk.StringVar()
        self.lname_var = tk.StringVar()
        self.email_var = tk.StringVar()
        self.phone_var = tk.StringVar()
        self.title_var = tk.StringVar()
        self.hired_var = tk.StringVar(value=date.today().isoformat())
        self.dept_var = tk.StringVar()
        self.status_var = tk.StringVar(value="ACTIVE")

        inputs = [
            ("Employee Code *", self.code_var, False),
            ("First Name *", self.fname_var, False),
            ("Last Name *", self.lname_var, False),
            ("Email *", self.email_var, False),
            ("Phone", self.phone_var, False),
            ("Job Title *", self.title_var, False),
            ("Date Hired *", self.hired_var, False),
        ]

        for row_idx, (label_text, var, is_secret) in enumerate(inputs):
            tk.Label(form_grid, text=label_text, bg=BG_CARD, fg=FG_TEXT, font=("Segoe UI", 9)).grid(
                row=row_idx, column=0, sticky="w", pady=4
            )
            entry_kwargs = {"textvariable": var, "width": 24}
            if is_secret:
                entry_kwargs["show"] = "*"
            ttk.Entry(form_grid, **entry_kwargs).grid(row=row_idx, column=1, sticky="ew", pady=4, padx=(10, 0))

        next_r = len(inputs)
        tk.Label(form_grid, text="Department *", bg=BG_CARD, fg=FG_TEXT, font=("Segoe UI", 9)).grid(
            row=next_r, column=0, sticky="w", pady=4
        )
        self.dept_combo = ttk.Combobox(form_grid, textvariable=self.dept_var, state="normal", width=22)
        self.dept_combo.grid(row=next_r, column=1, sticky="ew", pady=4, padx=(10, 0))

        next_r += 1
        tk.Label(form_grid, text="Status", bg=BG_CARD, fg=FG_TEXT, font=("Segoe UI", 9)).grid(
            row=next_r, column=0, sticky="w", pady=4
        )
        self.status_combo = ttk.Combobox(
            form_grid,
            textvariable=self.status_var,
            values=["ACTIVE", "ON_LEAVE", "INACTIVE"],
            state="readonly",
            width=22,
        )
        self.status_combo.grid(row=next_r, column=1, sticky="ew", pady=4, padx=(10, 0))

        form_grid.columnconfigure(1, weight=1)

        btn_row_1 = tk.Frame(left_card, bg=BG_CARD)
        btn_row_1.pack(fill="x", padx=16, pady=(14, 6))
        ttk.Button(btn_row_1, text="Add", style="Success.TButton", command=self.create_employee).pack(
            side="left", expand=True, fill="x", padx=(0, 4)
        )
        ttk.Button(btn_row_1, text="Update", style="Secondary.TButton", command=self.update_employee).pack(
            side="left", expand=True, fill="x", padx=4
        )
        ttk.Button(btn_row_1, text="Delete", style="Danger.TButton", command=self.delete_employee).pack(
            side="left", expand=True, fill="x", padx=(4, 0)
        )

        ttk.Button(left_card, text="Clear Form", style="Secondary.TButton", command=self.clear_form).pack(
            fill="x", padx=16, pady=(0, 12)
        )

        right_card = tk.Frame(body, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1)
        right_card.pack(side="right", fill="both", expand=True)

        top_bar = tk.Frame(right_card, bg=BG_CARD)
        top_bar.pack(fill="x", padx=16, pady=(14, 10))

        tk.Label(
            top_bar,
            text="Employee Directory",
            bg=BG_CARD,
            fg=FG_TEXT,
            font=("Segoe UI", 12, "bold"),
        ).pack(side="left")

        self.count_lbl = tk.Label(
            top_bar,
            text="0 records",
            bg="#162033",
            fg=ACCENT,
            font=("Segoe UI", 8, "bold"),
            padx=8,
            pady=2,
        )
        self.count_lbl.pack(side="left", padx=(10, 0))

        ttk.Button(top_bar, text="Refresh", style="Secondary.TButton", command=self.fetch_employees).pack(
            side="right", padx=(6, 0)
        )
        ttk.Button(top_bar, text="Search", style="Primary.TButton", command=self.fetch_employees).pack(side="right")

        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(top_bar, textvariable=self.search_var, width=26)
        search_entry.pack(side="right", padx=(0, 8))
        search_entry.bind("<Return>", lambda _e: self.fetch_employees())

        table_wrap = tk.Frame(right_card, bg=BG_INPUT)
        table_wrap.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        columns = ("id", "code", "name", "dept", "title", "status")
        self.tree = ttk.Treeview(table_wrap, columns=columns, show="headings", selectmode="browse")

        col_cfg = {
            "id": ("ID", 55, "center"),
            "code": ("Code", 95, "w"),
            "name": ("Full Name", 190, "w"),
            "dept": ("Department", 160, "w"),
            "title": ("Job Title", 160, "w"),
            "status": ("Status", 110, "center"),
        }
        for col, (heading, width, anchor) in col_cfg.items():
            self.tree.heading(col, text=heading, anchor=anchor)
            self.tree.column(col, width=width, anchor=anchor)

        y_scroll = ttk.Scrollbar(table_wrap, orient="vertical", command=self.tree.yview)
        x_scroll = ttk.Scrollbar(table_wrap, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")
        table_wrap.rowconfigure(0, weight=1)
        table_wrap.columnconfigure(0, weight=1)

        self.tree.bind("<<TreeviewSelect>>", self.on_row_select)

    def _set_status(self, connected: bool, text: str):
        if connected:
            self.status_badge.config(text=f"● {text}", bg="#0f291e", fg="#4ade80")
        else:
            self.status_badge.config(text=f"● {text}", bg="#2a1215", fg="#f87171")

    def _refresh_departments(self):
        if not self.auth:
            return
        try:
            resp = requests.get(f"{self.base_url}/api/meta/", auth=self.auth, timeout=8)
            if resp.status_code == 200:
                meta = self._parse_json(resp)
                dept_names = [d["name"] for d in meta.get("departments", [])]
                self.dept_combo["values"] = dept_names
        except (requests.RequestException, ValueError):
            pass

    def connect_and_load(self):
        username = self.user_var.get().strip()
        password = self.pass_var.get()
        if not username or not password:
            messagebox.showwarning("Missing Credentials", "Enter username and password.")
            return
        self.auth = (username, password)
        try:
            resp = requests.get(f"{self.base_url}/api/meta/", auth=self.auth, timeout=8)
            data = self._parse_json(resp)
            if resp.status_code != 200:
                self._set_status(False, "Auth Failed")
                messagebox.showerror("Connection Error", data.get("error", f"HTTP {resp.status_code}"))
                return
            dept_names = [d["name"] for d in data.get("departments", [])]
            self.dept_combo["values"] = dept_names
            self._set_status(True, f"Connected as {data.get('authenticated_user', username)}")
            self.fetch_employees()
        except requests.RequestException as exc:
            self._set_status(False, "Server Offline")
            messagebox.showerror("Network Error", str(exc))
        except ValueError as exc:
            self._set_status(False, "Response Error")
            messagebox.showerror("Network Error", str(exc))

    def fetch_employees(self):
        if not self.auth:
            messagebox.showinfo("Not Connected", "Connect using Username and Password first.")
            return
        params = {"q": self.search_var.get().strip()} if self.search_var.get().strip() else {}
        try:
            resp = requests.get(f"{self.base_url}/api/employees/", params=params, auth=self.auth, timeout=8)
            data = self._parse_json(resp)
            if resp.status_code != 200:
                messagebox.showerror("Error", data.get("error", f"Failed to load employees (HTTP {resp.status_code})"))
                return
            for row in self.tree.get_children():
                self.tree.delete(row)
            self.records_by_id.clear()
            employees = data.get("employees", [])
            for emp in employees:
                self.records_by_id[emp["id"]] = emp
                self.tree.insert(
                    "",
                    "end",
                    values=(
                        emp["id"],
                        emp["employee_code"],
                        emp["full_name"],
                        emp["department_name"],
                        emp["job_title"],
                        emp["status"],
                    ),
                )
            self.count_lbl.config(text=f"{len(employees)} records")
        except (requests.RequestException, ValueError) as exc:
            messagebox.showerror("Network Error", str(exc))

    def _gather_payload(self):
        dept_name = self.dept_var.get().strip()
        if not dept_name:
            messagebox.showwarning("Validation", "Please type or select a department.")
            return None
        return {
            "employee_code": self.code_var.get().strip(),
            "first_name": self.fname_var.get().strip(),
            "last_name": self.lname_var.get().strip(),
            "email": self.email_var.get().strip(),
            "phone": self.phone_var.get().strip(),
            "department_name": dept_name,
            "job_title": self.title_var.get().strip(),
            "date_hired": self.hired_var.get().strip(),
            "status": self.status_var.get().strip(),
        }

    def create_employee(self):
        if not self.auth:
            messagebox.showwarning("Not Connected", "Connect using Username and Password at the top first.")
            return
        payload = self._gather_payload()
        if not payload:
            return
        try:
            resp = requests.post(
                f"{self.base_url}/api/employees/",
                json=payload,
                headers=self._headers(),
                auth=self.auth,
                timeout=8,
            )
            data = self._parse_json(resp)
            if resp.status_code == 201:
                messagebox.showinfo("Success", "Employee added via Django API.")
                self.clear_form()
                self._refresh_departments()
                self.fetch_employees()
            else:
                messagebox.showerror("Add Failed", data.get("error", f"HTTP {resp.status_code}"))
        except (requests.RequestException, ValueError) as exc:
            messagebox.showerror("Network Error", str(exc))

    def update_employee(self):
        if not self.auth or not self.selected_emp_id:
            messagebox.showwarning("Select Record", "Connect and select an employee row to update.")
            return
        payload = self._gather_payload()
        if not payload:
            return
        try:
            resp = requests.put(
                f"{self.base_url}/api/employees/{self.selected_emp_id}/",
                json=payload,
                headers=self._headers(),
                auth=self.auth,
                timeout=8,
            )
            data = self._parse_json(resp)
            if resp.status_code == 200:
                messagebox.showinfo("Success", "Employee updated via Django API.")
                self._refresh_departments()
                self.fetch_employees()
            else:
                messagebox.showerror("Update Failed", data.get("error", f"HTTP {resp.status_code}"))
        except (requests.RequestException, ValueError) as exc:
            messagebox.showerror("Network Error", str(exc))

    def delete_employee(self):
        if not self.auth or not self.selected_emp_id:
            messagebox.showwarning("Select Record", "Connect and select an employee row to delete.")
            return
        if not messagebox.askyesno("Confirm Delete", "Delete selected employee record?"):
            return
        try:
            resp = requests.delete(
                f"{self.base_url}/api/employees/{self.selected_emp_id}/",
                auth=self.auth,
                timeout=8,
            )
            data = self._parse_json(resp)
            if resp.status_code == 200:
                messagebox.showinfo("Deleted", "Employee removed.")
                self.clear_form()
                self.fetch_employees()
            else:
                messagebox.showerror("Delete Failed", data.get("error", f"HTTP {resp.status_code}"))
        except (requests.RequestException, ValueError) as exc:
            messagebox.showerror("Network Error", str(exc))

    def on_row_select(self, _event):
        sel = self.tree.selection()
        if not sel:
            return
        emp_id = int(self.tree.item(sel[0], "values")[0])
        emp = self.records_by_id.get(emp_id)
        if not emp:
            return
        self.selected_emp_id = emp_id
        self.code_var.set(emp["employee_code"])
        self.fname_var.set(emp["first_name"])
        self.lname_var.set(emp["last_name"])
        self.email_var.set(emp["email"])
        self.phone_var.set(emp["phone"])
        self.title_var.set(emp["job_title"])
        self.hired_var.set(emp["date_hired"])
        self.status_var.set(emp["status"])
        self.dept_var.set(emp["department_name"])

    def clear_form(self):
        self.selected_emp_id = None
        for v in [
            self.code_var,
            self.fname_var,
            self.lname_var,
            self.email_var,
            self.phone_var,
            self.title_var,
            self.dept_var,
        ]:
            v.set("")
        self.hired_var.set(date.today().isoformat())
        self.status_var.set("ACTIVE")


if __name__ == "__main__":
    root = tk.Tk()
    app = EmployeeAdminApp(root)
    root.mainloop()