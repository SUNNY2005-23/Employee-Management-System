from reportlab.platypus import SimpleDocTemplate, Table, TableStyle
from reportlab.lib import colors
from openpyxl import Workbook
from flask import send_file
import os
from werkzeug.utils import secure_filename
import sqlite3
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for,session
from database import create_database

app = Flask(__name__)
UPLOAD_FOLDER = "static/uploads"
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)
UPLOAD_FOLDER = "static/uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.secret_key = "employee_management_secret_key"
def log_action(username, action, details):

    conn = sqlite3.connect("employee.db")
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO audit_logs(username, action, details)
        VALUES (?, ?, ?)
    """, (username, action, details))

    conn.commit()
    conn.close()
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):

        if "username" not in session:
            return redirect(url_for("login"))

        return f(*args, **kwargs)

    return decorated_function
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):

        if "username" not in session:
            return redirect(url_for("login"))

        if session.get("role") != "Admin":
            return "Access Denied! Admin privileges required."

        return f(*args, **kwargs)

    return decorated_function
def admin_hr_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):

        if "username" not in session:
            return redirect(url_for("login"))

        if session.get("role") not in ["Admin", "HR"]:
            return "❌ Access Denied!"

        return f(*args, **kwargs)

    return decorated_function

@app.route("/", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect("employee.db")
        cursor = conn.cursor()

        cursor.execute("""
            SELECT role
            FROM users
            WHERE username=? AND password=?
        """, (username, password))

        user = cursor.fetchone()

        conn.close()

        if user:

            role = user[0]

            session["username"] = username
            session["role"] = role

            # Print in terminal
            print("========== LOGIN ==========")
            print("Username:", session["username"])
            print("Role:", session["role"])
            print("===========================")

            log_action(
                username,
                "LOGIN",
                "User successfully logged in"
            )

            return redirect(url_for("dashboard"))

        else:

            log_action(
                username,
                "FAILED LOGIN",
                "Invalid username or password"
            )

            print("Login Failed")

            return "Invalid Username or Password"

    return render_template("login.html")




@app.route("/dashboard")
@login_required
def dashboard():

    username = session.get("username")
    role = session.get("role")

    print("========== DASHBOARD ==========")
    print("Dashboard Username:", username)
    print("Dashboard Role:", role)
    print("===============================")


    conn = sqlite3.connect("employee.db")
    cursor = conn.cursor()


    # Total Employees
    cursor.execute("""
        SELECT COUNT(*)
        FROM employees
    """)
    total_employees = cursor.fetchone()[0]


    # Total Departments
    cursor.execute("""
        SELECT COUNT(DISTINCT department)
        FROM employees
    """)
    total_departments = cursor.fetchone()[0]


    # Average Salary
    cursor.execute("""
        SELECT AVG(salary)
        FROM employees
    """)
    avg_salary = cursor.fetchone()[0]

    if avg_salary is None:
        avg_salary = 0



    # Department-wise Employee Count (Chart)
    cursor.execute("""
        SELECT department, COUNT(*)
        FROM employees
        GROUP BY department
    """)

    department_data = cursor.fetchall()

    departments = [row[0] for row in department_data]
    employee_count = [row[1] for row in department_data]



    # Pending Leaves Count
    cursor.execute("""
        SELECT COUNT(*)
        FROM leaves
        WHERE status='Pending'
    """)

    pending_leaves = cursor.fetchone()[0]



    # Today's Attendance
    import datetime

    today = datetime.date.today().strftime("%Y-%m-%d")

    cursor.execute("""
        SELECT COUNT(*)
        FROM attendance
        WHERE attendance_date=?
    """, (today,))

    today_attendance = cursor.fetchone()[0]



    # Recent Audit Logs (Last 5 activities)
    cursor.execute("""
        SELECT username, action, details, log_time
        FROM audit_logs
        ORDER BY id DESC
        LIMIT 5
    """)

    recent_logs = cursor.fetchall()



    conn.close()



    return render_template(
        "dashboard.html",
        total_employees=total_employees,
        total_departments=total_departments,
        avg_salary=round(avg_salary, 2),
        departments=departments,
        employee_count=employee_count,
        username=username,
        role=role,
        pending_leaves=pending_leaves,
        today_attendance=today_attendance,
        recent_logs=recent_logs
    )

@app.route("/add_employee", methods=["GET", "POST"])
@admin_hr_required
def add_employee():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        phone = request.form["phone"]
        department = request.form["department"]
        designation = request.form["designation"]
        salary = request.form["salary"]

        # Get uploaded photo
        photo = request.files["photo"]

        photo_filename = ""

        if photo and photo.filename != "":
            photo_filename = secure_filename(photo.filename)
            photo.save(
                os.path.join(
                    app.config["UPLOAD_FOLDER"],
                    photo_filename
                )
            )

        conn = sqlite3.connect("employee.db")
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO employees
            (name,email,phone,department,designation,salary,photo)
            VALUES (?,?,?,?,?,?,?)
        """, (
            name,
            email,
            phone,
            department,
            designation,
            salary,
            photo_filename
        ))

        conn.commit()
        conn.close()

        # Audit Log
        log_action(
            session["username"],
            "ADD EMPLOYEE",
            f"Added employee: {name}"
        )

        return redirect(url_for("dashboard"))

    return render_template("add_employee.html")


@app.route("/employees")
@login_required
def employees():

    search = request.args.get("search", "")

    conn = sqlite3.connect("employee.db")
    cursor = conn.cursor()

    if search:
        cursor.execute("""
    SELECT 
        id,
        name,
        email,
        phone,
        department,
        designation,
        salary,
        photo
    FROM employees
    WHERE name LIKE ?
       OR department LIKE ?
       OR designation LIKE ?
""", 
(
    f"%{search}%",
    f"%{search}%",
    f"%{search}%"
))
       
    else:
        cursor.execute("""
    SELECT 
        id,
        name,
        email,
        phone,
        department,
        designation,
        salary,
        photo
    FROM employees
""")

    employees = cursor.fetchall()

    conn.close()

    return render_template(
        "employees.html",
        employees=employees,
        search=search
    )
@app.route("/export_excel")
@login_required
def export_excel():

    conn = sqlite3.connect("employee.db")
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, name, email, phone, department, designation, salary,photo
        FROM employees
    """)

    employees = cursor.fetchall()

    conn.close()

    wb = Workbook()
    ws = wb.active
    ws.title = "Employees"

    ws.append([
        "ID",
        "Name",
        "Email",
        "Phone",
        "Department",
        "Designation",
        "Salary"
    ])

    for employee in employees:
        ws.append(employee)

    filename = "employees.xlsx"
    wb.save(filename)

    return send_file(
        filename,
        as_attachment=True,
        download_name="employees.xlsx"
    )
@app.route("/export_pdf")
@login_required
def export_pdf():

    conn = sqlite3.connect("employee.db")
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, name, email, phone, department, designation, salary
        FROM employees
    """)

    employees = cursor.fetchall()
    conn.close()

    filename = "employees.pdf"

    pdf = SimpleDocTemplate(filename)

    data = [
        ["ID", "Name", "Email", "Phone", "Department", "Designation", "Salary"]
    ]

    for employee in employees:
        data.append(list(employee))

    table = Table(data)

    style = TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.darkblue),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 1, colors.black),
        ("BACKGROUND", (0, 1), (-1, -1), colors.beige),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 10),
    ])

    table.setStyle(style)

    pdf.build([table])

    return send_file(
        filename,
        as_attachment=True,
        download_name="employees.pdf"
    )

@app.route("/delete_employee/<int:id>")
@admin_required
def delete_employee(id):

    conn = sqlite3.connect("employee.db")
    cursor = conn.cursor()


    # Get employee details before deleting
    cursor.execute(
        "SELECT name, photo FROM employees WHERE id=?",
        (id,)
    )

    employee = cursor.fetchone()


    # Delete employee
    cursor.execute(
        "DELETE FROM employees WHERE id=?",
        (id,)
    )


    conn.commit()
    conn.close()



    # Audit Log
    if employee:

        log_action(
            session["username"],
            "DELETE EMPLOYEE",
            f"Deleted employee: {employee[0]} (ID: {id})"
        )


    return redirect(url_for("employees"))

@app.route("/edit_employee/<int:id>", methods=["GET", "POST"])
@admin_hr_required
def edit_employee(id):

    conn = sqlite3.connect("employee.db")
    cursor = conn.cursor()


    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        phone = request.form["phone"]
        department = request.form["department"]
        designation = request.form["designation"]
        salary = request.form["salary"]


        # Get old photo
        cursor.execute(
            "SELECT photo FROM employees WHERE id=?",
            (id,)
        )

        old_photo = cursor.fetchone()[0]


        photo_filename = old_photo


        # New photo upload
        photo = request.files.get("photo")


        if photo and photo.filename != "":

            photo_filename = secure_filename(photo.filename)


            photo.save(
                os.path.join(
                    app.config["UPLOAD_FOLDER"],
                    photo_filename
                )
            )



        cursor.execute("""
            UPDATE employees
            SET name=?,
                email=?,
                phone=?,
                department=?,
                designation=?,
                salary=?,
                photo=?
            WHERE id=?
        """,
        (
            name,
            email,
            phone,
            department,
            designation,
            salary,
            photo_filename,
            id
        ))


        conn.commit()
        conn.close()



        log_action(
            session["username"],
            "UPDATE EMPLOYEE",
            f"Updated employee: {name}"
        )


        return redirect(url_for("employees"))





    cursor.execute(
        "SELECT * FROM employees WHERE id=?",
        (id,)
    )

    employee = cursor.fetchone()


    conn.close()


    return render_template(
        "edit_employee.html",
        employee=employee
    )

    
@app.route("/attendance", methods=["GET", "POST"])
@admin_hr_required
def attendance():

    conn = sqlite3.connect("employee.db")
    cursor = conn.cursor()

    if request.method == "POST":

        employee_id = request.form["employee_id"]
        attendance_date = request.form["attendance_date"]
        status = request.form["status"]

        cursor.execute("""
            INSERT INTO attendance(employee_id, attendance_date, status)
            VALUES (?, ?, ?)
        """, (employee_id, attendance_date, status))

        conn.commit()

    cursor.execute("SELECT id, name FROM employees")
    employees = cursor.fetchall()

    cursor.execute("""
        SELECT attendance.id,
               employees.name,
               attendance.attendance_date,
               attendance.status
        FROM attendance
        JOIN employees
        ON attendance.employee_id = employees.id
        ORDER BY attendance.attendance_date DESC
    """)

    attendance_records = cursor.fetchall()

    conn.close()

    return render_template(
        "attendance.html",
        employees=employees,
        attendance_records=attendance_records
    )


@app.route("/leave_management", methods=["GET", "POST"])
@admin_hr_required
def leave_management():

    conn = sqlite3.connect("employee.db")
    cursor = conn.cursor()

    if request.method == "POST":

        employee_id = request.form["employee_id"]
        leave_type = request.form["leave_type"]
        from_date = request.form["from_date"]
        to_date = request.form["to_date"]
        reason = request.form["reason"]

        cursor.execute("""
        INSERT INTO leaves(employee_id, leave_type, from_date, to_date, reason)
        VALUES (?, ?, ?, ?, ?)
        """, (employee_id, leave_type, from_date, to_date, reason))

        conn.commit()

    cursor.execute("SELECT id, name FROM employees")
    employees = cursor.fetchall()

    cursor.execute("""
    SELECT
        leaves.id,
        employees.name,
        leaves.leave_type,
        leaves.from_date,
        leaves.to_date,
        leaves.reason,
        leaves.status
    FROM leaves
    JOIN employees
    ON leaves.employee_id = employees.id
    ORDER BY leaves.id DESC
    """)

    leave_records = cursor.fetchall()

    conn.close()

    return render_template(
        "leave_management.html",
        employees=employees,
        leave_records=leave_records
    )


@app.route("/approve_leave/<int:id>")
@admin_hr_required
def approve_leave(id):

    conn = sqlite3.connect("employee.db")
    cursor = conn.cursor()


    # Get employee name for audit log
    cursor.execute("""
        SELECT employees.name
        FROM leaves
        JOIN employees
        ON leaves.employee_id = employees.id
        WHERE leaves.id=?
    """, (id,))

    employee = cursor.fetchone()



    # Update leave status

    cursor.execute("""
        UPDATE leaves
        SET status='Approved'
        WHERE id=?
    """, (id,))


    conn.commit()
    conn.close()



    # Audit Log

    log_action(
        session["username"],
        "APPROVE LEAVE",
        f"Approved leave request of {employee[0]}"
        if employee else f"Approved leave ID {id}"
    )


    return redirect(url_for("leave_management"))

@app.route("/reject_leave/<int:id>")
@admin_hr_required
def reject_leave(id):

    conn = sqlite3.connect("employee.db")
    cursor = conn.cursor()



    # Get employee name

    cursor.execute("""
        SELECT employees.name
        FROM leaves
        JOIN employees
        ON leaves.employee_id = employees.id
        WHERE leaves.id=?
    """, (id,))


    employee = cursor.fetchone()



    # Update status

    cursor.execute("""
        UPDATE leaves
        SET status='Rejected'
        WHERE id=?
    """, (id,))


    conn.commit()
    conn.close()



    # Audit Log

    log_action(
        session["username"],
        "REJECT LEAVE",
        f"Rejected leave request of {employee[0]}"
        if employee else f"Rejected leave ID {id}"
    )


    return redirect(url_for("leave_management"))
@app.route("/audit_logs")
@admin_required
def audit_logs():

    conn = sqlite3.connect("employee.db")
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, username, action, details, log_time
        FROM audit_logs
        ORDER BY id DESC
    """)

    logs = cursor.fetchall()

    conn.close()

    return render_template(
        "audit_logs.html",
        logs=logs
    )
@app.route("/change_password", methods=["GET", "POST"])
@login_required
def change_password():

    if request.method == "POST":

        current_password = request.form["current_password"]
        new_password = request.form["new_password"]
        confirm_password = request.form["confirm_password"]

        username = session["username"]

        conn = sqlite3.connect("employee.db")
        cursor = conn.cursor()

        cursor.execute(
            "SELECT password FROM users WHERE username=?",
            (username,)
        )

        stored_password = cursor.fetchone()[0]

        if current_password != stored_password:
            conn.close()
            return "Current password is incorrect."

        if new_password != confirm_password:
            conn.close()
            return "New passwords do not match."

        cursor.execute(
            "UPDATE users SET password=? WHERE username=?",
            (new_password, username)
        )

        conn.commit()
        conn.close()

        log_action(
            username,
            "CHANGE PASSWORD",
            "Password changed successfully"
        )

        return redirect(url_for("dashboard"))

    return render_template("change_password.html")
@app.route("/logout")
def logout():

    username = session.get("username")

    if username:
        log_action(
            username,
            "LOGOUT",
            "User logged out"
        )

    session.clear()

    return redirect(url_for("login"))
@app.route("/view_employee/<int:id>")
@login_required
def view_employee(id):

    conn = sqlite3.connect("employee.db")
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM employees
        WHERE id=?
    """,(id,))

    employee = cursor.fetchone()

    conn.close()

    return render_template(
        "view_employee.html",
        employee=employee
    )

create_database()

if __name__ == "__main__":
    app.run(debug=True)