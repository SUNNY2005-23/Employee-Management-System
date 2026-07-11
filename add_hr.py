import sqlite3

conn = sqlite3.connect("employee.db")
cursor = conn.cursor()

cursor.execute("""
INSERT INTO users(username, password, role)
VALUES (?, ?, ?)
""", ("hr1", "hr123", "HR"))

conn.commit()
conn.close()

print("HR user added successfully.")