# -----------------------------------------------------------------------------------
# ---- Program: Time Tracker with Estimator 
# ---- Created By: Scott Hamman
# ---- Tested By: Jeffrey Morris
# ----             Luis Santiago-Cruz
# ---- Creation Date 07.27.2026
# ---- Version 0.1
# -----------------------------------------------------------------------------------

import sqlite3
import time
from statistics import mean

DB_FILE = "job_time.db"

# ------------------------
# -- Setup for Database --
# ------------------------

def init_db():
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS job_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_name TEXT UNIQUE NOT NULL
            )
        """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS job_times (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_name TEXT NOT NULL,
            category_id INTEGER,
            duration_minutes REAL NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (category_id) REFERENCES job_categories(id)
            )
        """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS running_jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_name TEXT NOT NULL,
            category_id INTEGER,
            start_timestamp REAL NOT NULL,
            FOREIGN KEY (category_id) REFERENCES job_categories(id)
            )
        """)

    conn.commit()
    conn.close()

# -------------------------
# -- Category Management --
# -------------------------

def add_category(category_name):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("INSERT OR IGNORE INTO job_categories (category_name) VALUES (?)",
                (category_name,))
    conn.commit()
    conn.close()

def get_category_id(category_name):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("SELECT id FROM job_categories WHERE category_name = ?", (category_name,))
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None

# -----------------
# -- Job Logging --
# -----------------

def log_job(job_name, duration, category_id=None):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO job_times (job_name, category_id, duration_minutes)
        VALUES (?, ?, ?)
        """, (job_name, category_id, duration))
    conn.commit()
    conn.close()

# ---------------------------------
# -- Start / Stop / Manual Entry --
# ---------------------------------

def start_job(job_name, category_id=None):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO running_jobs (job_name, category_id, start_timestamp)
        VALUES (?, ?, ?)
        """, (job_name, category_id, time.time()))
    conn.commit()
    conn.close()
    print(f"Job Started '{job_name}'.")

def stop_job(job_name):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("""
        SELECT id, start_timestamp, category_id
        FROM running_jobs
        WHERE job_name = ?
        ORDER BY id DESC LIMIT 1
        """, (job_name,))
    row = cur.fetchone()

    if not row:
        print(f"No running job found for '{job_name}'.")
        conn.close()
        return None

    run_id, start_ts, category_id = row
    duration = (time.time() - start_ts) / 60

    log_job(job_name, duration, category_id)

    cur.execute("DELETE FROM running_jobs WHERE id = ?", (run_id,))
    conn.commit()
    conn.close()

    print(f"Stopped job '{job_name}'. Duration: {duration:.2f} minutes.")
    return duration

def manual_entry(job_name, minutes, category_id=None):
    log_job(job_name, minutes, category_id)
    print(f"Manual entry added: {job_name} - {minutes:.2f} minutes.")

# ---------------
# -- Estimator --
# ---------------

def get_job_history(job_name):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("SELECT duration_minutes FROM job_times WHERE job_name = ?", (job_name,))
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]

def estimate_job(job_name):
    durations = get_job_history(job_name)

    if not durations:
        print(f"No history for '{job_name}'.")
        return None

    avg = mean(durations)

    if len(durations) >= 3:
        weights = [0.2, 0.3, 0.5]
        weighted = sum(d * w for d, w in zip(durations[-3:], weights))
    else:
        weighted = avg

    print(f"Estimate for '{job_name}':")
    print(f" - Average: {avg:.2f} minutes")
    print(f" - Weighted: {weighted:.2f} minutes")
    return weighted  

# -------------
# -- History --
# -------------

def view_history():
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("""
        SELECT job_times.job_name,
            job_times.duration_minutes,
            job_times.timestamp,
            job_categories.category_name
        FROM job_times
        LEFT JOIN job_categories ON job_times.category_id = job_categories.id
        ORDER BY job_times.timestamp DESC
    """)
    rows = cur.fetchall()
    conn.close()

    for job_name, duration, ts, cat in rows:
        cat = cat if cat else "Uncategorized"
        print(f"{ts} | {job_name} ({cat}): {duration:.2f} min")

# ---------------
# -- Menu Main --
# ---------------

def main():
    init_db()

    while True:
        print("\nOptions:")
        print("1. Add Category")
        print("2. Start job")
        print("3. Stop Job")
        print("4. Manual entry")
        print("5. Estimate job")
        print("6. View history")
        print("7. Exit")

        choice = input("Select: ")

        if choice == "1":
            cat = input("Category name:   ")
            add_category(cat)
            print(f"Category '{cat}' added.")

        elif choice == "2":
            job = input("Job name: ")
            cat = input("Category (optional): ").strip()
            category_id = get_category_id(cat) if cat else None
            if cat and category_id is None:
                add_category(cat)
                category_id = get_category_id(cat)
            start_job(job, category_id)

        elif choice == "3":
            job = input("Job name: ")
            stop_job(job)
            
        elif choice == "4":
            job = input("Job name: ")
            minutes = float(input("Minutes: "))
            cat = input("Category (optional): ").strip()
            category_id = get_category_id(cat) if cat else None
            if cat and category_id is None:
                add_category(cat)
                category_id = get_category_id(cat)
            manual_entry(job, minutes, category_id)

        elif choice == "5":
            job = input("Job name: ")
            estimate_job(job)

        elif choice == "6":
            view_history()

        elif choice == "7":
            break

        else:
            print("Invalid choice.")

if __name__ == "__main__":
    main()