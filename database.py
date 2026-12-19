
import sqlite3

DB_NAME = "wardrobe.db"

def connect():
    return sqlite3.connect(DB_NAME)

def create_table():
    conn = connect()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS clothes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT UNIQUE,
            category TEXT,
            colour TEXT,
            style TEXT
        )
    """)

    conn.commit()
    conn.close()

def add_clothing(filename, category, colour, style):
    conn = connect()

    conn.execute("""
        INSERT OR IGNORE INTO clothes
        (filename, category, colour, style)
        VALUES (?, ?, ?, ?)
    """, (filename, category, colour, style))

    conn.commit()
    conn.close()

def get_clothes():
    conn = connect()

    rows = conn.execute(
        "SELECT * FROM clothes ORDER BY id DESC"
    ).fetchall()

    conn.close()
    return rows

def delete_clothing(clothing_id):
    conn = connect()

    conn.execute(
        "DELETE FROM clothes WHERE id = ?",
        (clothing_id,)
    )

    conn.commit()
    conn.close()
