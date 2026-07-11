import sqlite3

conn = sqlite3.connect("employee.db")
cursor = conn.cursor()

users = [
    ("hr1", "hr123", "HR"),
    ("employee1", "emp123", "Employee")
]

cursor.executemany("""
INSERT OR IGNORE INTO users(username, password, role)
VALUES (?, ?, ?)
""", users)

conn.commit()
conn.close()

print("Users added successfully.")