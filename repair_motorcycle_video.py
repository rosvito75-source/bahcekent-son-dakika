# One-time, manually dispatched private missing-video recovery. No Instagram calls.
from pathlib import Path
import subprocess
p=Path('repair_video_tmp');p.mkdir(exist_ok=True)
source='https://v.turkiyegazetesi.com.tr/videos/2026/12/29/basaksehirde-kopegi-gorunce-panikleyip-ondeki-motosiklete-carpti-o-anlar-kamerada__20261229170326272.mp4'
subprocess.run(['ffmpeg','-y','-v','error','-rw_timeout','20000000','-i',source,'-map','0:v:0','-t','44','-c:v','copy','-an',str(p/'cctv.mp4')],check=True,timeout=90)
from PIL import Image,ImageFont,ImageDraw
from pathlib import Path
p=Path('repair_video_tmp');p.mkdir(exist_ok=True);F=Path(__file__).parent;G='#04362c';Y='#ffd713';L='#ddebe0'
def font(sz,k='h'):return ImageFont.truetype(str(F/('BarlowCondensed-Bold.ttf' if k=='h' else 'Inter-Bold.ttf')),sz)
def base(title,sub,foot,idx):
 im=Image.new('RGB',(720,1280),G);d=ImageDraw.Draw(im)
 for i in range(12):
  d.arc((720-100-i*60,1280-100-i*60,720+100+i*60,1280+100+i*60),180,268,fill='#205647',width=1)
 d.rectangle((0,0,720,9),fill=Y);d.rounded_rectangle((32,65,87,120),radius=9,fill=Y);d.text((60,93),'B!',font=font(42),fill=G,anchor='mm')
 d.text((100,70),'BAHÇEKENT',font=font(22,'b'),fill=L);d.text((100,97),'SON DAKİKA',font=font(17,'b'),fill=Y)
 d.text((685,81),'29.12.2026',font=font(20,'b'),fill=L,anchor='rt')
 d.rectangle((32,156,231,199),fill=Y);d.text((45,161),'BAŞAKŞEHİR',font=font(30),fill=G)
 y=223
 for j,line in enumerate(title):
  d.text((32,y),line,font=font(62 if len(line)<23 else 53),fill=Y if j==1 else L);y+=70
 d.rectangle((0,465,720,870),fill='#082a23')
 d.rectangle((0,866,720,873),fill=Y)
 y=925
 for line in sub:
  d.text((32,y),line,font=font(31 if len(line)<34 else 27,'b'),fill=L);y+=48
 d.line((32,1162,688,1162),fill='#93b8a0',width=2)
 d.text((32,1186),'@bahcekentsondakika',font=font(22,'b'),fill=L)
 d.text((685,1188),foot,font=font(19,'b'),fill=Y,anchor='rt')
 d.rectangle((0,1270,720,1280),fill=Y)
 im.save(p/f'card{idx}.png')
base(['İKİ MOTOSİKLET','ÇARPIŞTI'],['Bağcılar Güngören Sanayi Sitesi','Kaza anı güvenlik kamerasında.'],'KAMERA GÖRÜNTÜSÜ',0)
base(['ESNAF: KÖPEK','OYUN İÇİN KOŞTU'],['İki sürücü yere düştü.','Yaralanma durumu kesinleşmedi.'],'BAŞAKŞEHİR',1)
im=Image.new('RGB',(720,1280),G);d=ImageDraw.Draw(im)
d.rectangle((0,0,720,9),fill=Y)
for i in range(12):
 d.arc((720-100-i*95,1280-100-i*95,720+100+i*95,1280+100+i*95),180,270,fill='#205647',width=2)
d.rounded_rectangle((294,370,426,502),radius=19,fill=Y)
d.text((360,436),'B!',font=font(100),fill=G,anchor='mm')
d.text((360,560),'BAHÇEKENT',font=font(88),fill=L,anchor='mm');d.text((360,660),'SON DAKİKA',font=font(83),fill=Y,anchor='mm')
d.text((360,785),'Bölgenin gündemi',font=font(33,'b'),fill=L,anchor='mm')
d.text((360,980),'@bahcekentsondakika',font=font(25,'b'),fill=L,anchor='mm')
im.save(p/'end.png')

import os, pathlib, wave, subprocess, math
from seslen_tts import Seslen,wav_yaz
o=pathlib.Path('repair_video_tmp')
tts=Seslen(klasor=os.environ['SESLEN_TTS_MODEL'],is_parcacigi=2,denetim=False)
scripts=['Başakşehir’de iki motosiklet çarpıştı. Bağcılar Güngören Sanayi Sitesinde bir köpeğin motosikletin peşinden koşmasıyla, iddiaya göre panikleyen sürücü öndeki motosiklete çarptı. Kaza anı kameraya yansıdı.', 'İki sürücü yere düştü. Sanayi esnafı Berduş isimli köpeğin oyun için koştuğunu öne sürdü. Sürücülerin sağlık durumu hakkında kesin bilgi bulunmuyor.', 'Bahçekent Son Dakika.']
D=[]
for i,s in enumerate(scripts):
 p=o/f'voice{i}.wav';wav_yaz(p,tts.tum(s,ses='ayse',ton='notr',uslup='haber',hiz=1.07,yogunluk=.65))
 with wave.open(str(p)) as w:D.append(math.ceil((w.getnframes()/w.getframerate()+.6)*25)/25)
print(D,flush=True)
cmd=['ffmpeg','-y','-loglevel','error','-filter_complex_threads','1','-ss','0','-i',str(o/'cctv.mp4'),'-ss','33','-i',str(o/'cctv.mp4')]
for i in range(2):cmd+=['-loop','1','-framerate','25','-t',str(D[i]),'-i',str(o/f'card{i}.png')]
cmd+=['-loop','1','-framerate','25','-t',str(D[2]),'-i',str(o/'end.png')]
for i in range(3):cmd+=['-i',str(o/f'voice{i}.wav')]
f=[]
for j,d in enumerate(D[:2]):
 f.append(f'[{j}:v]trim=duration={min(d,19 if j==0 else 9)},setpts=PTS-STARTPTS,scale=720:404:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=720:404:(ow-iw)/2:(oh-ih)/2,tpad=stop_mode=clone:stop_duration={d},trim=duration={d},fps=25[vsrc{j}]')
 f.append(f'[{j+2}:v][vsrc{j}]overlay=0:465:shortest=1,setsar=1,format=yuv420p[v{j}]')
f.append('[4:v]setsar=1,format=yuv420p[v2]')
for j,d in enumerate(D):f.append(f'[{j+5}:a]aresample=48000,apad,atrim=duration={d},asetpts=PTS-STARTPTS[a{j}]')
f.append('[v0][v1][v2]concat=n=3:v=1:a=0[v]')
f.append('[a0][a1][a2]concat=n=3:v=0:a=1,loudnorm=I=-16:TP=-2.5:LRA=7,aresample=48000[a]')
cmd+=['-filter_complex',';'.join(f),'-map','[v]','-map','[a]','-c:v','libx264','-preset','fast','-crf','21','-threads','2','-c:a','aac','-b:a','128k','-movflags','+faststart',str(o/'Basaksehir_Motosiklet_Reels.mp4')]
subprocess.run(cmd,check=True,timeout=90)


# Video-only replacement, sent solely to pre-verified private recipient; no duplicate cover.
from notify import Bot,BotError
bot=Bot(os.environ.get('TELEGRAM_BOT_TOKEN',''))
cid=bot.private(os.environ.get('TELEGRAM_CHAT_ID',''))
video=o/'Basaksehir_Motosiklet_Reels.mp4'
info=__import__('json').loads(subprocess.run(['ffprobe','-v','error','-show_entries','stream=codec_type,codec_name,width,height:format=duration','-of','json',str(video)],capture_output=True,text=True,check=True).stdout)
v=next(x for x in info['streams'] if x['codec_type']=='video');a=next(x for x in info['streams'] if x['codec_type']=='audio')
if v['codec_name']!='h264' or a['codec_name']!='aac' or v['height']<=v['width']:raise BotError('Video doğrulanmadı.')
reply=bot.call('sendVideo',{'chat_id':cid,'video':'attach://video','caption':'Eksik kalan video • Başakşehir motosiklet kazası. Özel önizleme: İHA / Türkiye Gazetesi güvenlik kamerası görüntüsü. Yayın izni teyit edilmeden Instagram’a yükleme.','supports_streaming':True,'width':v['width'],'height':v['height'],'duration':round(float(info['format']['duration']))},{'video':video})
if not isinstance(reply,dict) or not reply.get('video',{}).get('file_id') or str(reply.get('chat',{}).get('id'))!=str(cid):raise BotError('Telegram video teslimatı doğrulanamadı.')
print('Doğrulanmış özel Telegram video teslimatı: 1')
