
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
            style TEXT,
            clothing_name TEXT
        )
    """)

    # Add clothing_name to older databases if it does not exist.
    columns = [
        row[1] for row in conn.execute(
            "PRAGMA table_info(clothes)"
        ).fetchall()
    ]

    if "clothing_name" not in columns:
        conn.execute(
            "ALTER TABLE clothes ADD COLUMN clothing_name TEXT"
        )

    conn.execute("""
        UPDATE clothes
        SET clothing_name = category
        WHERE clothing_name IS NULL OR clothing_name = ''
    """)

    conn.commit()
    conn.close()


def add_clothing(filename, category, colour, style):
    conn = connect()

    conn.execute("""
        INSERT OR IGNORE INTO clothes
        (filename, category, colour, style, clothing_name)
        VALUES (?, ?, ?, ?, ?)
    """, (filename, category, colour, style, category))

    conn.commit()
    conn.close()


def get_clothes():
    conn = connect()

    rows = conn.execute("""
        SELECT id, filename, category, colour, style, clothing_name
        FROM clothes
        ORDER BY id DESC
    """).fetchall()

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


def update_clothing(clothing_id, clothing_name, category):
    conn = connect()

    conn.execute("""
        UPDATE clothes
        SET clothing_name = ?, category = ?
        WHERE id = ?
    """, (clothing_name, category, clothing_id))

    conn.commit()
    conn.close()
