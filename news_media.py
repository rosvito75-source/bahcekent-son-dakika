"""Branded editorial news graphics and Turkish neural AI narration.
Archival photographs are clearly labelled; no fake event footage or music."""
import argparse, datetime as dt, json, pathlib, re, subprocess, os, math, wave, urllib.request, io
from PIL import Image, ImageDraw, ImageOps, ImageFont
from zoneinfo import ZoneInfo
from media import font as fallback_font
from radar import trusted_image_url, norm
BASE=pathlib.Path(__file__).parent
G='#04362C'; Y='#FFD713'; W='#FFFFFF'; INK='#0F1C1A'; LIGHT='#DDEBE0'; PANEL='#C2D9C9'; SOFT='#536F60'; LINE='#9BB9A6'
def font(n,kind='head'):
 p=BASE/{'head':'BarlowCondensed-Bold.ttf','bold':'Inter-Bold.ttf','body':'Inter-Regular.ttf'}[kind]
 return ImageFont.truetype(str(p),n) if p.is_file() else fallback_font(n,kind)

def clean(s):
 return ' '.join(str(s or '').split())
def upper(s):
 return s.translate(str.maketrans({'i':'İ','ı':'I'})).upper()
def crop(s,n):
 s=clean(s)
 return s if len(s)<=n else s[:n-1].rsplit(' ',1)[0]+'…'
def lines(d,s,f,width):
 out=[]; ln=''
 for word in clean(s).split():
  if d.textlength(word,font=f)>width:
   if ln:out.append(ln);ln=''
   while word and d.textlength(word,font=f)>width:
    end=1
    while end<len(word) and d.textlength(word[:end+1],font=f)<=width:end+=1
    out.append(word[:end]);word=word[end:]
   ln=word
  elif ln and d.textlength(ln+' '+word,font=f)>width:out.append(ln);ln=word
  else:ln=(ln+' '+word).strip()
 if ln:out.append(ln)
 return out
def block(d,s,x,y,width,height,maxsize=84,minsize=26,fill=W,kind='head'):
 for size in range(maxsize,minsize-1,-2):
  f=font(size,kind);ls=lines(d,s,f,width);step=round(size*1.19)
  if len(ls)*step<=height:break
 else:
  f=font(minsize,kind);step=round(minsize*1.19);ls=lines(d,s,f,width)
  limit=max(1,height//step)
  if len(ls)>limit:
   ls=ls[:limit];s=ls[-1]
   while s and d.textlength(s+'…',font=f)>width:s=s[:-1]
   ls[-1]=s+'…'
 for l in ls:d.text((x,y),l,font=f,fill=fill,anchor='lt');y+=step
 return y
def label(i):
 k=i.get('kind'); group=i.get('group')
 if k=='test':return 'SİSTEM TESTİ','TEST • YAYINLIK DEĞİL'
 if k=='municipal_event':return 'ETKİNLİK','RESMÎ ETKİNLİK • TASLAK'
 if k=='municipal_notice':return 'BELEDİYE','RESMÎ DUYURU • TASLAK'
 if k=='uym':return 'TRAFİK','RESMÎ DUYURU • TASLAK'
 return {'yerel':'YEREL GÜNDEM','trafik':'TRAFİK','istanbul':'İSTANBUL','turkiye':'TÜRKİYE','belediye_rss':'BELEDİYE'}.get(group,'GÜNDEM'),'TEYİT BEKLİYOR • TASLAK'
def timestamp(i):
 try:
  v=dt.datetime.fromisoformat(i.get('observed') or i.get('published')).astimezone(ZoneInfo('Europe/Istanbul'))
 except (TypeError,ValueError):v=dt.datetime.now(ZoneInfo('Europe/Istanbul'))
 return v.strftime('%d.%m.%Y  •  %H:%M')
ARCHIVE=pathlib.Path(__file__).with_name('bahcesehir_archive.jpg')
ARCHIVE_CREDIT='Bahçeşehir Gölet Parkı (2020), Mustafa Alali2 / Wikimedia Commons, CC BY-SA 4.0; orantılı küçültüldü. https://commons.wikimedia.org/wiki/File:Bah%C3%A7e%C5%9Fehir_g%C3%B6let_park.jpg'
VOICE_CREDIT='Ses: yapay zekâ (Seslen TTS, CC BY-SA 4.0). https://huggingface.co/seslen-tr/seslen-tts'
def use_archive(i):
 # Only positively identified Bahçeşehir locality. Not for breaking traffic or crimes.
 t=upper(clean(i.get('title'))+' '+clean(i.get('venue')))
 if i.get('kind')=='test':return ARCHIVE.is_file()
 return ARCHIVE.is_file() and 'BAHÇEŞEHİR' in t and i.get('kind') in ('municipal_event','municipal_notice')
def page(story):
 w,h=1080,1920 if story else 1350
 im=Image.new('RGB',(w,h),LIGHT);d=ImageDraw.Draw(im)
 d.rectangle((0,0,w,10),fill=Y)
 return im,d,w,h
def text(d,x,y,msg,size,fill=INK,kind='bold',anchor='lt'):
 d.text((x,y),msg,font=font(size,kind),fill=fill,anchor=anchor)
def header(d,w,story,i):
 y=110 if story else 32
 d.rounded_rectangle((42,y,108,y+66),radius=9,fill=G)
 text(d,75,y+33,'B!',54,Y,'head','mm')
 text(d,126,y+1,'BAHÇEKENT',30,G);text(d,126,y+36,'SON DAKİKA',22,G)
 d.line((390,y,390,y+66),fill=LINE,width=2)
 text(d,408,y+8,'HABER',26,G);text(d,408,y+37,'DOSYASI',20,SOFT)
 text(d,w-42,y+19,timestamp(i).split('  •')[0],25,G,'bold','rt')
 d.line((42,y+88,w-42,y+88),fill=G,width=3)
 return y+117
def footer(d,w,h,story,i,dark=False):
 # Safe area for Reels controls and always preserve draft/disclosure.
 y=h-(190 if story else 105);ink=W if dark else G
 d.line((42,y,w-42,y),fill=Y if dark else G,width=3)
 text(d,42,y+24,'@bahcekentsondakika',26,ink)
 text(d,w-42,y+25,'SİSTEM TESTİ' if i.get('kind')=='test' else 'ÖZEL TASLAK',22,Y if dark else G,'bold','rt')

 d.rectangle((0,h-12,w,h),fill=Y)
def headline(d,s,x,y,width,height,maxsize=105):
 # Variable typography, black-green ink and one yellow marker highlight.
 for size in range(maxsize,29,-2):
  f=font(size);ls=lines(d,s,f,width-26);step=round(size*1.12)
  if len(ls)*step<=height:break
 limit=max(1,height//step)
 if len(ls)>limit:
  ls=ls[:limit];last=ls[-1]
  while last and d.textlength(last+'…',font=f)>width-26:last=last[:-1]
  ls[-1]=last+'…'
 idx=1 if len(ls)>1 else 0
 for n,l in enumerate(ls):
  if n==idx:
   tw=int(d.textlength(l,font=f))
   d.rectangle((x-8,y-5,x+tw+15,y+size+11),fill=Y)
  d.text((x,y),l,font=f,fill=INK,anchor='lt');y+=step
 return y
def facts(i):
 k=i.get('kind')
 if k=='municipal_event':
  v=clean(i.get('start'))
  try:v=dt.datetime.fromisoformat(v).strftime('%d.%m.%Y  •  %H:%M')
  except ValueError:pass
  return [(a,b) for a,b in [('TARİH / SAAT',v),('MEKÂN',clean(i.get('venue'))),('BİLET',clean(i.get('price'))),('YAŞ',clean(i.get('age')))] if b]
 if k=='uym':return [('KURUM','İBB UYM'),('KISITLAMA',clean(i.get('closure')) or 'Resmî duyuru'),('YOL DURUMU','Anlık durum teyit edilmeli.')]
 if k=='test':return [('GÖRSEL','Bahçeşehir Gölet Parkı arşivi'),('VİDEO','Türkçe sesli anlatım'),('DURUM','Gerçek haber değil, sistem testi.')]
 if k=='municipal_notice':return [('DURUM','Resmî duyuru'),('TARİH',timestamp(i))]
 return [('HABER TARİHİ',timestamp(i)),('DURUM','Ayrıntılar teyit bekliyor.')]
def info_rows(d,data,x,y,width,height,compact=False):
 # Adaptive editorial table; rows are real metadata, not invented statistics.
 rows=data[:4];n=len(rows)
 if not n:return
 row_h=max(60,height//n)
 for j,(heading,value) in enumerate(rows):
  yy=y+j*row_h
  if j%2==0:d.rectangle((x,yy,x+width,yy+row_h-1),fill=PANEL)
  d.rectangle((x,yy,x+6,yy+row_h-1),fill=G)
  key_w=295 if compact else 300
  pad=max(12,min(42,(row_h-48)//2))
  block(d,heading,x+18,yy+pad,key_w-30,row_h-pad-10,27 if compact else 32,19,G,'bold')
  block(d,value,x+key_w,yy+pad,width-key_w-18,row_h-pad-10,35 if compact else 42,20,INK,'bold')
def photo_panel(im,d,path,caption,x,y,width,height,archive=False):
 # Archive stays proportional and separate. Event artwork can be re-framed.
 ph=Image.open(path).convert('RGB');bound=height-37
 # Preserve source watermarks and the whole original image.
 thumb=ImageOps.contain(ph,(width,bound),method=Image.Resampling.LANCZOS)
 d.rectangle((x,y,x+width,y+bound),fill=PANEL);im.paste(thumb,(x+(width-thumb.width)//2,y+(bound-thumb.height)//2))
 d.rectangle((x,y+bound,x+width,y+height),fill=G)
 text(d,x+13,y+bound+8,caption,20,W)
 return y+height
def cover(i,path,story=False,photo=None):
 im,d,w,h=page(story);m=42;y=header(d,w,story,i);group,status=label(i)
 foot=h-(190 if story else 105);width=w-2*m
 text(d,m,y,group+'  /  '+status,25,G);y+=60
 has=photo is not None or use_archive(i)
 # Dense but readable 3-4 line headline; longer headlines get smaller font.
 ht=(380 if story else 258) if has else (670 if story else 407)
 title=upper(crop(i.get('title'),260))
 end=headline(d,title,m,y,width,ht,112 if story else 88)
 target=y+ht+15
 y=end+26
 if has:
  ph=max(225,(628 if story else 398)+target-y)
  y=photo_panel(im,d,photo or ARCHIVE,('ETKİNLİK GÖRSELİ' if i.get('kind')=='municipal_event' else 'HABER GÖRSELİ') if photo else 'BAHÇEŞEHİR GÖLET PARKI • ARŞİV / 2020',m,y,width,ph,archive=photo is None)
 else:
  # Clearly distinguish a typography-led news file from genuine event footage.
  boxh=144 if story else 110
  d.rectangle((m,y,w-m,y+boxh),fill=G)
  text(d,m+22,y+17,'HABER NOTU',29,Y)
  block(d,'Paylaşım öncesinde olay görüntüsü ve haber ayrıntıları kontrol edilmeli.',m+22,y+(59 if story else 43),width-44,boxh-43,30 if story else 23,18,W,'body')
  y+=boxh
 y+=26
 text(d,m,y,'BİLGİ DOSYASI',27,G);d.line((m+260,y+17,w-m,y+17),fill=LINE,width=2);y+=52
 remaining=foot-y-22
 info_rows(d,facts(i),m,y,width,max(120,remaining),not story)
 footer(d,w,h,story,i);im.save(path)
def details(i,path,photo=None):
 im,d,w,h=page(True);y=header(d,w,True,i);m=42
 text(d,m,y,'HABERİN AYRINTISI',29,G);y+=58
 end=headline(d,upper(crop(i.get('title'),190)),m,y,w-2*m,420,94)
 y=max(y+350,end+30)
 if photo:
  y=photo_panel(im,d,photo,'HABER GÖRSELİ',m,y,w-2*m,370)+28
 text(d,m,y,'NE BİLİYORUZ?',36,G);y+=62
 info_rows(d,facts(i),m,y,w-2*m,250 if photo else 610)
 y+=285 if photo else 655
 note=(clean(i.get('brief')) or 'Ayrıntılar teyit bekliyor.') if i.get('kind')=='rss' else 'Etkinliğin güncel durumu kontrol edilmeli.' if i.get('kind')=='municipal_event' else 'Bu bir sistem testidir.' if i.get('kind')=='test' else 'Güncel durum kontrol edilmeli.'
 d.rectangle((m,y,w-m,y+180),fill=G)
 block(d,crop(note,260),m+25,y+22,w-2*m-50,143,32,23,W,'body')
 footer(d,w,h,True,i);im.save(path)
def closing(i,path):
 im=Image.new('RGB',(1080,1920),G);d=ImageDraw.Draw(im)
 d.rectangle((0,0,1080,12),fill=Y)
 d.rounded_rectangle((419,475,661,717),radius=30,fill=Y)
 text(d,540,596,'B!',160,G,'head','mm')
 text(d,540,818,'BAHÇEKENT',106,W,'head','mm')
 text(d,540,950,'SON DAKİKA',106,Y,'head','mm')
 d.line((185,1038,895,1038),fill=Y,width=3)
 text(d,540,1120,'@bahcekentsondakika',38,W,'bold','mm')
 text(d,540,1235,'GELİŞMELERİ TAKİP EDİN',32,Y,'bold','mm')

 footer(d,1080,1920,True,i,True);im.save(path)
def voice_scripts(i):
 k=i.get('kind');title=crop(i.get('title'),260);title=title.replace('…','')
 if k=='test':
  return ['Bahçekent Son Dakika. Yeni haber tasarımımızla karşınızdayız!', 'Bu video, Türkçe seslendirme ve görsel gönderim testidir. Bahçeşehir Gölet Parkı görüntüsü arşivden alınmıştır.', 'Bahçekent Son Dakika. Gelişmeleri takip edin.']
 if k=='municipal_event':
  details=' '.join(clean(i.get(x)) for x in ('start','venue','price') if i.get(x))
  return [f'Başakşehir Belediyesinin etkinlik programında: {title}.',f'{details}. Bilet durumu etkinliğin resmî sayfasından kontrol edilebilir.','Bahçekent Son Dakika. Gelişmeleri takip edin.']
 if k in ('municipal_notice','uym'):
  return [f'Resmî duyuru: {title}.','Duyurunun güncel durumu resmî kaynaktan kontrol edilmelidir.','Bahçekent Son Dakika. Gelişmeleri takip edin.']
 return [title.rstrip('.!?')+'.',clean(i.get('brief')) or 'Gelişmenin ayrıntıları henüz bağımsız olarak doğrulanmadı.', 'Bahçekent Son Dakika.']
def narrate(i,out):
 from seslen_tts import Seslen,wav_yaz
 model=os.environ.get('SESLEN_TTS_MODEL')
 if not model or not pathlib.Path(model).is_dir():raise RuntimeError('Ses modeli kurulmadı.')
 tts=Seslen(klasor=model,is_parcacigi=2,denetim=False)
 durations=[]
 for n,script in enumerate(voice_scripts(i)):
  path=out/f'voice{n}.wav'
  # Engaging but not sensational: neutral for unverified or distressing news.
  sensitive=any(x in norm(i.get('title','')) for x in ('oldu','hayatini kaybetti','yaralandi','yangin','kaza','saldiri','deprem','yikim'))
  tone='merak' if n==0 and not sensitive else 'notr'
  wav_yaz(path,tts.tum(script,ses='serdar',ton=tone,uslup='haber',hiz=1.02,yogunluk=0.58))
  with wave.open(str(path),'rb') as wav:
   length=wav.getnframes()/wav.getframerate()
  if not 0.7<length<45:raise ValueError('Ses uzunluğu doğrulanamadı.')
  durations.append(math.ceil((length+0.65)*25)/25)
 return durations
def event_photo(i,out):
 # Only exact images linked by the publisher feed or official event page.
 url=i.get('image_url','')
 if i.get('kind')=='municipal_event':
  if not re.fullmatch(r'https://bilet\.basaksehir\.bel\.tr/upload/etkinlik/[A-Za-z0-9_./-]+\.(?:jpg|jpeg|png)',url,re.I) or '..' in url:return None
 elif i.get('kind')=='rss':
  if not trusted_image_url(url,i.get('group','')):return None
 else:return None
 class NoRedirect(urllib.request.HTTPRedirectHandler):
  def redirect_request(self,*args,**kwargs):return None
 try:
  op=urllib.request.build_opener(NoRedirect())
  with op.open(urllib.request.Request(url,headers={'User-Agent':'BahcekentNewsRadar/1.0 official event preview'}),timeout=9) as r:data=r.read(5_000_001)
  if len(data)>5_000_000:return None
  with Image.open(io.BytesIO(data)) as p:
   if p.format not in ('JPEG','PNG','WEBP') or p.width*p.height>20_000_000 or p.width<300 or p.height<150:return None
   p.verify()
  with Image.open(io.BytesIO(data)) as p:
   q=p.convert('RGB');q.thumbnail((1600,1600));q.save(out/'event_photo.jpg',quality=94)
  return out/'event_photo.jpg'
 except (OSError,ValueError,Image.DecompressionBombError):return None
def render(i,out):
 out=pathlib.Path(out);out.mkdir(parents=True,exist_ok=True)
 photo=event_photo(i,out)
 if photo is None and i.get('kind')!='test':raise RuntimeError('Olayla ilişkili kaynak görseli alınamadı; eksik haber gönderilmez.')
 cover(i,out/'haber_4x5.png',False,photo);cover(i,out/'haber_9x16.png',True,photo);details(i,out/'ayrinti.png',photo);closing(i,out/'kapanis.png')
 durations=narrate(i,out)
 cmd=['ffmpeg','-y','-loglevel','error','-filter_complex_threads','1']
 for p,dur in zip(('haber_9x16.png','ayrinti.png','kapanis.png'),durations):
  cmd+=['-loop','1','-framerate','25','-t',f'{dur:.2f}','-i',str(out/p)]
 for n in range(3):cmd+=['-i',str(out/f'voice{n}.wav')]
 filters=[]
 for n,dur in enumerate(durations):
  filters.append(f'[{n}:v]scale=720:1280,setsar=1,format=yuv420p,fps=25,settb=AVTB[v{n}]')
  adur=dur-.24 if n<2 else dur
  filters.append(f'[{n+3}:a]aresample=48000,highpass=f=70,apad,atrim=duration={adur:.2f},asetpts=PTS-STARTPTS[a{n}]')
 filters.append(f'[v0][v1]xfade=transition=smoothleft:duration=0.24:offset={durations[0]-.24:.2f}[v01]')
 filters.append(f'[v01][v2]xfade=transition=fade:duration=0.24:offset={sum(durations[:2])-.48:.2f},format=yuv420p[v]')
 filters.append('[a0][a1][a2]concat=n=3:v=0:a=1[mix]')
 filters.append('[mix]loudnorm=I=-16:TP=-1.5:LRA=7,aresample=48000[a]')
 cmd+=['-filter_complex',';'.join(filters),'-map','[v]','-map','[a]','-c:v','libx264','-preset','fast','-crf','22','-threads','2','-c:a','aac','-b:a','112k','-movflags','+faststart',str(out/'haber_video.mp4')]
 subprocess.run(cmd,check=True,timeout=95,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
 credits=('Görsel: '+str(i.get('publisher','Haber kaynağı'))+' makale/etkinlik görseli. Olayı gösterdiği ve yayın izni editörce teyit edilmeli. '+str(i.get('link',''))+'\n') if photo else (ARCHIVE_CREDIT+'\n' if use_archive(i) else '')
 (out/'media_credits.txt').write_text(credits+VOICE_CREDIT,encoding='utf-8')
 return out/'haber_4x5.png',out/'haber_video.mp4'
def main():
 p=argparse.ArgumentParser();p.add_argument('item',type=pathlib.Path);p.add_argument('--output',required=True,type=pathlib.Path);a=p.parse_args();render(json.loads(a.item.read_text()),a.output)
if __name__=='__main__':main()
