
import sqlite3
import hashlib
import secrets
import hmac

DB_NAME = "wardrobe.db"


def connect():
    conn = sqlite3.connect(DB_NAME)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_table():
    conn = connect()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            email TEXT UNIQUE COLLATE NOCASE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS clothes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT UNIQUE,
            category TEXT,
            colour TEXT,
            style TEXT,
            clothing_name TEXT,
            user_id INTEGER,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)

    columns = [
        row[1] for row in conn.execute(
            "PRAGMA table_info(clothes)"
        ).fetchall()
    ]

    if "clothing_name" not in columns:
        conn.execute(
            "ALTER TABLE clothes ADD COLUMN clothing_name TEXT"
        )

    if "user_id" not in columns:
        conn.execute(
            "ALTER TABLE clothes ADD COLUMN user_id INTEGER"
        )

    conn.execute("""
        UPDATE clothes
        SET clothing_name = category
        WHERE clothing_name IS NULL OR clothing_name = ''
    """)

    conn.commit()
    conn.close()


def hash_password(password, salt):
    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        310000
    ).hex()


def register_user(username, email, password):
    conn = connect()

    try:
        existing_users = conn.execute(
            "SELECT COUNT(*) FROM users"
        ).fetchone()[0]

        salt = secrets.token_hex(16)
        password_hash = hash_password(password, salt)

        cursor = conn.execute("""
            INSERT INTO users
            (username, email, password_hash, salt)
            VALUES (?, ?, ?, ?)
        """, (
            username.strip(),
            email.strip().lower(),
            password_hash,
            salt
        ))

        user_id = cursor.lastrowid

        # Preserve the previous wardrobe by assigning
        # old clothing records to the first registered user.
        if existing_users == 0:
            conn.execute("""
                UPDATE clothes
                SET user_id = ?
                WHERE user_id IS NULL
            """, (user_id,))

        conn.commit()
        return True, "Account created successfully!", user_id

    except sqlite3.IntegrityError:
        conn.rollback()
        return False, "This email is already registered.", None

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def authenticate_user(email, password):
    conn = connect()

    user = conn.execute("""
        SELECT id, username, password_hash, salt
        FROM users
        WHERE email = ?
    """, (email.strip().lower(),)).fetchone()

    conn.close()

    if not user:
        return None

    user_id, username, saved_hash, salt = user

    entered_hash = hash_password(password, salt)

    if hmac.compare_digest(saved_hash, entered_hash):
        return {
            "id": user_id,
            "username": username
        }

    return None


def add_clothing(user_id, filename, category, colour, style):
    conn = connect()

    conn.execute("""
        INSERT INTO clothes
        (filename, category, colour, style, clothing_name, user_id)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        filename,
        category,
        colour,
        style,
        category,
        user_id
    ))

    conn.commit()
    conn.close()


def get_clothes(user_id):
    conn = connect()

    rows = conn.execute("""
        SELECT id, filename, category, colour, style, clothing_name
        FROM clothes
        WHERE user_id = ?
        ORDER BY id DESC
    """, (user_id,)).fetchall()

    conn.close()
    return rows


def delete_clothing(user_id, clothing_id):
    conn = connect()

    cursor = conn.execute("""
        DELETE FROM clothes
        WHERE id = ? AND user_id = ?
    """, (clothing_id, user_id))

    conn.commit()
    deleted = cursor.rowcount > 0
    conn.close()

    return deleted


def update_clothing(user_id, clothing_id, clothing_name, category):
    conn = connect()

    cursor = conn.execute("""
        UPDATE clothes
        SET clothing_name = ?, category = ?
        WHERE id = ? AND user_id = ?
    """, (
        clothing_name,
        category,
        clothing_id,
        user_id
    ))

    conn.commit()
    updated = cursor.rowcount > 0
    conn.close()

    return updated
