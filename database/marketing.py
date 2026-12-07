from datetime import datetime, timedelta
from secrets import token_hex
from database.db import get_connection
from integrations.whatsapp import enqueue

def coupon(c,customer_id,kind,days=14):
    code='GASTRO-'+token_hex(4).upper()
    expires=(datetime.now()+timedelta(days=days)).date().isoformat()
    c.execute('INSERT INTO coupons(customer_id,code,kind,expires_at) VALUES(?,?,?,?)',(customer_id,code,kind,expires))
    return code,expires

def welcome(customer_id):
    with get_connection() as c:
        code,expires=coupon(c,customer_id,'Free appetizer')
        enqueue(c,customer_id,f'Welcome to WOSCE Café! Free appetizer on your next visit. Code: {code}. Valid through {expires}.','welcome')
        return code

def draft_campaign(body):
    body=body.strip()
    if not body or len(body)>1200: raise ValueError('Enter an offer of 1–1200 characters.')
    with get_connection() as c: return c.execute('INSERT INTO campaigns(body) VALUES(?)',(body,)).lastrowid

def approve_campaign(campaign_id):
    with get_connection() as c:
        c.execute('BEGIN IMMEDIATE')
        row=c.execute("SELECT * FROM campaigns WHERE id=? AND status='draft'",(campaign_id,)).fetchone()
        if not row: return 0
        customers=c.execute('SELECT id FROM customers WHERE marketing_consent=1').fetchall()
        for r in customers: enqueue(c,r['id'],row['body'],'campaign')
        c.execute("UPDATE campaigns SET status='simulated sent' WHERE id=?",(campaign_id,))
        return len(customers)

def staff_request(customer_id,kind,detail,draft=None):
    with get_connection() as c: return c.execute('INSERT INTO staff_requests(customer_id,kind,detail,draft) VALUES(?,?,?,?)',(customer_id,kind,detail[:1500],draft)).lastrowid

def approve_staff(request_id):
    with get_connection() as c:
        c.execute('BEGIN IMMEDIATE')
        r=c.execute("SELECT * FROM staff_requests WHERE id=? AND status='pending'",(request_id,)).fetchone()
        if not r: return False
        if r['draft']: enqueue(c,r['customer_id'],r['draft'],'staff_reply')
        c.execute("UPDATE staff_requests SET status='reviewed' WHERE id=?",(request_id,))
        return True

def simulate_event(customer_id,kind):
    with get_connection() as c:
        c.execute('BEGIN IMMEDIATE')
        r=c.execute('SELECT * FROM customers WHERE id=?',(customer_id,)).fetchone()
        if not r: raise ValueError('Guest not found.')
        if kind not in ('birthday','inactivity','visit'): raise ValueError('Unknown event.')
        if kind!='visit' and not r['marketing_consent']: return 'Skipped: guest has not opted in to marketing.'
        # One simulated event of each type per guest, to avoid duplicate demo messages.
        if not c.execute('INSERT OR IGNORE INTO automation_events VALUES(?,?,?)',(customer_id,kind,'demo-once')).rowcount: return 'This demo event was already processed.'
        if kind=='visit':
            c.execute('UPDATE customers SET total_visits=total_visits+1,last_visit_at=CURRENT_TIMESTAMP WHERE id=?',(customer_id,))
            enqueue(c,customer_id,'Thank you for visiting! We welcome honest feedback. [Demo review link placeholder — no real listing.]','review')
        else:
            offer='Free birthday dessert' if kind=='birthday' else 'Welcome back: free appetizer'
            code,expires=coupon(c,customer_id,offer)
            enqueue(c,customer_id,f'{offer}. Code: {code}. Valid through {expires}.','birthday' if kind=='birthday' else 'retention')
        return 'Simulated event processed.'

def dashboard_data():
    with get_connection() as c:
        return {name:[dict(r) for r in c.execute(query)] for name,query in {
          'customers':'SELECT * FROM customers ORDER BY id DESC',
          'campaigns':'SELECT * FROM campaigns ORDER BY id DESC',
          'requests':'SELECT s.*,c.name FROM staff_requests s JOIN customers c ON c.id=s.customer_id ORDER BY s.id DESC',
          'messages':'SELECT m.*,c.name FROM messages m JOIN customers c ON c.id=m.customer_id ORDER BY m.id DESC LIMIT 100',
          'coupons':'SELECT * FROM coupons ORDER BY id DESC',
        }.items()}
