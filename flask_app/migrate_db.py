"""
Database migration script to add new columns.
Run this once to update your existing database.
"""
import os
import sqlite3

from config import Config

db_url = Config.SQLALCHEMY_DATABASE_URI
sqlite_prefix = 'sqlite:///'

if not db_url.startswith(sqlite_prefix):
    raise SystemExit(
        f"migrate_db.py only supports SQLite databases, got: {db_url}"
    )

db_path = db_url[len(sqlite_prefix):]

if os.path.exists(db_path):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    new_columns = [
        ('negative_streak', 'INTEGER DEFAULT 0'),
        ('is_learned', 'BOOLEAN DEFAULT 0'),
        ('times_reviewed', 'INTEGER DEFAULT 0'),
        ('times_shown', 'INTEGER DEFAULT 0'),
        ('next_review', 'TIMESTAMP'),
    ]

    try:
        cursor.execute("PRAGMA table_info(word)")
        word_columns = [col[1] for col in cursor.fetchall()]

        if 'french' in word_columns and 'term' not in word_columns:
            print("Renaming word.french to word.term...")
            cursor.execute("ALTER TABLE word RENAME COLUMN french TO term")
            conn.commit()
            print("[OK] Renamed word.french to word.term")
        if 'german' in word_columns and 'translation' not in word_columns:
            print("Renaming word.german to word.translation...")
            cursor.execute("ALTER TABLE word RENAME COLUMN german TO translation")
            conn.commit()
            print("[OK] Renamed word.german to word.translation")

        cursor.execute("PRAGMA table_info(user_word_stats)")
        columns = [col[1] for col in cursor.fetchall()]

        for col_name, col_type in new_columns:
            if col_name not in columns:
                print(f"Adding {col_name} column...")
                cursor.execute(f"ALTER TABLE user_word_stats ADD COLUMN {col_name} {col_type}")
                conn.commit()
                print(f"[OK] Successfully added {col_name} column")
            else:
                print(f"[OK] {col_name} column already exists")

        print("\n[OK] Migration complete!")

    except Exception as e:
        print(f"Error: {e}")
        conn.rollback()
    finally:
        conn.close()
else:
    print("No database found. It will be created when you start the app.")
