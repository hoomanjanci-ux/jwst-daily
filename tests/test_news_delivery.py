import unittest,sys,tempfile,json
from pathlib import Path
from unittest.mock import patch,Mock
from datetime import datetime,timezone
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pipeline'))
import news_delivery as d
import news_rss as n
import telegram_publish as tg

class DeliveryTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
  self.path=Path(self.temp.name)/'receipts.json';self.p=patch.object(d,'PATH',self.path);self.p.start();self.addCleanup(self.p.stop)
 def test_identity_tracking_fragment_and_slash(self):
  self.assertEqual(d.identity('http://www.nasa.gov/story/?utm_source=x#section'),d.identity('https://nasa.gov/story'))
 def test_checkpoint_failure_no_send(self):
  send=Mock();cp=Mock(side_effect=RuntimeError('checkpoint failed'))
  with self.assertRaises(RuntimeError):d.deliver({},'https://nasa.gov/a','fa','text','dummy','chat',cp,send)
  send.assert_not_called()
 def test_one_send_then_block_after_restart(self):
  send=Mock(return_value={'ok':True,'result':{'message_id':42}});cp=Mock();ledger={}
  d.deliver(ledger,'https://nasa.gov/a','en','text','dummy','chat',cp,send)
  self.assertIsNone(d.deliver(d.load(),'https://nasa.gov/a/','en','text','dummy','chat',cp,send));self.assertEqual(send.call_count,1)
 def test_ambiguous_timeout_is_held_not_retried(self):
  send=Mock(side_effect=TimeoutError());ledger={}
  with self.assertRaises(TimeoutError):d.deliver(ledger,'https://nasa.gov/a','fa','text','dummy','chat',lambda:None,send)
  self.assertTrue(d.blocked(d.load(),'https://nasa.gov/a','fa'));self.assertFalse(d.blocked(d.load(),'https://nasa.gov/a','en'))
 def test_missing_receipt_never_marked_sent(self):
  with self.assertRaises(RuntimeError):d.deliver({},'https://nasa.gov/a','fa','text','dummy','chat',lambda:None,Mock(return_value=[]))
  self.assertEqual(d.load()[d.identity('https://nasa.gov/a')]['fa']['status'],'unverified')
 def test_post_send_checkpoint_failure_still_blocks(self):
  cp=Mock(side_effect=[None,RuntimeError('lost push')]);ledger={};send=Mock(return_value={'ok':True,'result':{'message_id':7}})
  with self.assertRaises(RuntimeError):d.deliver(ledger,'https://nasa.gov/a','fa','text','dummy','chat',cp,send)
  self.assertTrue(d.blocked(d.load(),'https://nasa.gov/a','fa'))
 def test_corrupt_ledger_fails_closed(self):
  self.path.write_text('{bad')
  with self.assertRaises(ValueError):d.load()
 def test_explicit_rejection_can_retry(self):
  import requests
  response=Mock(status_code=429);err=requests.HTTPError(response=response)
  with self.assertRaises(requests.HTTPError):d.deliver({},'https://nasa.gov/a','fa','text','dummy','chat',lambda:None,Mock(side_effect=err))
  self.assertFalse(d.blocked(d.load(),'https://nasa.gov/a','fa'))
 def test_send_once_does_not_retry_server_error(self):
  import requests
  r=Mock();r.raise_for_status.side_effect=requests.HTTPError()
  with patch.object(tg,'_post',return_value=r)as post:
   with self.assertRaises(requests.HTTPError):tg.send_message_once('dummy','chat','text')
   self.assertEqual(post.call_count,1)
 def test_same_url_different_titles_is_not_sent_twice(self):
  item={'id':'https://nasa.gov/webb','link':'https://nasa.gov/webb','title':'Webb space telescope observes new galaxy','summary':'The telescope observed a distant galaxy in infrared light and recorded a detailed new image.','dt':datetime.now(timezone.utc),'date':'2026-01-01','source':'NASA','source_fa':'ناسا'}
  with patch.object(n,'fetch_feed',return_value=[item]),patch.object(n,'_fa_rewrite',return_value=None),patch.object(tg,'send_message_once',return_value={'ok':True,'result':{'message_id':1}})as send:
   n.publish({},'dummy',[('en_official','chat','en')],checkpoint=lambda:None)
   n.publish({},'dummy',[('en_official','chat','en')],checkpoint=lambda:None)
   self.assertEqual(send.call_count,1)
 def test_apod_preamble_removed(self):
  value=n._clean_summary('Discover the cosmos! Each day a different image or photograph is featured, along with a brief explanation written by a professional astronomer. Actual science explanation here.')
  self.assertNotIn('Discover',value);self.assertIn('Actual science',value)
 def test_garbled_schedule_is_held(self):
  self.assertFalse(n._usable_summary({'summary':'NASA program Monday 11:45 AMOpening Meeting 12:15 PMNext activity mixed together'*2}))
 def test_prose_with_two_event_times_is_not_a_schedule(self):
  self.assertTrue(n._usable_summary({'summary':'Cygnus was installed at 5:37 a.m. after capture at 2:54 a.m. using the robotic arm.'}))
 def test_robotic_capture_not_photography(self):
  self.assertEqual(n._scientific_terms('They will capture Cygnus with the Canadarm2 robotic arm.','فضاپیما را به تصویر می‌کشند'),'فضاپیما را می‌گیرند')
  self.assertEqual(n._scientific_terms('The camera captured a photo.','به تصویر کشید'),'به تصویر کشید')
if __name__=='__main__':unittest.main()
