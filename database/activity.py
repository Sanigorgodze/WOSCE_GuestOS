"""Owner-visible demo activity metadata, not chat transcripts."""
from database.db import get_connection


def record_activity(customer_id, event):
    with get_connection() as c:
        c.execute('INSERT INTO demo_activity(customer_id,event) VALUES (?,?)', (customer_id,event))


def live_activity():
    with get_connection() as c:
        events = [dict(r) for r in c.execute('SELECT a.*,c.name FROM demo_activity a JOIN customers c ON c.id=a.customer_id ORDER BY a.id DESC LIMIT 30')]
        pending = [dict(r) for r in c.execute('SELECT p.customer_id,p.party_size,p.date,p.time,c.name FROM pending_bookings p JOIN customers c ON c.id=p.customer_id ORDER BY p.customer_id DESC')]
        return events, pending
