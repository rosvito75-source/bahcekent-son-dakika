import datetime as dt,unittest,urllib.error
from municipality import events_from_detail,venue_links,notice_from_detail,ticket_root,event_image_url,VENUE,TICKET
NOW=dt.datetime(2026,12,29,0,0,tzinfo=dt.timezone.utc)
class MunicipalTest(unittest.TestCase):
 def card(self,day,month='Ocak 2027',place='Bahçeşehir Kültür Sanat Merkezi',extra='Bilet Al'):
  return f'<div class="event-card"><div>{day}</div><div>{month}</div><div>13:00</div><div>Sinbad Çocuk Müzikali</div><div>Mekan: {place} / Salon</div><span>100,00 ₺\'den başlayan fiyatlarla</span><a>{extra}</a></div>'.encode()
 def test_future_local(self):
  items=events_from_detail(self.card(3),'https://bilet.basaksehir.bel.tr/etkinlik/1/test',NOW)
  self.assertEqual(len(items),1);self.assertEqual(items[0]['start'],'2027-01-03 13:00')
 def test_expired_wrong_area_soldout(self):
  for b in [self.card(28,'Aralık 2026'),self.card(3,place='Başka Salon'),self.card(3,extra='Biletler Tükendi')]:
   self.assertEqual(events_from_detail(b,'https://bilet.basaksehir.bel.tr/etkinlik/1/test',NOW),[])
 def test_allowed_links(self):
  self.assertEqual(venue_links(b'<a href="/etkinlik/3/test">Test</a><a href="https://other.site/">Bad</a>'),['https://bilet.basaksehir.bel.tr/etkinlik/3/test'])
 def test_event_image_host_and_path(self):
  self.assertEqual(event_image_url(b'<meta property="og:image" content="/upload/etkinlik/2026/a.jpg">'),TICKET+'upload/etkinlik/2026/a.jpg')
  self.assertEqual(event_image_url(b'<meta property="og:image" content="https://evil.test/a.jpg">'),'')
  self.assertEqual(event_image_url(b'<meta property="og:image" content="/upload/etkinlik/../a.jpg">'),'')
 def test_temporary_ticket_failure(self):
  seen=[]
  def fetch(url):
   seen.append(url)
   if url==VENUE:raise TimeoutError('timed out')
   return b'calendar'
  self.assertEqual(ticket_root(fetch),b'calendar')
  self.assertEqual(seen,[VENUE,TICKET])
 def test_access_denied_no_fallback(self):
  seen=[]
  def fetch(url):
   seen.append(url);raise urllib.error.HTTPError(url,403,'Forbidden',{},None)
  with self.assertRaises(urllib.error.HTTPError):ticket_root(fetch)
  self.assertEqual(seen,[VENUE])
 def test_notice_dates(self):
  self.assertIsNotNone(notice_from_detail(b'<h1>Bahcekent</h1><div class="date">28.12.26</div>','https://www.basaksehir.bel.tr/test',NOW))
  self.assertIsNone(notice_from_detail(b'<h1>Bahcekent</h1><div class="date">01.12.26</div>','https://www.basaksehir.bel.tr/test',NOW))
if __name__=='__main__':unittest.main()
