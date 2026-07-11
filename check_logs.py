import sqlite3

conn = sqlite3.connect("employee.db")
cursor = conn.cursor()

cursor.execute("SELECT * FROM audit_logs")

logs = cursor.fetchall()

for log in logs:
    print(log)

conn.close()