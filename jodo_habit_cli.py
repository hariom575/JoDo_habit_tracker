#!/usr/bin/env python3
"""
jodo_habit_cli.py
Simple CLI Habit + Mood tracker (SQLite).
Works with Python 3.7+ (no external libs).
"""

import os
import sqlite3
import argparse
import csv
from datetime import datetime, date, timedelta

DB_DIR = os.path.expanduser("~/.jodo_habits")
DB_PATH = os.path.join(DB_DIR, "habits.db")
DATE_FMT = "%Y-%m-%d"

# ---------- DB helpers ----------
def ensure_db():
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS habits (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        created_at TEXT NOT NULL
    )
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS checkins (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        habit_id INTEGER NOT NULL,
        checkin_date TEXT NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY(habit_id) REFERENCES habits(id),
        UNIQUE(habit_id, checkin_date)
    )
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS moods (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        mood_date TEXT NOT NULL UNIQUE,
        mood INTEGER NOT NULL,
        note TEXT,
        created_at TEXT NOT NULL
    )
    """)
    conn.commit()
    return conn

# ---------- Utility ----------
def parse_date(s):
    if not s:
        return date.today()
    try:
        return datetime.strptime(s, DATE_FMT).date()
    except Exception:
        raise argparse.ArgumentTypeError(f"Invalid date format: {s}. Use YYYY-MM-DD")

def row_to_dict(cur, row):
    return {col[0]: row[idx] for idx, col in enumerate(cur.description)}

# ---------- Commands ----------
def cmd_add(args):
    conn = ensure_db()
    cur = conn.cursor()
    now = datetime.utcnow().isoformat()
    try:
        cur.execute("INSERT INTO habits (name, created_at) VALUES (?, ?)", (args.name.strip(), now))
        conn.commit()
        print(f"✅ Habit added: {args.name.strip()}")
    except sqlite3.IntegrityError:
        print("⚠ Habit already exists.")
    finally:
        conn.close()

def cmd_list(args):
    conn = ensure_db()
    cur = conn.cursor()
    cur.execute("SELECT id, name, created_at FROM habits ORDER BY id")
    rows = cur.fetchall()
    if not rows:
        print("No habits yet. Add one: jodo_habit_cli.py add \"Read 30m\"")
    else:
        print("Your habits:")
        for r in rows:
            print(f"  [{r[0]}] {r[1]}  (created: {r[2][:10]})")
    conn.close()

def cmd_done(args):
    conn = ensure_db()
    cur = conn.cursor()
    d = parse_date(args.date).strftime(DATE_FMT)
    # find habit id
    cur.execute("SELECT id FROM habits WHERE name = ?", (args.name.strip(),))
    row = cur.fetchone()
    if not row:
        print("❌ Habit not found. Use 'list' to see habits or add first.")
        conn.close()
        return
    habit_id = row[0]
    now = datetime.utcnow().isoformat()
    try:
        cur.execute("INSERT INTO checkins (habit_id, checkin_date, created_at) VALUES (?, ?, ?)",
                    (habit_id, d, now))
        conn.commit()
        print(f"✅ Marked done: {args.name.strip()} on {d}")
    except sqlite3.IntegrityError:
        print("⚠ Already marked done for that date.")
    finally:
        conn.close()

def cmd_remove(args):
    conn = ensure_db()
    cur = conn.cursor()
    cur.execute("SELECT id FROM habits WHERE name = ?", (args.name.strip(),))
    r = cur.fetchone()
    if not r:
        print("Habit not found.")
        conn.close()
        return
    hid = r[0]
    confirm = input(f"Are you sure you want to delete habit '{args.name}' and all its checkins? (y/N): ").strip().lower()
    if confirm == "y":
        cur.execute("DELETE FROM checkins WHERE habit_id = ?", (hid,))
        cur.execute("DELETE FROM habits WHERE id = ?", (hid,))
        conn.commit()
        print("✅ Deleted.")
    else:
        print("Aborted.")
    conn.close()

def cmd_stats(args):
    conn = ensure_db()
    cur = conn.cursor()
    # basic summary: for each habit, last checkin, current streak, total checks, completion %
    cur.execute("SELECT id, name FROM habits ORDER BY id")
    habits = cur.fetchall()
    if not habits:
        print("No habits yet.")
        conn.close()
        return

    today = date.today()
    window_days = args.window if args.window else 30
    window_start = today - timedelta(days=window_days - 1)

    print(f"Stats (last {window_days} days):")
    for hid, name in habits:
        # total checks in window
        cur.execute("SELECT COUNT(*) FROM checkins WHERE habit_id = ? AND checkin_date BETWEEN ? AND ?",
                    (hid, window_start.strftime(DATE_FMT), today.strftime(DATE_FMT)))
        total = cur.fetchone()[0]
        # last checkin
        cur.execute("SELECT checkin_date FROM checkins WHERE habit_id = ? ORDER BY checkin_date DESC LIMIT 1", (hid,))
        lc = cur.fetchone()
        last_checkin = lc[0] if lc else "never"
        # current streak (consecutive days up to today)
        streak = 0
        ptr = today
        while True:
            cur.execute("SELECT 1 FROM checkins WHERE habit_id = ? AND checkin_date = ?", (hid, ptr.strftime(DATE_FMT)))
            if cur.fetchone():
                streak += 1
                ptr -= timedelta(days=1)
            else:
                break
        # completion percentage in window (if window covers n days and habit expectation is daily)
        completion_pct = (total / window_days) * 100
        print(f"• {name}: last {last_checkin}, streak {streak}d, {total}/{window_days} ({completion_pct:.0f}%)")
    conn.close()

def cmd_export(args):
    conn = ensure_db()
    cur = conn.cursor()
    csv_path = args.path if args.path else os.path.join(DB_DIR, f"habits_export_{datetime.utcnow().strftime('%Y%m%d')}.csv")
    with open(csv_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["habit", "date", "recorded_at"])
        cur.execute("""SELECT h.name, c.checkin_date, c.created_at
                       FROM checkins c JOIN habits h ON c.habit_id = h.id
                       ORDER BY c.checkin_date""")
        for r in cur.fetchall():
            writer.writerow(r)
    print(f"✅ Exported checkins to {csv_path}")
    conn.close()

def cmd_mood(args):
    conn = ensure_db()
    cur = conn.cursor()
    d = parse_date(args.date).strftime(DATE_FMT)
    m = int(args.mood)
    if not (1 <= m <= 5):
        print("Mood must be 1..5")
        conn.close()
        return
    note = args.note.strip() if args.note else None
    now = datetime.utcnow().isoformat()
    try:
        cur.execute("INSERT INTO moods (mood_date, mood, note, created_at) VALUES (?, ?, ?, ?)",
                    (d, m, note, now))
        conn.commit()
        print(f"✅ Mood {m} recorded for {d}")
    except sqlite3.IntegrityError:
        cur.execute("UPDATE moods SET mood = ?, note = ?, created_at = ? WHERE mood_date = ?",
                    (m, note, now, d))
        conn.commit()
        print(f"🔁 Mood updated for {d}")
    conn.close()

def cmd_mood_stats(args):
    conn = ensure_db()
    cur = conn.cursor()
    days = args.days or 30
    start = (date.today() - timedelta(days=days-1)).strftime(DATE_FMT)
    cur.execute("SELECT mood_date, mood, note FROM moods WHERE mood_date >= ? ORDER BY mood_date", (start,))
    rows = cur.fetchall()
    if not rows:
        print("No mood data yet.")
    else:
        for r in rows:
            print(f"{r[0]}  mood={r[1]}  note={r[2]}")
    conn.close()

def cmd_recent(args):
    # show recent checkins for quick view
    conn = ensure_db()
    cur = conn.cursor()
    days = args.days or 7
    start = (date.today() - timedelta(days=days-1)).strftime(DATE_FMT)
    cur.execute("""SELECT h.name, c.checkin_date FROM checkins c
                   JOIN habits h ON c.habit_id = h.id
                   WHERE c.checkin_date >= ?
                   ORDER BY c.checkin_date DESC""", (start,))
    rows = cur.fetchall()
    if not rows:
        print("No checkins in recent period.")
    else:
        for r in rows:
            print(f"{r[1]}  - {r[0]}")
    conn.close()

# ---------- Argparse ----------
def build_parser():
    p = argparse.ArgumentParser(prog="jodo_habit_cli.py", description="JoDo Habit CLI (simple tracker)")
    sp = p.add_subparsers(dest="cmd", required=True)

    a = sp.add_parser("add", help="Add a new habit")
    a.add_argument("name", help="Habit name, quoted")
    a.set_defaults(func=cmd_add)

    l = sp.add_parser("list", help="List habits")
    l.set_defaults(func=cmd_list)

    d = sp.add_parser("done", help="Mark habit done for a date (default today)")
    d.add_argument("name", help="Habit name")
    d.add_argument("--date", help="YYYY-MM-DD (default: today)", default=None)
    d.set_defaults(func=cmd_done)

    r = sp.add_parser("remove", help="Remove a habit")
    r.add_argument("name", help="Habit name")
    r.set_defaults(func=cmd_remove)

    s = sp.add_parser("stats", help="Show stats & streaks")
    s.add_argument("--window", type=int, help="Window days (default 30)")
    s.set_defaults(func=cmd_stats)

    e = sp.add_parser("export", help="Export checkins to CSV")
    e.add_argument("--path", help="Output file path (optional)")
    e.set_defaults(func=cmd_export)

    mo = sp.add_parser("mood", help="Record daily mood 1..5")
    mo.add_argument("mood", type=int, help="Mood 1..5")
    mo.add_argument("--date", help="YYYY-MM-DD (default today)", default=None)
    mo.add_argument("--note", help="Short note (optional)", default=None)
    mo.set_defaults(func=cmd_mood)

    ms = sp.add_parser("mood-stats", help="Show mood history")
    ms.add_argument("--days", type=int, help="days to show (default 30)")
    ms.set_defaults(func=cmd_mood_stats)

    rec = sp.add_parser("recent", help="Show recent checkins")
    rec.add_argument("--days", type=int, help="days to show (default 7)")
    rec.set_defaults(func=cmd_recent)

    return p

def main():
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)

if __name__ == "__main__":
    main()
