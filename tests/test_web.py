"""Flask smoke test with offline mode; requires requirements.txt to be installed."""
import os, tempfile, unittest
from pathlib import Path

class WebTest(unittest.TestCase):
    def test_demo(self):
        import config
        old_path,old_mode=config.DB_PATH,config.DEMO_OFFLINE
        with tempfile.TemporaryDirectory() as tmp:
            config.DB_PATH=Path(tmp)/'web.db'; config.DEMO_OFFLINE=True
            try:
                from app import app,OWNER_KEY
                from agents import service
                from rag import retriever
                service.DEMO_OFFLINE=True; retriever.DEMO_OFFLINE=True
                app.config['TESTING']=True
                client=app.test_client(); self.assertEqual(client.get('/').status_code,200)
                self.assertEqual(client.get('/owner/live').status_code,403)
                with client.session_transaction() as s: csrf=s['csrf']
                self.assertEqual(client.post('/register',data={'name':'Judge Demo','consent':'yes','csrf':csrf}).status_code,302)
                self.assertEqual(client.get('/chat').status_code,200)
                self.assertEqual(client.get('/qr.png').mimetype,'image/png')
                hdr={'X-CSRF-Token':csrf}
                response=client.post('/api/chat',json={'message':'Book a table for 4 guests tomorrow at 19:00'},headers=hdr).get_json()
                self.assertTrue(response['pending'])
                r=client.post('/api/confirm',json={'token':response['pending']['token'],'approved':True},headers=hdr)
                self.assertIn('Confirmed reservation',r.get_json()['reply'])
                self.assertEqual(client.post('/owner/action',data={'csrf':csrf,'action':'manual_draft','instruction':'Offer'}).status_code,403)
                client.post('/owner/login',data={'csrf':csrf,'key':OWNER_KEY})
                self.assertEqual(client.get('/owner').status_code,200)
                live=client.get('/owner/live')
                self.assertIn(b'Judge Demo',live.data)
                self.assertIn(b'Reservation confirmed',live.data)
                self.assertEqual(live.headers['Cache-Control'],'no-store')
                other=app.test_client(); other.get('/')
                with other.session_transaction() as session: other_csrf=session['csrf']
                other.post('/register',data={'name':'Second Judge','csrf':other_csrf})
                self.assertIn(b'Second Judge',client.get('/owner/live').data)
                self.assertEqual(other.get('/owner/live').status_code,403)
                self.assertEqual(client.post('/owner/action',data={'csrf':csrf,'action':'manual_draft','instruction':'Offer'}).status_code,302)
            finally: config.DB_PATH=old_path; config.DEMO_OFFLINE=old_mode

if __name__=='__main__': unittest.main()
