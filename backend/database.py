import sqlite3

def get_db():
    return sqlite3.connect('customers.db')

def create_table():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute('''
    CREATE TABLE IF NOT EXISTS customers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tenure REAL,
        monthly REAL,
        total REAL,
        churn TEXT
    )
    ''')

    conn.commit()
    conn.close()