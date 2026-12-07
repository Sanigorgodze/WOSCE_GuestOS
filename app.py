import os, secrets, io, hmac
from datetime import datetime
from flask import Flask, render_template, request, session, redirect, url_for, jsonify, abort, send_file, flash
import qrcode
import config
from database.db import init_db
from database.activity import record_activity, live_activity
from database.crm import register_customer,get_customer
from database.reservations import get_pending,confirm,get_all_reservations
from database.marketing import welcome,draft_campaign,approve_campaign,approve_staff,simulate_event,dashboard_data
from integrations.whatsapp import inbox
from agents.service import reply,marketing_copy

app=Flask(__name__)
app.secret_key=os.getenv('FLASK_SECRET_KEY') or secrets.token_hex(32)
app.config.update(SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Lax',MAX_CONTENT_LENGTH=32*1024)
OWNER_KEY=os.getenv('OWNER_KEY') or secrets.token_urlsafe(12)
init_db()

@app.before_request
def csrf_guard():
    if 'csrf' not in session: session['csrf']=secrets.token_urlsafe(24)
    if request.method=='POST':
        supplied=request.headers.get('X-CSRF-Token') or request.form.get('csrf','')
        if not hmac.compare_digest(supplied,session['csrf']): abort(403)

@app.context_processor
def context(): return {'offline':config.DEMO_OFFLINE,'csrf':session.get('csrf','')}

def guest():
    cid=session.get('customer_id')
    if not cid or not get_customer(cid): abort(401)
    return cid

def owner():
    if not session.get('owner'): abort(403)

@app.get('/')
def index(): return render_template('index.html',customer=get_customer(session.get('customer_id')))

@app.post('/register')
def register():
    try:
        month=request.form.get('month'); day=request.form.get('day')
        cid=register_customer(request.form.get('name',''),birthday_month=int(month) if month else None,birthday_day=int(day) if day else None,marketing_consent=request.form.get('consent')=='yes')
        welcome(cid)
        record_activity(cid, "Registered · welcome coupon issued")
    except ValueError as e:
        flash(str(e)); return redirect(url_for('index'))
    session['customer_id']=cid; session['thread_id']=secrets.token_hex(16)
    return redirect(url_for('chat_page'))

@app.get('/chat')
def chat_page():
    if not session.get('customer_id') or not get_customer(session.get('customer_id')): return redirect(url_for('index'))
    return render_template('chat.html',customer=get_customer(guest()))

@app.post('/api/chat')
def chat_api():
    cid=guest(); data=request.get_json(silent=True) or {}; text=data.get('message','')
    if not isinstance(text,str) or not text.strip() or len(text)>1200: return jsonify(error='Enter a message of 1–1200 characters.'),400
    if get_pending(cid): return jsonify(reply='Please confirm or decline the pending reservation first.',pending=get_pending(cid))
    record_activity(cid, "Guest message received")
    try: response=reply(cid,session['thread_id'],text.strip())
    except Exception:
        record_activity(cid, 'Agent unavailable')
        app.logger.exception('Agent error'); return jsonify(error='Agent unavailable. Check Ollama and model installation in the server terminal.'),503
    record_activity(cid, "Assistant replied" if not config.DEMO_OFFLINE else "Offline assistant replied")
    return jsonify(reply=str(response),pending=get_pending(cid))

@app.get('/api/status')
def status():
    cid=guest(); return jsonify(pending=get_pending(cid),inbox=inbox(cid))

@app.post('/api/confirm')
def confirm_api():
    cid=guest(); data=request.get_json(silent=True) or {}; approved=data.get('approved')
    if not isinstance(approved,bool) or not isinstance(data.get('token'),str): return jsonify(error='Invalid confirmation.'),400
    try: r=confirm(cid,data['token'],approved)
    except ValueError as e: return jsonify(error=str(e)),400
    summary=(f"Confirmed reservation #{r['id']}: table {r['table_id']}, {r['party_size']} guests, {r['start_time'].replace('T',' ')}." if r else ('Table no longer available.' if approved else 'Reservation declined. Nothing was booked.'))
    record_activity(cid, "Reservation confirmed" if r else ("Reservation unavailable" if approved else "Reservation declined"))
    if not config.DEMO_OFFLINE:
        try:
            from agents.graph import record_confirmation
            record_confirmation(cid,session['thread_id'],summary)
        except Exception: app.logger.exception('Could not update conversation memory')
    return jsonify(reply=summary,pending=None)

@app.get('/qr.png')
def qr():
    base=config.PUBLIC_BASE_URL or request.url_root
    buffer=io.BytesIO(); qrcode.make(base.rstrip('/')+'/').save(buffer,format='PNG'); buffer.seek(0)
    return send_file(buffer,mimetype='image/png')

@app.get('/owner')
def owner_page():
    if not session.get('owner'): return render_template('login.html')
    return render_template('owner.html', **owner_snapshot())


def owner_snapshot():
    data=dashboard_data(); reservations=get_all_reservations()
    from database.db import get_connection
    with get_connection() as c:
        report={
            'guests':c.execute("SELECT count(*) FROM customers WHERE created_at >= datetime('now','-7 days')").fetchone()[0],
            'bookings':c.execute("SELECT count(*) FROM reservations WHERE created_at >= datetime('now','-7 days') AND status='confirmed'").fetchone()[0],
            'birthday':c.execute("SELECT count(*) FROM messages WHERE kind='birthday' AND created_at >= datetime('now','-7 days')").fetchone()[0],
            'review':c.execute("SELECT count(*) FROM messages WHERE kind='review' AND created_at >= datetime('now','-7 days')").fetchone()[0],
        }
    events, pending = live_activity()
    return dict(data=data,reservations=reservations,report=report,events=events,pending=pending)

@app.get('/owner/live')
def owner_live():
    owner()
    return render_template('owner_live.html', **owner_snapshot()), 200, {'Cache-Control':'no-store'}

@app.post('/owner/login')
def owner_login():
    if hmac.compare_digest(request.form.get('key',''),OWNER_KEY): session['owner']=True; return redirect(url_for('owner_page'))
    flash('Incorrect owner key.'); return redirect(url_for('owner_page'))

@app.post('/owner/logout')
def owner_logout(): session.pop('owner',None); return redirect(url_for('owner_page'))

@app.post('/owner/action')
def owner_action():
    owner(); action=request.form.get('action')
    try:
        if action=='draft':
            instruction=request.form.get('instruction','').strip()
            if not instruction or len(instruction)>600: raise ValueError('Enter an offer of 1–600 characters.')
            draft_campaign(marketing_copy(instruction)); flash('Campaign draft created. Review before sending.')
        elif action=='manual_draft': draft_campaign(request.form.get('instruction','')); flash('Manual campaign draft created.')
        elif action=='approve': flash(f'Simulated campaign delivered to {approve_campaign(int(request.form["id"]))} opted-in guests.')
        elif action=='staff': approve_staff(int(request.form['id'])); flash('Staff request reviewed.')
        elif action=='event': flash(simulate_event(int(request.form['id']),request.form['kind']))
        else: abort(400)
    except (ValueError,KeyError) as e: flash(str(e))
    except Exception: app.logger.exception('Owner action failed'); flash('Action failed. Check Ollama or try a manual draft.')
    return redirect(url_for('owner_page'))

if __name__=='__main__':
    print(f'Owner dashboard key: {OWNER_KEY}',flush=True)
    print('WhatsApp transport: SIMULATED ONLY',flush=True)
    app.run(host='0.0.0.0', port=5000, debug=False)
