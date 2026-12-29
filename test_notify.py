import unittest,tempfile,pathlib,json,subprocess
from unittest.mock import Mock,patch
from notify import Bot,BotError,pair,deliver,send_graphic_album,compose_caption
class Telegram(unittest.TestCase):
 def test_reject_channel(self):
  b=Bot('123:'+'x'*30);b.call=Mock()
  with self.assertRaises(BotError):b.private('-100123')
  b.call.assert_not_called()
 def test_private_verified(self):
  b=Bot('123:'+'x'*30);b.call=Mock(return_value={'id':123,'type':'private'})
  self.assertEqual(b.private('123'),123)
  b.call=Mock(return_value={'id':123,'type':'group'})
  with self.assertRaises(BotError):b.private('123')
 def test_pair_only_one_private_chat(self):
  b=Mock();b.call.side_effect=[[{'message':{'chat':{'type':'private','id':123},'text':'/pair 123456789abc'}},{'message':{'chat':{'type':'group','id':-45},'text':'/pair 123456789abc'}}],{}]
  b.private.return_value=123
  pair(b,'123456789abc')
  self.assertEqual(b.call.call_args.args[0],'sendMessage')
  self.assertEqual(b.call.call_args.args[1]['chat_id'],123)
 def test_duplicate_filter(self):
  with tempfile.TemporaryDirectory() as td:
   p=pathlib.Path(td)/'state.json';b=Mock()
   item={'id':'test','kind':'rss','title':'Deneme','link':'https://example.com'}
   for x in range(2):deliver(b,123,{'candidates':[item]},p,False)
   self.assertEqual(b.call.call_count,1)
 def test_only_local_photo_candidates_request_video_album(self):
  with tempfile.TemporaryDirectory() as td:
   p=pathlib.Path(td)/'state.json';b=Mock()
   candidates=[
    {'id':'local','kind':'rss','title':'Esenyurt yol çalışması','group':'gzt','image_url':'https://img.piri.net/gzt/haber.jpg'},
    {'id':'event','kind':'municipal_event','title':'Çocuk müzikali','venue':'Bahçeşehir','image_url':'https://bilet.basaksehir.bel.tr/upload/etkinlik/a.jpg'},
    {'id':'far','kind':'rss','title':'Adana yol çalışması','group':'gzt','image_url':'https://img.piri.net/gzt/haber.jpg'},
    {'id':'noimage','kind':'rss','title':'Bahçekent yol çalışması','group':'yerel'},
    {'id':'alert','kind':'uym','title':'Bahçekent yol çalışması'}]
   with patch('notify.send_graphic_album') as album:
    deliver(b,123,{'candidates':candidates},p)
    self.assertEqual(album.call_count,2)
    b.call.assert_not_called()
 def test_video_first_and_separate_photo(self):
  b=Mock();b.call.side_effect=[{'video':{'file_id':'video1'},'chat':{'id':123}},{'photo':[{'file_id':'photo1'}],'chat':{'id':123}},{},{}]
  def render(cmd,*args,**kwargs):
   if cmd[0]=='ffprobe':
    return Mock(stdout=json.dumps({'streams':[{'codec_type':'video','codec_name':'h264','width':720,'height':1280},{'codec_type':'audio','codec_name':'aac'}],'format':{'duration':'20.0'}}))
   path=pathlib.Path(cmd[cmd.index('--output')+1]);(path/'haber_video.mp4').write_bytes(b'video');(path/'haber_4x5.png').write_bytes(b'photo')
  with patch('notify.subprocess.run',side_effect=render):
   send_graphic_album(b,123,{'id':'x','kind':'rss','title':'Test'},'Test')
  self.assertEqual([c.args[0] for c in b.call.call_args_list],['sendVideo','sendPhoto','sendMessage','sendMessage'])
  self.assertEqual(b.call.call_args_list[0].args[1]['chat_id'],123)
  self.assertTrue(b.call.call_args_list[0].args[1]['supports_streaming'])
  self.assertIn('AÇIKLAMA METNİ',b.call.call_args_list[2].args[1]['text'])
  self.assertNotIn('Yapay zekâ',b.call.call_args_list[2].args[1]['text'])
  self.assertIn('EDİTÖR KONTROL NOTU',b.call.call_args_list[3].args[1]['text'])
 def test_missing_video_stops_before_any_delivery(self):
  b=Mock()
  with patch('notify.subprocess.run'):
   with self.assertRaises(OSError):send_graphic_album(b,123,{'id':'x','kind':'rss','title':'Test'},'Test')
  b.call.assert_not_called()
 def test_video_response_must_confirm_video(self):
  b=Mock();b.call.return_value={'photo':[{}],'chat':{'id':123}}
  def render(cmd,*args,**kwargs):
   if cmd[0]=='ffprobe':
    return Mock(stdout=json.dumps({'streams':[{'codec_type':'video','codec_name':'h264','width':720,'height':1280},{'codec_type':'audio','codec_name':'aac'}],'format':{'duration':'20.0'}}))
   path=pathlib.Path(cmd[cmd.index('--output')+1]);(path/'haber_video.mp4').write_bytes(b'video');(path/'haber_4x5.png').write_bytes(b'photo')
  with patch('notify.subprocess.run',side_effect=render):
   with self.assertRaises(BotError):send_graphic_album(b,123,{'id':'x','kind':'rss','title':'Test'},'Test')
  self.assertEqual(b.call.call_count,1)
 def test_caption_has_verified_event_fields(self):
  text=compose_caption({'kind':'municipal_event','title':'Çocuk müzikali','venue':'Bahçeşehir','start':'2027-01-03 13:00','price':'100 TL','age':'3+','link':'https://example.com'},'Yapay zekâ seslendirmesi.')
  for part in ['Çocuk müzikali','Bahçeşehir','2027-01-03 13:00','100 TL','3+','#Bahçeşehir']:self.assertIn(part,text)
  self.assertNotIn('https://example.com',text)
  self.assertNotIn('Yapay zekâ',text)
 def test_unconfirmed_caption_is_attributed(self):
  text=compose_caption({'kind':'rss','title':'İstanbul yol haberi','publisher':'Örnek Haber','link':'https://example.com'})
  self.assertNotIn('Örnek Haber',text)
  self.assertIn('doğrulanmadı',text)
  self.assertIn('#İstanbul',text)
 def test_render_failure_retries_without_text(self):
  with tempfile.TemporaryDirectory() as td:
   p=pathlib.Path(td)/'state.json';b=Mock()
   item={'id':'x','kind':'rss','title':'Bahçekent yol çalışması','group':'gzt','image_url':'https://img.piri.net/gzt/haber.jpg'}
   with patch('notify.send_graphic_album',side_effect=subprocess.CalledProcessError(1,'render')):
    with self.assertRaises(BotError):deliver(b,123,{'candidates':[item]},p)
    self.assertNotIn('x',json.loads(p.read_text()))
    self.assertIn('__media_retry__x',json.loads(p.read_text()))
    b.call.assert_not_called()
   with patch('notify.send_graphic_album'):
    deliver(b,123,{'candidates':[item]},p)
    self.assertIn('x',json.loads(p.read_text()))
    self.assertNotIn('__media_retry__x',json.loads(p.read_text()))
 def test_token_not_in_error(self):
  with self.assertRaises(BotError) as e:Bot('invalid-token')
  self.assertNotIn('invalid-token',str(e.exception))
if __name__=='__main__':unittest.main()
