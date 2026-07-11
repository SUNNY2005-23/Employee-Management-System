import sqlite3


def create_database():

    conn = sqlite3.connect("employee.db")

    # Enable foreign key support
    conn.execute("PRAGMA foreign_keys = ON")

    cursor = conn.cursor()


    # Employee Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS employees(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT,
        phone TEXT,
        department TEXT,
        designation TEXT,
        salary REAL
    )
    """)


    # Attendance Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS attendance(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        employee_id INTEGER,
        attendance_date TEXT,
        status TEXT,
        FOREIGN KEY(employee_id) REFERENCES employees(id)
    )
    """)


    # Leave Management Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS leaves(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        employee_id INTEGER,
        leave_type TEXT,
        from_date TEXT,
        to_date TEXT,
        reason TEXT,
        status TEXT DEFAULT 'Pending',
        FOREIGN KEY(employee_id) REFERENCES employees(id)
    )
    """)


    # Security Audit Logs Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS audit_logs(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        action TEXT,
        details TEXT,
        log_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)


    # Users Table (RBAC)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT,
        role TEXT
    )
    """)


    # Default Admin User
    cursor.execute("""
    INSERT OR IGNORE INTO users(username, password, role)
    VALUES (?, ?, ?)
    """,
    (
        "admin",
        "admin123",
        "Admin"
    ))


    conn.commit()
    conn.close()