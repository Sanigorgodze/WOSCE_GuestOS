"""Demo transport: records simulated deliveries only; never contacts WhatsApp."""
from database.db import get_connection

def enqueue(c, customer_id, body, kind):
    c.execute('INSERT INTO messages(customer_id,body,kind,delivery) VALUES(?,?,?,?)',(customer_id,body,kind,'simulated'))

def inbox(customer_id):
    with get_connection() as c: return [dict(r) for r in c.execute('SELECT * FROM messages WHERE customer_id=? ORDER BY id DESC',(customer_id,))]
