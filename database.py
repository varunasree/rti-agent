import psycopg2
import os
from dotenv import load_dotenv
from datetime import date, timedelta

load_dotenv()

def get_connection():
    return psycopg2.connect(os.getenv("DATABASE_URL"))

def save_rti_case(phone_number, citizen_name, problem_text, department, 
                   level, city, pio_details, rti_letter):
    conn = get_connection()
    cur = conn.cursor()
    filing_date = str(date.today())
    deadline_date = str(date.today() + timedelta(days=30))
    cur.execute("""
        INSERT INTO rti_cases 
        (phone_number, citizen_name, problem_text, department, level, city, 
         pio_details, rti_letter, filing_date, deadline_date, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING id
    """, (phone_number, citizen_name, problem_text, department, level, city,
          pio_details, rti_letter, filing_date, deadline_date, 'awaiting_reply'))
    case_id = cur.fetchone()[0]
    conn.commit()
    cur.close()
    conn.close()
    return case_id, deadline_date

def get_all_cases():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM rti_cases ORDER BY created_at DESC")
    cases = cur.fetchall()
    cur.close()
    conn.close()
    return cases

def get_case_by_id(case_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM rti_cases WHERE id = %s", (case_id,))
    case = cur.fetchone()
    cur.close()
    conn.close()
    return case

def get_pending_cases_near_deadline():
    conn = get_connection()
    cur = conn.cursor()
    reminder_date = str(date.today() + timedelta(days=2))
    cur.execute("""
        SELECT * FROM rti_cases 
        WHERE status = 'awaiting_reply' 
        AND deadline_date = %s
    """, (reminder_date,))
    cases = cur.fetchall()
    cur.close()
    conn.close()
    return cases

def get_expired_cases():
    conn = get_connection()
    cur = conn.cursor()
    today = str(date.today())
    cur.execute("""
        SELECT * FROM rti_cases 
        WHERE status = 'awaiting_reply' 
        AND deadline_date < %s
    """, (today,))
    cases = cur.fetchall()
    cur.close()
    conn.close()
    return cases

def update_case_status(case_id, status, appeal_letter=None):
    conn = get_connection()
    cur = conn.cursor()
    if appeal_letter:
        cur.execute("""
            UPDATE rti_cases 
            SET status = %s, appeal_letter = %s, appeal_filed_date = %s
            WHERE id = %s
        """, (status, appeal_letter, str(date.today()), case_id))
    else:
        cur.execute(
            "UPDATE rti_cases SET status = %s WHERE id = %s", 
            (status, case_id)
        )
    conn.commit()
    cur.close()
    conn.close()

def get_dashboard_stats():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM rti_cases")
    total = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM rti_cases WHERE status = 'awaiting_reply'")
    pending = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM rti_cases WHERE status = 'resolved'")
    resolved = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM rti_cases WHERE status = 'appeal_filed'")
    appeals = cur.fetchone()[0]
    cur.close()
    conn.close()
    return total, pending, resolved, appeals