import sqlite3
from datetime import datetime

def init_db():
    conn = sqlite3.connect("tickets.db")
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT,
            category TEXT,
            severity TEXT,
            priority TEXT,
            status TEXT,
            assigned_to TEXT,
            confidence REAL,
            screenshot TEXT,
            created_at TEXT
        )
    """)

    conn.commit()
    conn.close()


def add_ticket(description, category, severity, priority,
               status, assigned_to, confidence, screenshot):

    conn = sqlite3.connect("tickets.db")
    cursor = conn.cursor()

    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cursor.execute("""
        INSERT INTO tickets
        (description, category, severity, priority,
         status, assigned_to, confidence, screenshot, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (description, category, severity, priority,
          status, assigned_to, confidence, screenshot, created_at))

    conn.commit()
    conn.close()


def get_all_tickets():
    conn = sqlite3.connect("tickets.db")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM tickets")
    tickets = cursor.fetchall()
    conn.close()
    return tickets


def get_ticket(ticket_id):
    conn = sqlite3.connect("tickets.db")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,))
    ticket = cursor.fetchone()
    conn.close()
    return ticket


def update_status(ticket_id, new_status):
    conn = sqlite3.connect("tickets.db")
    cursor = conn.cursor()
    cursor.execute("UPDATE tickets SET status = ? WHERE id = ?",
                   (new_status, ticket_id))
    conn.commit()
    conn.close()


def delete_ticket(ticket_id):
    conn = sqlite3.connect("tickets.db")
    cursor = conn.cursor()
    cursor.execute("DELETE FROM tickets WHERE id = ?", (ticket_id,))
    conn.commit()
    conn.close()