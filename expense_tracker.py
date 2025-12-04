"""
Expense Tracker CLI Application
Features:
- Log daily expenses with category and note
- Categories (default: Food, Transport, Entertainment, Bills, Others); user can add more
- Set monthly budgets per category (month in YYYY-MM format)
- Alerts when adding an expense if it causes the category to exceed budget for that month
- Reports:
  * Total spending per month
  * Compare spending vs budget per category for a given month

Usage:
- Run: python expense_tracker.py
- Follow the interactive menu

This is a single-file application using sqlite3 and standard library only.
"""

import sqlite3
from datetime import datetime, date
import os
import csv
import sys

DB_PATH = os.path.join(os.path.expanduser('~'), '.expense_tracker.db')

DEFAULT_CATEGORIES = ["Food", "Transport", "Entertainment", "Bills", "Others"]

SQL_INIT = [
    """
    CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS expenses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT NOT NULL,
        amount REAL NOT NULL,
        category TEXT NOT NULL,
        note TEXT
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS budgets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category TEXT NOT NULL,
        month TEXT NOT NULL, -- YYYY-MM
        amount REAL NOT NULL,
        UNIQUE(category, month)
    );
    """
]


def connect_db(path=DB_PATH):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_db(conn):
    cur = conn.cursor()
    for q in SQL_INIT:
        cur.executescript(q)
    # insert default categories if not present
    for c in DEFAULT_CATEGORIES:
        try:
            cur.execute("INSERT INTO categories (name) VALUES (?)", (c,))
        except sqlite3.IntegrityError:
            pass
    conn.commit()


def add_category(conn, name):
    cur = conn.cursor()
    try:
        cur.execute("INSERT INTO categories (name) VALUES (?)", (name,))
        conn.commit()
        print(f"Category '{name}' added.")
    except sqlite3.IntegrityError:
        print("Category already exists.")


def list_categories(conn):
    cur = conn.cursor()
    cur.execute("SELECT name FROM categories ORDER BY name")
    return [r['name'] for r in cur.fetchall()]


def parse_date(s):
    # Accept YYYY-MM-DD or DD-MM-YYYY or YYYY/MM/DD
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    raise ValueError("Date format not recognized. Use YYYY-MM-DD or DD-MM-YYYY.")


def month_of(d: date) -> str:
    return d.strftime("%Y-%m")


def add_expense(conn, date_str, amount, category, note=None, silent=False):
    d = parse_date(date_str)
    month = month_of(d)
    cur = conn.cursor()
    # Ensure category exists
    cur.execute("SELECT name FROM categories WHERE name = ?", (category,))
    if cur.fetchone() is None:
        raise ValueError(f"Category '{category}' does not exist. Add it first.")
    cur.execute("INSERT INTO expenses (date, amount, category, note) VALUES (?,?,?,?)",
                (d.isoformat(), amount, category, note))
    conn.commit()
    if not silent:
        print(f"Added expense: {d.isoformat()} | {category} | {amount:.2f} | {note or ''}")
    # Check budget and alert
    cur.execute("SELECT amount FROM budgets WHERE category = ? AND month = ?", (category, month))
    row = cur.fetchone()
    if row:
        budget_amt = row['amount']
        cur.execute("SELECT SUM(amount) as spent FROM expenses WHERE category = ? AND substr(date,1,7)=?", (category, month))
        spent = cur.fetchone()['spent'] or 0.0
        if spent > budget_amt:
            print("\n*** ALERT: You have exceeded the budget for category '{}' for {}.***".format(category, month))
            print(f"Budget: {budget_amt:.2f} | Spent: {spent:.2f}\n")


def set_budget(conn, category, month, amount):
    # month: YYYY-MM
    cur = conn.cursor()
    # ensure category exists
    cur.execute("SELECT name FROM categories WHERE name = ?", (category,))
    if cur.fetchone() is None:
        raise ValueError("Category does not exist. Add it first.")
    try:
        cur.execute("INSERT INTO budgets (category, month, amount) VALUES (?,?,?)", (category, month, amount))
    except sqlite3.IntegrityError:
        cur.execute("UPDATE budgets SET amount = ? WHERE category = ? AND month = ?", (amount, category, month))
    conn.commit()
    print(f"Set budget for {category} for {month}: {amount:.2f}")


def get_total_spending_month(conn, month):
    cur = conn.cursor()
    cur.execute("SELECT SUM(amount) as total FROM expenses WHERE substr(date,1,7)=?", (month,))
    total = cur.fetchone()['total'] or 0.0
    return total


def compare_spending_vs_budget(conn, month):
    cur = conn.cursor()
    # get all categories (that have either budget or expenses in this month)
    cur.execute("SELECT DISTINCT category FROM (SELECT category FROM expenses WHERE substr(date,1,7)=? UNION SELECT category FROM budgets WHERE month=?)", (month, month))
    cats = [r['category'] for r in cur.fetchall()]
    result = []
    for c in cats:
        cur.execute("SELECT SUM(amount) as spent FROM expenses WHERE category = ? AND substr(date,1,7)=?", (c, month))
        spent = cur.fetchone()['spent'] or 0.0
        cur.execute("SELECT amount as budget FROM budgets WHERE category = ? AND month = ?", (c, month))
        row = cur.fetchone()
        budget = row['budget'] if row else None
        result.append({'category': c, 'spent': spent, 'budget': budget})
    return result


def list_budgets(conn):
    cur = conn.cursor()
    cur.execute("SELECT category, month, amount FROM budgets ORDER BY month DESC, category")
    return cur.fetchall()


def export_expenses_csv(conn, path, month=None):
    cur = conn.cursor()
    if month:
        cur.execute("SELECT date, amount, category, note FROM expenses WHERE substr(date,1,7)=? ORDER BY date", (month,))
    else:
        cur.execute("SELECT date, amount, category, note FROM expenses ORDER BY date")
    rows = cur.fetchall()
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['date', 'amount', 'category', 'note'])
        for r in rows:
            w.writerow([r['date'], r['amount'], r['category'], r['note']])
    print(f"Exported {len(rows)} rows to {path}")


def print_report_total_month(conn, month):
    total = get_total_spending_month(conn, month)
    print(f"Total spending for {month}: {total:.2f}")


def print_report_compare(conn, month):
    rows = compare_spending_vs_budget(conn, month)
    if not rows:
        print("No data for this month.")
        return
    print(f"Spending vs Budget for {month}:")
    print("{:<15} {:>10} {:>12} {:>12}".format('Category', 'Spent', 'Budget', 'Status'))
    print('-'*52)
    for r in rows:
        status = 'OK'
        if r['budget'] is None:
            status = 'No budget'
            budget_disp = '-' 
        else:
            budget_disp = f"{r['budget']:.2f}"
            if r['spent'] > r['budget']:
                status = 'OVER'
        print("{:<15} {:>10.2f} {:>12} {:>12}".format(r['category'], r['spent'], budget_disp, status))


def interactive_menu(conn):
    HELP = """
Commands:
  1) add expense        - Log an expense interactively
  2) set budget         - Set budget for a category for a month (YYYY-MM)
  3) show total         - Show total spending for a month (YYYY-MM)
  4) compare            - Compare spending vs budget for a month (YYYY-MM)
  5) categories         - List categories
  6) add category       - Add a new category
  7) list budgets       - List all budgets
  8) export             - Export expenses to CSV
  9) exit               - Quit
"""
    print("Welcome to Expense Tracker")
    print(HELP)
    while True:
        try:
            cmd = input('> ').strip().lower()
        except (EOFError, KeyboardInterrupt):
            print('\nExiting...')
            break
        if cmd in ('1', 'add expense', 'add'):
            try:
                date_str = input('Date (YYYY-MM-DD) [today]: ').strip()
                if not date_str:
                    date_str = date.today().isoformat()
                amount_s = input('Amount: ').strip()
                amount = float(amount_s)
                cats = list_categories(conn)
                print('Categories:', ', '.join(cats))
                category = input('Category: ').strip()
                if not category:
                    print('Category is required.')
                    continue
                note = input('Note (optional): ').strip()
                add_expense(conn, date_str, amount, category, note or None)
            except Exception as e:
                print('Error adding expense:', e)
        elif cmd in ('2', 'set budget', 'budget'):
            try:
                cats = list_categories(conn)
                print('Categories:', ', '.join(cats))
                category = input('Category: ').strip()
                month = input('Month (YYYY-MM): ').strip()
                amt = float(input('Amount: ').strip())
                set_budget(conn, category, month, amt)
            except Exception as e:
                print('Error setting budget:', e)
        elif cmd in ('3', 'show total', 'total'):
            try:
                month = input('Month (YYYY-MM): ').strip()
                print_report_total_month(conn, month)
            except Exception as e:
                print('Error:', e)
        elif cmd in ('4', 'compare'):
            try:
                month = input('Month (YYYY-MM): ').strip()
                print_report_compare(conn, month)
            except Exception as e:
                print('Error:', e)
        elif cmd in ('5', 'categories'):
            print('Categories:')
            for c in list_categories(conn):
                print('-', c)
        elif cmd in ('6', 'add category'):
            try:
                name = input('New category name: ').strip()
                add_category(conn, name)
            except Exception as e:
                print('Error adding category:', e)
        elif cmd in ('7', 'list budgets'):
            rows = list_budgets(conn)
            if not rows:
                print('No budgets set.')
            else:
                for r in rows:
                    print(f"{r['month']} | {r['category']} | {r['amount']:.2f}")
        elif cmd in ('8', 'export'):
            try:
                month = input('Month (YYYY-MM) or blank for all: ').strip()
                path = input('CSV path [expenses.csv]: ').strip() or 'expenses.csv'
                export_expenses_csv(conn, path, month or None)
            except Exception as e:
                print('Error exporting:', e)
        elif cmd in ('9', 'exit', 'quit'):
            print('Goodbye!')
            break
        elif cmd in ('help', '?'):
            print(HELP)
        else:
            print('Unknown command. Type "help" for commands.')


if __name__ == '__main__':
    conn = connect_db()
    initialize_db(conn)
    # allow quick commands via CLI args for automation
    if len(sys.argv) > 1:
        # quick non-interactive operations
        arg = sys.argv[1]
        if arg == 'add':
            # usage: python expense_tracker.py add 2025-12-03 12.50 Food "note"
            try:
                _, _, date_s, amt_s, category = sys.argv[:5]
                note = ' '.join(sys.argv[5:]) if len(sys.argv) > 5 else None
                add_expense(conn, date_s, float(amt_s), category, note, silent=False)
            except Exception as e:
                print('Error:', e)
        elif arg == 'report_total':
            # python expense_tracker.py report_total 2025-12
            month = sys.argv[2]
            print_report_total_month(conn, month)
        elif arg == 'compare':
            month = sys.argv[2]
            print_report_compare(conn, month)
        else:
            print('Unknown argument.')
    else:
        interactive_menu(conn)
