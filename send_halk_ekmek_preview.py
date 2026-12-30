"""Manual private preview for the 30 Dec user-supplied Bahçekent report.
Downloads genuine archival IHE photos; neither depicts the new site.
No Instagram interaction. No secrets in files or logs."""
import os, sys, pathlib, urllib.request, subprocess, json, math, wave
from PIL import Image,ImageDraw,ImageFont,ImageOps,ImageFilter
from seslen_tts import Seslen,wav_yaz
P=pathlib.Path(os.environ.get('HALK_OUTPUT','halk_ekmek_reel')); P.mkdir(exist_ok=True)
F=pathlib.Path(__file__).resolve().parent
G='#04362C'; D='#082820'; Y='#FFD713'; L='#DDEBE0'; M='#86B49A'
URLS=['https://www.ekremimamoglu.com/content/images/2022/06/image_halk_ekmek.jpg','https://www.gazetebirlik.com/cropImages/1280x/uploads/haberler/2026/05/SNwW-istanbul-halk-ekmek-fiyatlarina-zam-mi-geldi-5-mayis-2026-halk-ekmek-fiyatlari-ne-kadar-oldu-kepekli-ekmek-ve-normal-ekmek-kac-tl.jpg']
def fetch(url,p):
 if not p.exists():
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=25) as r:
   data=r.read(8_000_001)
  if len(data)>8_000_000:raise ValueError('Photo too large')
  p.write_bytes(data)
 with Image.open(p) as im: im.verify()
for url,n in zip(URLS,('ihe.jpg','ihe2.jpg')):fetch(url,P/n)
def f(size,kind='h'):return ImageFont.truetype(str(F/('BarlowCondensed-Bold.ttf' if kind=='h' else 'Inter-Bold.ttf')),size)
def tx(d,xy,s,size,col=L,kind='h',anchor='lt'):
 d.text(xy,s,font=f(size,kind),fill=col,anchor=anchor)
def backdrop():
 im=Image.new('RGB',(720,1280),G);d=ImageDraw.Draw(im)
 for i in range(15):
  r=70+i*38;d.arc((690-r,1150-r,690+r,1150+r),158,338,fill='#1E5547',width=1)
  d.arc((18-r,170-r,18+r,170+r),270,460,fill='#1A4A3E',width=1)
 d.rectangle((0,0,720,8),fill=Y);d.rectangle((0,1272,720,1280),fill=Y)
 return im,d
def head(d):
 d.rounded_rectangle((32,64,84,116),radius=9,fill=Y);tx(d,(58,90),'B!',42,G,'h','mm')
 tx(d,(98,67),'BAHÇEKENT',22,L,'b');tx(d,(98,96),'SON DAKİKA',17,Y,'b')
 tx(d,(688,73),'30.12.2026',17,L,'b','rt');d.line((32,137,688,137),fill=M,width=1)
def make(title,subtitle,n,photo=None,tag='YEREL HABER'):
 im,d=backdrop();head(d)
 d.polygon([(32,165),(232,165),(219,204),(32,204)],fill=Y);tx(d,(44,170),tag,25,G)
 for j,line in enumerate(title):tx(d,(33,230+j*69),line,64,Y if j==1 else L)
 if photo:
  ph=Image.open(photo).convert('RGB'); img=ImageOps.contain(ph,(656,430),Image.Resampling.LANCZOS)
  bg=ImageOps.fit(ph,(656,430)).filter(ImageFilter.GaussianBlur(18));bg=Image.blend(bg,Image.new('RGB',bg.size,D),.48)
  bg.paste(img,((656-img.width)//2,(430-img.height)//2));im.paste(bg,(32,450))
  d.rectangle((32,450,688,880),outline=Y,width=2)
  d.rectangle((32,835,688,880),fill=D);tx(d,(45,849),'İHE ARŞİV FOTOĞRAFI • TEMSİLİ BÜFE',17,L,'b')
 else:
  d.line((32,440,688,440),fill=Y,width=2)
 for j,line in enumerate(subtitle):tx(d,(33,(920 if photo else 525)+j*48),line,29,L,'b')
 d.line((32,1150,688,1150),fill=M,width=1)
 tx(d,(32,1178),'@bahcekentsondakika',20,L,'b')
 tx(d,(688,1179),'YEREL GÜNDEM',16,Y,'b','rt')
 im.save(P/f'card{n}.png');return im
make(['BAHÇEKENT’TE','HALK EKMEK','BÜFESİ AÇILDI'],['Uygun fiyatlı ekmeğe','erişim kolaylaşacak.'],0,P/'ihe.jpg')
make(['YENİ SATIŞ NOKTASI','MAHALLEYE HAYIRLI','OLSUN!'],['Tam konum ve çalışma saatleri','henüz teyit edilmedi.'],1,P/'ihe2.jpg')
im,d=backdrop()
d.rounded_rectangle((290,322,430,462),radius=20,fill=Y);tx(d,(360,392),'B!',105,G,'h','mm')
tx(d,(360,550),'BAHÇEKENT',90,L,'h','mm');tx(d,(360,644),'SON DAKİKA',85,Y,'h','mm')
d.line((117,718,603,718),fill=Y,width=2)
tx(d,(360,785),'Bölgenin gündemi',29,L,'b','mm');tx(d,(360,973),'@bahcekentsondakika',23,L,'b','mm')
im.save(P/'card2.png')
Image.open(P/'card0.png').convert('RGB').save(P/'Bahcekent_Halk_Ekmek_Kapak.jpg',quality=94)
tts=Seslen(klasor=os.environ['SESLEN_TTS_MODEL'],is_parcacigi=2,denetim=False)
scripts=['Bahçekent için sevindiren bir haber! Bölgeden gelen bilgiye göre, Halk Ekmek büfesi hizmete açıldı.', 'Yeni satış noktasıyla mahalle sakinlerinin uygun fiyatlı ekmeğe erişimi kolaylaşacak. Büfenin tam adresi ve çalışma saatleri henüz teyit edilmedi. Mahallemize hayırlı olsun!', 'Bahçekent Son Dakika.']
DS=[]
for j,s in enumerate(scripts):
 p=P/f'voice{j}.wav'
 if not p.exists():wav_yaz(p,tts.tum(s,ses='ayse',ton='merak' if j==0 else 'notr',uslup='haber',hiz=1.07,yogunluk=.7))
 with wave.open(str(p)) as w:DS.append(math.ceil((w.getnframes()/w.getframerate()+.6)*25)/25)
print('Scene durations:',DS,flush=True)
cmd=['ffmpeg','-y','-v','error','-filter_complex_threads','1']
for j in range(3):cmd+=['-loop','1','-framerate','25','-t',str(DS[j]),'-i',str(P/f'card{j}.png')]
for j in range(3):cmd+=['-i',str(P/f'voice{j}.wav')]
filters=[]
for j,d in enumerate(DS):
 filters.append(f'[{j}:v]setsar=1,format=yuv420p,fade=t=in:st=0:d=0.18,fade=t=out:st={d-.22}:d=0.22[v{j}]')
 filters.append(f'[{j+3}:a]aresample=48000,apad,atrim=duration={d},asetpts=PTS-STARTPTS[a{j}]')
filters+=['[v0][v1][v2]concat=n=3:v=1:a=0[v]','[a0][a1][a2]concat=n=3:v=0:a=1,loudnorm=I=-16:TP=-2.5:LRA=7,aresample=48000[a]']
video=P/'Bahcekent_Halk_Ekmek_Reels.mp4'
cmd+=['-filter_complex',';'.join(filters),'-map','[v]','-map','[a]','-c:v','libx264','-preset','fast','-crf','20','-threads','2','-c:a','aac','-b:a','128k','-movflags','+faststart',str(video)]
subprocess.run(cmd,check=True,timeout=100)
from notify import Bot,BotError
info=json.loads(subprocess.run(['ffprobe','-v','error','-show_entries','stream=codec_type,codec_name,width,height:format=duration','-of','json',str(video)],capture_output=True,text=True,check=True).stdout)
v=next(x for x in info['streams'] if x['codec_type']=='video');a=next(x for x in info['streams'] if x['codec_type']=='audio')
if v['codec_name']!='h264' or a['codec_name']!='aac' or (v['width'],v['height'])!=(720,1280):raise BotError('Video doğrulanmadı.')
print('MP4 validated:',info['format']['duration'])
if '--send' in sys.argv:
 bot=Bot(os.environ['TELEGRAM_BOT_TOKEN']);cid=bot.private(os.environ['TELEGRAM_CHAT_ID'])
 result=bot.call('sendVideo',{'chat_id':cid,'video':'attach://video','caption':'🍞 Bahçekent Halk Ekmek haberi • Reels taslağı','supports_streaming':True,'width':v['width'],'height':v['height'],'duration':round(float(info['format']['duration']))},{'video':video})
 if not isinstance(result,dict) or not result.get('video',{}).get('file_id') or str(result.get('chat',{}).get('id'))!=str(cid):raise BotError('Telegram video teslimatı doğrulanamadı.')
 print('Doğrulanmış özel Telegram video teslimatı: 1',flush=True)
 result=bot.call('sendPhoto',{'chat_id':cid,'photo':'attach://photo'},{'photo':P/'Bahcekent_Halk_Ekmek_Kapak.jpg'})
 if not isinstance(result,dict) or not result.get('photo') or str(result.get('chat',{}).get('id'))!=str(cid):raise BotError('Telegram kapak teslimatı doğrulanamadı.')
 print('Doğrulanmış özel Telegram kapak teslimatı: 1',flush=True)
 bot.call('sendMessage',{'chat_id':cid,'text':'🍞 Bahçekent’e Halk Ekmek müjdesi!\n\nBölgeden gelen bilgiye göre Bahçekent’te Halk Ekmek büfesi hizmete açıldı. Yeni satış noktasıyla mahalle sakinlerinin uygun fiyatlı ekmeğe erişimi kolaylaşacak.\n\nMahallemize hayırlı olsun!\n\n#Bahçekent #Bahçeşehir #HalkEkmek'})
 bot.call('sendMessage',{'chat_id':cid,'text':'Özel editör notu: Açılış yerel bildirim; adres ve saat bağımsız olarak teyit edilmedi. Görseller 2022 ve Mayıs 2026 tarihli başka İHE büfelerinin arşiv fotoğrafları; Bahçekent açılışını göstermiyor. Yayın hakları doğrulanmadan paylaşmayın. Asıl açılış görüntüsü gelirse Reels güncellenebilir.'})
