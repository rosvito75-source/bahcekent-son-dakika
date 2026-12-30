"""One-time, private 30 December 2026 transport news. No Instagram actions."""
import sys,os,pathlib,urllib.request,math,wave,json,subprocess
from PIL import Image,ImageFont,ImageDraw,ImageOps,ImageFilter
from seslen_tts import Seslen,wav_yaz
F=pathlib.Path(__file__).resolve().parent;P=pathlib.Path(os.getenv('YILBASI_OUTPUT','yilbasi_ulasim'));P.mkdir(exist_ok=True)
G='#04362C';D='#092C25';L='#DDEBE0';Y='#FFD713';M='#9DC5B0'
urls={
 'bus.jpg':'https://upload.wikimedia.org/wikipedia/commons/5/5a/Bir_76D_otob%C3%BCs%C3%BC.jpg',
 'metrobus.jpg':'https://upload.wikimedia.org/wikipedia/commons/4/45/Otokar-Metrobus.jpg',
 'marmaray.jpg':'https://upload.wikimedia.org/wikipedia/commons/e/e6/TCDD_Ta%C5%9F%C4%B1mac%C4%B1l%C4%B1k_-_Marmaray_%40_Halkal%C4%B1%2C_2025.jpg'
}
for key,url in urls.items():
 p=P/key
 if not p.exists():
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'BahcekentEditorialPreview/1.0'}),timeout=25) as r: data=r.read(20_000_001)
  if len(data)>20_000_000:raise RuntimeError('Image too large')
  p.write_bytes(data)
 with Image.open(p) as im: im.verify()
def f(s,k='h'):return ImageFont.truetype(str(F/('BarlowCondensed-Bold.ttf' if k=='h' else 'Inter-Bold.ttf' if k=='b' else 'Inter-Regular.ttf')),s)
def tx(d,xy,s,sz,col=L,k='h',anchor='lt'): d.text(xy,s,font=f(sz,k),fill=col,anchor=anchor)
def canvas():
 im=Image.new('RGB',(720,1280),G);d=ImageDraw.Draw(im)
 for i in range(13):
  r=100+i*57;d.arc((710-r,1160-r,710+r,1160+r),135,330,fill='#245849',width=1)
  d.arc((10-r,150-r,10+r,150+r),280,440,fill='#225044',width=1)
 d.rectangle((0,0,720,8),fill=Y);d.rectangle((0,1272,720,1280),fill=Y)
 d.rounded_rectangle((30,63,84,117),radius=9,fill=Y);tx(d,(57,90),'B!',42,G,'h','mm')
 tx(d,(98,65),'BAHÇEKENT',22,L,'b');tx(d,(98,95),'SON DAKİKA',17,Y,'b');tx(d,(690,74),'30.12.2026',18,L,'b','rt')
 d.line((30,137,690,137),fill=M,width=1)
 d.line((30,1149,690,1149),fill=M,width=1);tx(d,(30,1175),'@bahcekentsondakika',20,L,'b');tx(d,(690,1178),'ULAŞIM',17,Y,'b','rt')
 return im,d
def tag(d,s):
 d.polygon([(30,164),(280,164),(264,204),(30,204)],fill=Y);tx(d,(43,170),s,25,G)
def title(d,lines,sz=65):
 for i,t in enumerate(lines):tx(d,(32,226+i*70),t,sz,Y if i==1 else L)
def photo(im,d,name,bbox,credit):
 x,y,w,h=bbox;ph=ImageOps.exif_transpose(Image.open(P/name)).convert('RGB')
 thumb=ImageOps.contain(ph,(w,h-32),Image.Resampling.LANCZOS)
 bg=ImageOps.fit(ph,(w,h-32),Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(20));bg=Image.blend(bg,Image.new('RGB',bg.size,D),.48)
 bg.paste(thumb,((w-thumb.width)//2,((h-32)-thumb.height)//2));im.paste(bg,(x,y))
 d.rectangle((x,y,x+w,y+h),outline=Y,width=2);d.rectangle((x,y+h-32,x+w,y+h),fill=D)
 tx(d,(x+9,y+h-24),credit,14,L,'r')
# Main cover
im,d=canvas();tag(d,'YILBAŞI ULAŞIMI');title(d,['1 OCAK’TA','İETT ÜCRETSİZ!'],76)
photo(im,d,'metrobus.jpg',(32,420,656,420),'ARŞİV • Krnzysf / Wikimedia Commons • CC BY-SA 4.0')
d.rounded_rectangle((32,870,688,1036),radius=14,fill='#DDEBE0');tx(d,(49,887),'KİŞİSELLEŞTİRİLMİŞ',35,G,'b');tx(d,(49,934),'İSTANBULKART İLE',35,G,'b');tx(d,(49,988),'1 Ocak Cuma • İETT ve metrobüs',24,G,'b');im.save(P/'scene0.png')
im.convert('RGB').save(P/'Yilbasi_Ucretsiz_Ulasim_Kapak.jpg',quality=95)
# Local routes
im,d=canvas();tag(d,'31 ARALIK GECESİ');title(d,['BAHÇEŞEHİR’E','EK SEFERLER'],68)
photo(im,d,'bus.jpg',(32,405,350,520),'ARŞİV • Türkdüzenlemeci28 • CC BY-SA 4.0')
for y,code,labels in [(405,'76D',['BAHÇEŞEHİR','ESENKENT','TAKSİM']),(665,'MK15',['BOĞAZKÖY','BAHÇEŞEHİR','OLİMPİYATKÖY'])]:
 d.rounded_rectangle((398,y,688,y+250),radius=11,fill='#DDEBE0')
 tx(d,(415,y+19),code,62,G)
 for j,l in enumerate(labels):tx(d,(415,y+108+j*37),l,22,G,'b')
tx(d,(32,959),'310 ek metrobüs seferi',43,Y);tx(d,(34,1023),'Normal gece seferlerine ilave',24,L,'b');im.save(P/'scene1.png')
# Other services, separately confirmed
im,d=canvas();tag(d,'1 OCAK CUMA');title(d,['ÜCRETSİZ RAYLI','SİSTEM HATLARI'],62)
photo(im,d,'marmaray.jpg',(32,407,656,401),'HALKALI ARŞİV • Zach1055 / Wikimedia Commons • CC BY-SA 4.0')
for j,txt in enumerate(['Marmaray','Sirkeci–Kazlıçeşme','Gayrettepe–Havalimanı–Halkalı']):
 y=836+j*74;d.rounded_rectangle((32,y,688,y+58),radius=7,fill='#DDEBE0');d.rectangle((32,y,44,y+58),fill=Y);tx(d,(59,y+13),txt,30,G,'b')
im.save(P/'scene2.png')
# Closing: not an interruption; gently fade
im=Image.new('RGB',(720,1280),G);d=ImageDraw.Draw(im)
for i in range(13):
 r=90+i*57;d.arc((710-r,1160-r,710+r,1160+r),135,330,fill='#245849',width=2)
d.rectangle((0,0,720,8),fill=Y);d.rectangle((0,1272,720,1280),fill=Y)
d.rounded_rectangle((290,315,430,455),radius=18,fill=Y);tx(d,(360,385),'B!',105,G,'h','mm')
tx(d,(360,551),'BAHÇEKENT',88,L,'h','mm');tx(d,(360,645),'SON DAKİKA',83,Y,'h','mm');d.line((112,715,608,715),fill=Y,width=2)
tx(d,(360,788),'Bölgenin gündemi',31,L,'b','mm');tx(d,(360,974),'@bahcekentsondakika',24,L,'b','mm');im.save(P/'scene3.png')
# TTS is the same male news voice used by the current radar; no music.
tts=Seslen(klasor=os.environ['SESLEN_TTS_MODEL'],is_parcacigi=2,denetim=False)
scripts=[
 "İstanbul'da yeni yılın ilk günü ulaşım müjdesi! Bir Ocak Cuma günü, kişiselleştirilmiş İstanbulkart ile İ E T T otobüsleri ve metrobüs ücretsiz.",
 "Bahçeşehir ve Esenkent'e de ek sefer var. Yılbaşı gecesi yetmiş altı D Taksim hattına ve M K on beş Olimpiyatköy metro hattına ilave otobüsler konulacak. Metrobüste de üç yüz on ek sefer planlandı.",
 "Ayrıca Marmaray, Sirkeci Kazlıçeşme ve Gayrettepe İstanbul Havalimanı Halkalı metro hattı, bir Ocak günü ücretsiz olacak.",
 "Bahçekent Son Dakika."
]
DURS=[]
for n,script in enumerate(scripts):
 p=P/f'speech{n}.wav'
 if not p.exists():wav_yaz(p,tts.tum(script,ses='serdar',ton='merak' if n==0 else 'notr',uslup='haber',hiz=1.04,yogunluk=.60))
 with wave.open(str(p)) as w:DURS.append(math.ceil((w.getnframes()/w.getframerate()+.6)*25)/25)
cmd=['ffmpeg','-y','-v','error','-filter_complex_threads','1']
for n,d in enumerate(DURS):cmd+=['-loop','1','-framerate','25','-t',str(d),'-i',str(P/f'scene{n}.png')]
for n in range(4):cmd+=['-i',str(P/f'speech{n}.wav')]
fil=[]
for n,d in enumerate(DURS):
 fil.append(f'[{n}:v]setsar=1,format=yuv420p,fade=t=in:st=0:d=0.15,fade=t=out:st={d-.18}:d=0.18[v{n}]')
 fil.append(f'[{n+4}:a]aresample=48000,apad,atrim=duration={d},asetpts=PTS-STARTPTS[a{n}]')
fil+=['[v0][v1][v2][v3]concat=n=4:v=1:a=0[v]','[a0][a1][a2][a3]concat=n=4:v=0:a=1,loudnorm=I=-16:TP=-2.5:LRA=7,aresample=48000[a]']
video=P/'Yilbasi_Ucretsiz_Ulasim_Reels.mp4'
cmd+=['-filter_complex',';'.join(fil),'-map','[v]','-map','[a]','-c:v','libx264','-preset','fast','-crf','20','-threads','2','-c:a','aac','-b:a','128k','-movflags','+faststart',str(video)]
subprocess.run(cmd,check=True,timeout=100)
info=json.loads(subprocess.run(['ffprobe','-v','error','-show_entries','stream=codec_type,codec_name,width,height:format=duration','-of','json',str(video)],capture_output=True,text=True,check=True).stdout)
v=next(x for x in info['streams'] if x['codec_type']=='video');a=next(x for x in info['streams'] if x['codec_type']=='audio')
assert (v['codec_name'],v['width'],v['height'],a['codec_name'])==('h264',720,1280,'aac')
print('MP4 validated:',info['format']['duration'],flush=True)
caption='🚌 1 Ocak’ta İstanbul’da ücretsiz ulaşım!\n\nYeni yılın ilk günü, kişiselleştirilmiş İstanbulkart ile İETT otobüsleri ve metrobüs ücretsiz olacak.\n\n31 Aralık’ı 1 Ocak’a bağlayan gece 76D Bahçeşehir/Esenkent–Taksim ve MK15 Boğazköy/Bahçeşehir–Olimpiyatköy Metro hatlarına ek sefer düzenlenecek. Metrobüste 310 ilave sefer planlanıyor.\n\nAyrıca 1 Ocak’ta Marmaray, Sirkeci–Kazlıçeşme ve Gayrettepe–İstanbul Havalimanı–Halkalı Metro hattı ücretsiz olacak.\n\n#Bahçekent #Bahçeşehir #İstanbul #İETT #Yılbaşı'
credit='Görseller: 76D – Türkdüzenlemeci28; Metrobüs – Krnzysf; Halkalı Marmaray – Zach1055 / Wikimedia Commons. CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/); boyutlandırıldı, arşiv fotoğraflarıdır.'
editor='EDİTÖR NOTU: Bugün paylaşılabilir. Ücretsiz ulaşım 1 Ocak içindir; 31 Aralık gecesi ek sefer ayrı bilgi. İETT: https://www.iett.istanbul/Announcement/Detail/3369 • Resmî Gazete: https://www.resmigazete.gov.tr/eskiler/2026/12/20261230-18.pdf • Görsel kredilerini paylaşımda koruyun.'
(P/'aciklama.txt').write_text(caption+'\n\n'+credit,encoding='utf-8')
if '--send' in sys.argv:
 from notify import Bot,BotError
 bot=Bot(os.environ['TELEGRAM_BOT_TOKEN']);cid=bot.private(os.environ['TELEGRAM_CHAT_ID'])
 r=bot.call('sendVideo',{'chat_id':cid,'video':'attach://video','caption':'🚌 1 Ocak ücretsiz ulaşım | Bahçeşehir ek seferleri','supports_streaming':True,'width':720,'height':1280,'duration':round(float(info['format']['duration']))},{'video':video})
 if not isinstance(r,dict) or not r.get('video',{}).get('file_id') or str(r.get('chat',{}).get('id'))!=str(cid):raise BotError('Video teslimatı doğrulanamadı.')
 print('Doğrulanmış özel Telegram video teslimatı: 1',flush=True)
 r=bot.call('sendPhoto',{'chat_id':cid,'photo':'attach://photo'},{'photo':P/'Yilbasi_Ucretsiz_Ulasim_Kapak.jpg'})
 if not isinstance(r,dict) or not r.get('photo') or str(r.get('chat',{}).get('id'))!=str(cid):raise BotError('Kapak teslimatı doğrulanamadı.')
 print('Doğrulanmış özel Telegram kapak teslimatı: 1',flush=True)
 bot.call('sendMessage',{'chat_id':cid,'text':caption+'\n\n'+credit,'link_preview_options':{'is_disabled':True}})
 bot.call('sendMessage',{'chat_id':cid,'text':editor,'link_preview_options':{'is_disabled':True}})
