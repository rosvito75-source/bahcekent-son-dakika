import unittest,tempfile,pathlib
from unittest.mock import Mock,patch
from notify import Bot,BotError,pair,deliver,send_graphic_album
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
 def test_all_candidate_types_request_video_album(self):
  with tempfile.TemporaryDirectory() as td:
   p=pathlib.Path(td)/'state.json';b=Mock()
   candidates=[{'id':str(i),'kind':kind,'title':'Test','link':'https://example.com'} for i,kind in enumerate(['rss','municipal_event','municipal_notice','uym'])]
   with patch('notify.send_graphic_album') as album:
    deliver(b,123,{'candidates':candidates},p)
    self.assertEqual(album.call_count,4)
    b.call.assert_not_called()
 def test_album_is_private_photo_and_video(self):
  b=Mock();b.call.return_value=[{'photo':[]},{'video':{}}]
  with patch('notify.subprocess.run'):
   send_graphic_album(b,123,{'id':'x','kind':'rss','title':'Test'},'Test')
  method,data=b.call.call_args.args[:2]
  self.assertEqual(method,'sendMediaGroup')
  self.assertEqual(data['chat_id'],123)
  self.assertEqual([m['type'] for m in data['media']],['photo','video'])
 def test_token_not_in_error(self):
  with self.assertRaises(BotError) as e:Bot('invalid-token')
  self.assertNotIn('invalid-token',str(e.exception))
if __name__=='__main__':unittest.main()
