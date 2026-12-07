import tempfile, unittest
from pathlib import Path
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
import config
from database.db import init_db,get_connection
from database.crm import register_customer,get_customer
from database.reservations import get_available_tables,propose,confirm,get_pending
from database.marketing import welcome,draft_campaign,approve_campaign,simulate_event,staff_request,approve_staff
from integrations.whatsapp import inbox

class CoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.old=config.DB_PATH
        config.DB_PATH=Path(self.tmp.name)/'test.db'; init_db()
        self.a=register_customer('Demo A',marketing_consent=True); self.b=register_customer('Demo B')
        self.date=(datetime.now(ZoneInfo('Asia/Tbilisi'))+timedelta(days=1)).date().isoformat()
    def tearDown(self):
        config.DB_PATH=self.old; self.tmp.cleanup()
    def test_booking_confirmation_and_overlap(self):
        p=propose(self.a,8,self.date,'19:00'); self.assertTrue(p)
        self.assertEqual(len(get_available_tables(8,self.date,'19:00')),1)
        with self.assertRaises(ValueError): confirm(self.b,p['token'],True)
        r=confirm(self.a,p['token'],True); self.assertEqual(r['table_id'],10)
        self.assertIsNone(get_pending(self.a))
        self.assertEqual(get_available_tables(8,self.date,'19:30'),[])
        self.assertEqual(len(get_available_tables(8,self.date,'20:30')),1)
        with self.assertRaises(ValueError): confirm(self.a,p['token'],True)
    def test_decline(self):
        p=propose(self.a,4,self.date,'19:00'); self.assertIsNone(confirm(self.a,p['token'],False))
        self.assertEqual(len(get_available_tables(4,self.date,'19:00')),7)
    def test_invalid_hours(self):
        with self.assertRaises(ValueError): get_available_tables(4,self.date,'21:00')
    def test_campaign_and_events(self):
        code=welcome(self.a); self.assertIn(code,inbox(self.a)[0]['body'])
        cid=draft_campaign('Demo pizza offer'); self.assertEqual(approve_campaign(cid),1); self.assertEqual(approve_campaign(cid),0)
        self.assertFalse(inbox(self.b)); self.assertIn('Skipped',simulate_event(self.b,'birthday'))
        self.assertIn('processed',simulate_event(self.a,'birthday')); self.assertIn('already',simulate_event(self.a,'birthday'))
        simulate_event(self.a,'visit'); self.assertEqual(get_customer(self.a)['total_visits'],1)
    def test_staff_approval(self):
        rid=staff_request(self.a,'complaint','test','Draft apology'); self.assertFalse(inbox(self.a))
        self.assertTrue(approve_staff(rid)); self.assertFalse(approve_staff(rid)); self.assertEqual(inbox(self.a)[0]['body'],'Draft apology')

if __name__=='__main__': unittest.main()
