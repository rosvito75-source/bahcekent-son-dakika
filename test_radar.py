import unittest,datetime as d,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from radar import *
NOW=d.datetime(2026,12,28,22,45,tzinfo=d.timezone.utc)
class Radar(unittest.TestCase):
 def alert(self,text,age='1 sa 5 dk',end='29.12.2026',entry='28.12.2026'):
  return uym(json.dumps([{'Metin':text,'Sure':age,'GirisTarihi':entry,'BitisTarihi':end}]),NOW)
 def test_full_and_partial(self):
  self.assertEqual(self.alert('D-100 tüm şeritler trafiğe kapalı.')[0]['priority'],100)
  self.assertEqual(self.alert('TEM bağlantı yolu 1 şerit trafiğe kapalı.')[0]['priority'],85)
 def test_old_or_expired_not_breaking(self):
  self.assertFalse(self.alert('D-100 tüm şeritler trafiğe kapalı.','10 gun 4 dk')[0]['recent'])
  self.assertEqual(self.alert('D-100 tüm şeritler trafiğe kapalı.',end='27.12.2026'),[])
 def test_old_rss(self):
  b=b'<rss><channel><item><title>Eski Haber</title><link>https://example.com</link><pubDate>Sun, 20 Dec 2026 20:00:00 GMT</pubDate></item></channel></rss>'
  self.assertEqual(rss(b,'yerel',NOW),[])
 def test_news_unverified(self):
  a=dict(title='Bahcekent TEM baglanti yolu trafige kapali',link='https://example.com/a',publisher='Haber',published=NOW.isoformat(),group='trafik',kind='rss')
  self.assertEqual(rank([a],[],NOW)[0]['status'],'TEYİT_BEKLİYOR')
 def test_no_publishing(self):
  raw=Path(__file__).resolve().parent.joinpath('radar.py').read_text()
  self.assertNotIn('media_publish',raw)
if __name__=='__main__':unittest.main()
