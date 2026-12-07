from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from secrets import token_urlsafe
from database.db import get_connection, init_db
from config import RESTAURANT_TIMEZONE, RESERVATION_DURATION, OPENING_HOUR, CLOSING_HOUR

def init_reservations(): init_db()

def get_reservation_period(date, time):
    start=datetime.strptime(f'{date} {time}', '%Y-%m-%d %H:%M')
    end=start+timedelta(minutes=RESERVATION_DURATION)
    now=datetime.now(ZoneInfo(RESTAURANT_TIMEZONE)).replace(tzinfo=None)
    if start<now: raise ValueError('Cannot book in the past.')
    if start<start.replace(hour=OPENING_HOUR,minute=0) or end>start.replace(hour=CLOSING_HOUR,minute=0): raise ValueError('Reservations must fit within 12:00–22:00; last start is 20:30.')
    return start.isoformat(timespec='minutes'),end.isoformat(timespec='minutes')

def _available(c,party_size,start,end):
    if not 1<=party_size<=8: raise ValueError('Party size must be 1–8.')
    return [dict(r) for r in c.execute('''SELECT * FROM restaurant_tables t WHERE capacity>=? AND NOT EXISTS(SELECT 1 FROM reservations r WHERE r.table_id=t.id AND r.status='confirmed' AND r.start_time<? AND r.end_time>?) ORDER BY capacity,id''',(party_size,end,start))]

def get_available_tables(party_size,date,time):
    start,end=get_reservation_period(date,time)
    with get_connection() as c: return _available(c,party_size,start,end)

def _create(c,customer_id,party_size,date,time):
    start,end=get_reservation_period(date,time)
    existing=c.execute("SELECT * FROM reservations WHERE customer_id=? AND party_size=? AND start_time=? AND status='confirmed'",(customer_id,party_size,start)).fetchone()
    if existing: return dict(existing)
    tables=_available(c,party_size,start,end)
    if not tables: return None
    rid=c.execute('INSERT INTO reservations(customer_id,table_id,party_size,start_time,end_time) VALUES(?,?,?,?,?)',(customer_id,tables[0]['id'],party_size,start,end)).lastrowid
    return dict(c.execute('SELECT * FROM reservations WHERE id=?',(rid,)).fetchone())

def create_reservation(customer_id,party_size,date,time):
    with get_connection() as c:
        c.execute('BEGIN IMMEDIATE')
        return _create(c,customer_id,party_size,date,time)

def propose(customer_id,party_size,date,time):
    if not get_available_tables(party_size,date,time): return None
    with get_connection() as c:
        token=token_urlsafe(18)
        c.execute('INSERT INTO pending_bookings VALUES(?,?,?,?,?) ON CONFLICT(customer_id) DO UPDATE SET token=excluded.token,party_size=excluded.party_size,date=excluded.date,time=excluded.time',(customer_id,token,party_size,date,time))
        return {'token':token,'party_size':party_size,'date':date,'time':time}

def get_pending(customer_id):
    with get_connection() as c:
        row=c.execute('SELECT token,party_size,date,time FROM pending_bookings WHERE customer_id=?',(customer_id,)).fetchone()
        return dict(row) if row else None

def confirm(customer_id, token, approved):
    with get_connection() as c:
        c.execute('BEGIN IMMEDIATE')
        p=c.execute('SELECT * FROM pending_bookings WHERE customer_id=? AND token=?',(customer_id,token)).fetchone()
        if not p: raise ValueError('This proposal has expired or was already handled.')
        result=_create(c,customer_id,p['party_size'],p['date'],p['time']) if approved else None
        c.execute('DELETE FROM pending_bookings WHERE customer_id=?',(customer_id,))
        return result

def get_all_reservations():
    with get_connection() as c: return [dict(r) for r in c.execute('SELECT r.*,c.name customer_name FROM reservations r JOIN customers c ON c.id=r.customer_id ORDER BY start_time')]
