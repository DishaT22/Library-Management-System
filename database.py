import sqlite3

def get_connection():
    return sqlite3.connect("library_ultimate.db", check_same_thread=False)

def initialize_database():
    conn = get_connection()
    cursor = conn.cursor()

    # Master Table for Books and Movies
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            creator TEXT NOT NULL,
            type TEXT NOT NULL,
            category TEXT,
            status TEXT DEFAULT 'Available'
        )
    ''')

    # Membership and User Management
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password TEXT NOT NULL,
            role TEXT NOT NULL,
            status TEXT DEFAULT 'Active',
            expiry TEXT
        )
    ''')

    # Transactions and Active Issues
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            item_id INTEGER,
            issue_date TEXT,
            due_date TEXT,
            return_date TEXT,
            fine_paid REAL DEFAULT 0,
            FOREIGN KEY(username) REFERENCES users(username),
            FOREIGN KEY(item_id) REFERENCES inventory(id)
        )
    ''')

    # Student Requests Queue
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            item_id INTEGER,
            status TEXT DEFAULT 'Pending'
        )
    ''')

    # Default Admin
    cursor.execute('''
        INSERT OR IGNORE INTO users (username, password, role, status, expiry)
        VALUES ('admin', 'admin123', 'admin', 'Active', '2099-12-31')
    ''')

    conn.commit()
    conn.close()