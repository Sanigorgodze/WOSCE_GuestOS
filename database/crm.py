from datetime import date
from database.db import get_connection

def register_customer(name, whatsapp_number=None, birthday_month=None, birthday_day=None, marketing_consent=False):
    name = name.strip()
    if not name or len(name)>80: raise ValueError('Enter a demo name (1–80 characters).')
    if birthday_month is not None or birthday_day is not None:
        if birthday_month is None or birthday_day is None: raise ValueError('Enter both birthday month and day.')
        date(2000, birthday_month, birthday_day)
    with get_connection() as c:
        return c.execute('INSERT INTO customers(name,whatsapp_number,birthday_month,birthday_day,marketing_consent) VALUES(?,?,?,?,?)', (name, whatsapp_number, birthday_month,birthday_day,int(marketing_consent))).lastrowid

def get_customer(customer_id):
    with get_connection() as c:
        row=c.execute('SELECT * FROM customers WHERE id=?',(customer_id,)).fetchone()
        return dict(row) if row else None

def get_all_customers():
    with get_connection() as c: return [dict(r) for r in c.execute('SELECT * FROM customers ORDER BY id DESC')]

def get_marketing_customers():
    return [r for r in get_all_customers() if r['marketing_consent']]

def record_visit(customer_id):
    with get_connection() as c:
        return c.execute('UPDATE customers SET total_visits=total_visits+1,last_visit_at=CURRENT_TIMESTAMP WHERE id=?',(customer_id,)).rowcount==1
