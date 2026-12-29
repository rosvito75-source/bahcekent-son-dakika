"""Explicitly authorized private Telegram bot delivery. Never publishes social media."""
import argparse, datetime as dt, json, mimetypes, os, pathlib, re, secrets, subprocess, sys, tempfile
from urllib.request import Request,urlopen
from urllib.error import HTTPError,URLError
from radar import save_json, norm, local_relevance, trusted_image_url
class BotError(Exception):pass
class Bot:
 def __init__(self,token,transport=urlopen):
  if not re.fullmatch(r'\d+:[A-Za-z0-9_-]{20,}',token):raise BotError('TELEGRAM_BOT_TOKEN eksik veya geçersiz.')
  self._token=token;self._transport=transport
 def call(self,method,data,files=None):
  if method not in {'getChat','getUpdates','sendMessage','sendVideo','sendPhoto','sendMediaGroup'}:raise BotError('İzin verilmeyen yöntem.')
  if files:
   boundary='radar'+secrets.token_hex(18);parts=[]
   for key,val in data.items():
    if not isinstance(val,str):val=json.dumps(val,ensure_ascii=False)
    parts.extend([f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n'.encode(),val.encode(),b'\r\n'])
   for key,path in files.items():
    path=pathlib.Path(path);name=path.name
    if not re.fullmatch(r'[a-zA-Z0-9_.-]+',name):raise BotError('Dosya adı geçersiz.')
    if path.stat().st_size>45_000_000:raise BotError('Dosya gönderim için çok büyük.')
    parts.extend([f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"; filename="{name}"\r\nContent-Type: {mimetypes.guess_type(name)[0] or "application/octet-stream"}\r\n\r\n'.encode(),path.read_bytes(),b'\r\n'])
   parts.append(f'--{boundary}--\r\n'.encode());body=b''.join(parts);ctype='multipart/form-data; boundary='+boundary
  else:
   body=json.dumps(data,ensure_ascii=False).encode();ctype='application/json'
  # Token lives only in request URL in memory. Never show URL, exception body, chat ID or private messages in logs.
  try:
   with self._transport(Request('https://api.telegram.org/bot'+self._token+'/'+method,data=body,headers={'Content-Type':ctype}),timeout=45) as r:
    result=json.load(r)
  except HTTPError as e:raise BotError(f'Telegram HTTP {e.code} ({method}); gönderim doğrulanmadı.') from None
  except (URLError,TimeoutError,OSError,ValueError):raise BotError(f'Telegram {method}: bağlantı/yanıt hatası; gönderim belirsiz, otomatik tekrar yapılmadı.') from None
  if not result.get('ok'):raise BotError(f'Telegram {method} başarısız.')
  return result.get('result')
 def private(self,chat_id):
  if not re.fullmatch(r'[1-9]\d{0,19}',str(chat_id)):raise BotError('Yalnız pozitif kişisel Telegram sohbet ID kabul edilir.')
  chat=self.call('getChat',{'chat_id':int(chat_id)})
  if not isinstance(chat,dict) or chat.get('type')!='private' or str(chat.get('id'))!=str(chat_id):raise BotError('Hedef özel sohbet olarak doğrulanamadı.')
  return int(chat_id)
def pair(bot,code):
 if not re.fullmatch(r'[A-Za-z0-9_-]{12,64}',code):raise BotError('TELEGRAM_PAIR_CODE en az 12 güvenli karakter olmalı.')
 updates=bot.call('getUpdates',{'limit':100,'allowed_updates':['message']})
 ids=set()
 for update in updates or []:
  m=update.get('message',{});chat=m.get('chat',{})
  if chat.get('type')=='private' and secrets.compare_digest(str(m.get('text','')),('/pair '+code)):
   ids.add(chat.get('id'))
 if len(ids)!=1:raise BotError('Tek bir eşleşen özel sohbet bulunmadı. Botunuza eşleştirme komutunu özel mesajla gönderin.')
 cid=bot.private(str(ids.pop()))
 bot.call('sendMessage',{'chat_id':cid,'text':f'Bahçekent Haber Radarı eşleşti. GitHub repository secret TELEGRAM_CHAT_ID alanına şu değeri girin: {cid}. Bu mesajı başka kimseye iletmeyin.'})
 print('Eşleştirme bilgisi yalnızca doğrulanan özel Telegram sohbetine gönderildi.')
def compose(item):
 title=str(item['title'])[:700]
 label='İBB DUYURUSU • TASLAK' if item['kind']=='uym' else 'BELEDİYE • RESMÎ ETKİNLİK TASLAĞI' if item['kind']=='municipal_event' else 'BELEDİYE • RESMÎ DUYURU TASLAĞI' if item['kind']=='municipal_notice' else 'GÜNDEM ADAYI • TEYİT BEKLİYOR'
 urls=[s.get('link') for s in item.get('sources',[]) if str(s.get('link','')).startswith('https://')]
 if not urls and str(item.get('link','')).startswith('https://'):urls=[item['link']]
 text=label+'\n\n'+title+'\n\n'+'\n'.join(dict.fromkeys(urls[:2]))+'\n\n'+str(item.get('note',''))+'\nInstagram paylaşımı YOK; editör onayı gerekli.'
 return text[:3500]
def compose_caption(item,credits=''):
 """Copy-ready editorial caption, with source attribution and uncertainty intact."""
 kind=item.get('kind','rss')
 title=' '.join(str(item.get('title','')).split())[:700]
 publisher=' '.join(str(item.get('publisher','')).split())[:100]
 note=' '.join(str(item.get('note','')).split())[:700]
 if kind=='test':
  return 'AÇIKLAMA METNİ (TEST)\n\nBahçekent Haber Radarı görseli ve Türkçe sesli video hazır. Bu yalnızca sistem testidir; gerçek bir haber değildir.\n\n#Bahçekent #HaberRadarı'
 if kind=='municipal_event':
  body=f'{title}\n\nBaşakşehir Belediyesi etkinlik takviminde yer alan programın detayları:'
  for label,key in [('Tarih ve saat','start'),('Yer','venue'),('Bilet','price'),('Yaş','age')]:
   if item.get(key):body+=f'\n{label}: {item[key]}'
  body+='\nBilet durumu değişebilir; güncel bilgiler resmî etkinlik sayfasında.'
 elif kind=='municipal_notice':
  body=f'{title}\n\nBaşakşehir Belediyesi tarafından yayımlanan duyurunun ayrıntıları resmî sayfada yer alıyor.'
 elif kind=='uym':
  body=f'TRAFİK DUYURUSU\n\n{title}\n\nİBB Ulaşım Yönetim Merkezi duyurusuna göre. Yolun anlık açık/kapalı durumu ayrıca kontrol edilmeli.'
 else:
  body=f'{title}\n\n'+(str(item.get('brief',''))+'\n\n' if item.get('brief') else '')+'Ayrıntılar ve güncel durum henüz bağımsız olarak doğrulanmadı.'
 tags=['#Bahçekent','#SonDakika']
 for needle,tag in [('bahcesehir','#Bahçeşehir'),('basaksehir','#Başakşehir'),('esenyurt','#Esenyurt'),('istanbul','#İstanbul'),('hosdere','#Hoşdere')]:
  if needle in norm(title+' '+str(item.get('venue',''))):tags.append(tag)
 if item.get('group')=='trafik' or kind=='uym':tags.append('#Trafik')
 if kind.startswith('municipal'):tags.append('#Belediye')
 urls=list(dict.fromkeys(str(x.get('link','')) for x in item.get('sources',[]) if str(x.get('link','')).startswith('https://')))
 if not urls and str(item.get('link','')).startswith('https://'):urls=[item['link']]
 # Source/rights/voice credit is separate editorial review information, not social copy.
 body+='\n\n'+' '.join(tags)
 label='AÇIKLAMA METNİ • EDİTÖR TASLAĞI'
 if kind=='rss':label+=' (TEYİT BEKLİYOR)'
 return (label+'\n\n'+body)[:3900]
def editorial_recommendation(item):
 kind=item.get('kind')
 if kind=='test':return 'SİSTEM TESTİ — PAYLAŞMA.'
 if kind=='municipal_event':return 'ÖNERİ: Yerel etkinlik duyurusu olarak Story + Reels; etkinlik ve görsel izni teyit edilince paylaş.'
 if kind=='rss':
  title=norm(item.get('title',''))
  urgent=any(x in title for x in ('trafik','trafig','metro','yol','kesinti','yikim','deprem','yangin','kaza'))
  return ('ÖNCELİKLİ DEĞERLENDİR: Reels + Story. ' if urgent else 'ÖNERİ: Yerel gündem Reels. ')+'ŞİMDİ PAYLAŞMA: Olay, ayrıntı ve görsel izni editör tarafından teyit edilmeli.'
 return 'ŞİMDİ PAYLAŞMA: Güncel durum ve görsel izni teyit edilmeli.'
def send_graphic_album(bot,cid,item,text):
 # Generated artwork is a graphic preview, explicitly not footage.
 with tempfile.TemporaryDirectory() as td:
  p=pathlib.Path(td)
  (p/'item.json').write_text(json.dumps(item,ensure_ascii=False))
  subprocess.run([sys.executable,str(pathlib.Path(__file__).with_name('news_media.py')),str(p/'item.json'),'--output',str(p)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=150)
  credits_file=p/'media_credits.txt'
  credits=credits_file.read_text().strip() if credits_file.is_file() else 'Yapay zekâ seslendirmesi.'
  caption='ÖZEL TASLAK • YAYIN ÖNCESİ TEYİT VE GÖRSEL İZNİ GEREKLİ\n\n'+str(item['title'])[:750]
  # Standalone video is intentionally first: Telegram's mixed album may hide it.
  # Validate both files and the audio/video streams before sending anything.
  video=p/'haber_video.mp4';cover=p/'haber_4x5.png'
  if not video.is_file() or not cover.is_file() or not video.stat().st_size or not cover.stat().st_size:
   raise OSError('Video veya kapak oluşturulmadı.')
  probe=subprocess.run(['ffprobe','-v','error','-show_entries','stream=codec_type,codec_name,width,height:format=duration','-of','json',str(video)],check=True,capture_output=True,text=True,timeout=15)
  try:
   info=json.loads(probe.stdout);streams=info['streams'];duration=float(info['format']['duration'])
   v=next(x for x in streams if x['codec_type']=='video')
   a=next(x for x in streams if x['codec_type']=='audio')
   if v['codec_name']!='h264' or a['codec_name']!='aac' or not 1<duration<150 or v['height']<=v['width']:raise ValueError()
  except (KeyError,ValueError,StopIteration,TypeError,IndexError) as e:
   raise OSError('Sesli dikey video doğrulanamadı.') from e
  result=bot.call('sendVideo',{'chat_id':cid,'video':'attach://video','caption':'VİDEO HABER • '+str(item['title'])[:750],'supports_streaming':True,'duration':round(duration),'width':v['width'],'height':v['height']},{'video':video})
  if not isinstance(result,dict) or not result.get('video',{}).get('file_id') or str(result.get('chat',{}).get('id'))!=str(cid):
   raise BotError('Telegram ayrı video yanıtı doğrulanamadı.')
  photo_result=bot.call('sendPhoto',{'chat_id':cid,'photo':'attach://cover','caption':caption},{'cover':cover})
  if not isinstance(photo_result,dict) or not photo_result.get('photo') or str(photo_result.get('chat',{}).get('id'))!=str(cid):
   raise BotError('Telegram ayrı görsel yanıtı doğrulanamadı.')
  # Separate copyable caption, not truncated to Telegram's media-caption limit.
  bot.call('sendMessage',{'chat_id':cid,'text':compose_caption(item),'link_preview_options':{'is_disabled':True}})
  # Separate private editorial verification note, never copied into an Instagram post.
  bot.call('sendMessage',{'chat_id':cid,'text':('EDİTÖR KONTROL NOTU • PAYLAŞIMA DAHİL DEĞİL\n\n'+editorial_recommendation(item)+'\n\n'+credits+'\n'+str(item.get('link','')))[:3000],'link_preview_options':{'is_disabled':True}})
  return result
def deliver(bot,cid,report,state_path,media=True):
 state=json.loads(state_path.read_text()) if state_path.exists() else {};count=0;albums=0;fallback=0;uncertain=0;render_errors=0
 for item in report.get('candidates',[])[:5]:
  iid=item.get('id')
  if not iid or iid in state:continue
  if media and (not local_relevance(item.get('title','')+' '+item.get('venue','')) or (item.get('kind')=='rss' and not trusted_image_url(item.get('image_url',''),item.get('group',''))) or item.get('kind') not in ('rss','municipal_event') or not item.get('image_url')):
   print('Yerel ilgi veya olay görseli şartını karşılamayan aday atlandı.')
   continue
  text=compose(item)
  try:
   if media:
    try:send_graphic_album(bot,cid,item,text);albums+=1
    except (subprocess.SubprocessError,OSError):
     # Never send an incomplete text-only story. Retry one time on a later scan.
     retry='__media_retry__'+iid;now=dt.datetime.now(dt.timezone.utc).isoformat()
     if retry in state:
      state[iid]=now;state.pop(retry,None)
      print('Medya ikinci üretim denemesinde de başarısız; eksik haber gönderilmedi.')
     else:
      state[retry]=now
      print('Medya üretimi başarısız; bir sonraki taramada bir kez daha denenecek.')
     save_json(state_path,state);render_errors+=1;continue
   else:bot.call('sendMessage',{'chat_id':cid,'text':text,'link_preview_options':{'is_disabled':True}})
  except BotError:
   state[iid]=dt.datetime.now(dt.timezone.utc).isoformat();save_json(state_path,state);uncertain+=1
   print('Bir Telegram gönderimi doğrulanamadı. Özel sohbeti kontrol edin; otomatik tekrar engellendi.')
   break
  else:
   state[iid]=dt.datetime.now(dt.timezone.utc).isoformat();state.pop('__media_retry__'+iid,None);save_json(state_path,state);count+=1
 print('Doğrulanmış Telegram gönderimi:',count,'Ayrı görsel+video:',albums,'Üretim hatasıyla metin:',fallback)
 if uncertain:raise BotError('Belirsiz sonuç; özel sohbet doğrulaması gerekli.')
 if render_errors:raise BotError(f'{render_errors} medya üretim hatası; eksik metin paketi gönderilmedi.')
def main():
 p=argparse.ArgumentParser();mode=p.add_mutually_exclusive_group(required=True);mode.add_argument('--pair',action='store_true');mode.add_argument('--test',action='store_true');mode.add_argument('--send',type=pathlib.Path);p.add_argument('--state',type=pathlib.Path,default=pathlib.Path('state.json'));p.add_argument('--text-only',action='store_true');a=p.parse_args()
 try:
  bot=Bot(os.environ.get('TELEGRAM_BOT_TOKEN',''))
  if a.pair:pair(bot,os.environ.get('TELEGRAM_PAIR_CODE',''));return
  cid=bot.private(os.environ.get('TELEGRAM_CHAT_ID',''))
  if a.test:
   item={'id':'media-test','kind':'test','title':'Bahçekent haber radarı yeni yüzüyle hazır','observed':dt.datetime.now(dt.timezone.utc).isoformat()}
   send_graphic_album(bot,cid,item,'TEST: Bu görsel ve sesli video yalnızca sistem kontrolüdür, gerçek haber değildir. Instagram paylaşımı yapılmadı.')
   print('Özel Telegram ayrı sesli video, ayrı görsel ve açıklama metni API tarafından kabul edildi.')
  else:deliver(bot,cid,json.loads(a.send.read_text()),a.state,not a.text_only)
 except (BotError,subprocess.SubprocessError,OSError) as e:
  # Don't print third-party exception details or secret-bearing URLs.
  print(str(e) if isinstance(e,BotError) else 'Medya üretimi başarısız.',file=sys.stderr);sys.exit(1)
if __name__=='__main__':main()
