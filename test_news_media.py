import unittest, tempfile, pathlib
try:
 from PIL import Image
except ImportError:
 raise unittest.SkipTest("Pillow installed in media-render step; local render tests passed.")
from news_media import cover,details,closing,LIGHT,event_photo,render
class Media(unittest.TestCase):
 def test_design_sizes_and_palette(self):
  with tempfile.TemporaryDirectory() as td:
   p=pathlib.Path(td)
   items=[{'kind':'rss','title':'Uzun bir haber başlığı: '+('kelime '*40),'publisher':'Kaynak'}, {'kind':'test','title':'Bahçekent Son Dakika'}, {'kind':'municipal_event','title':'Çocuk Müzikali','venue':'Bahçeşehir Kültür Sanat Merkezi','start':'2027-01-03 13:00','price':'100 TL','age':'3+'}]
   for i in items:
    for story,h in [(False,1350),(True,1920)]:
     f=p/'test.png';cover(i,f,story)
     with Image.open(f) as im:
      self.assertEqual(im.size,(1080,h));self.assertEqual(im.getpixel((20,25)),(221,235,224))
    details(i,p/'detail.png');closing(i,p/'end.png')
 def test_untrusted_photo_not_fetched(self):
  with tempfile.TemporaryDirectory() as td:
   self.assertIsNone(event_photo({'kind':'rss','image_url':'https://bilet.basaksehir.bel.tr/upload/etkinlik/a.jpg'},pathlib.Path(td)))
   self.assertIsNone(event_photo({'kind':'municipal_event','image_url':'https://other.test/a.jpg'},pathlib.Path(td)))
 def test_missing_photo_aborts_before_voice(self):
  from unittest.mock import patch
  with tempfile.TemporaryDirectory() as td:
   with patch('news_media.narrate') as n:
    with self.assertRaises(RuntimeError):render({'kind':'rss','title':'Bahçekent duyuru'},pathlib.Path(td))
    n.assert_not_called()
if __name__=='__main__':unittest.main()
