import sqlite3

conn = sqlite3.connect("employee.db")
cursor = conn.cursor()

try:
    cursor.execute("""
        ALTER TABLE employees
        ADD COLUMN photo TEXT
    """)
    print("✅ Photo column added successfully!")

except sqlite3.OperationalError as e:
    print("⚠️", e)

conn.commit()
conn.close()