"""Branded editorial news graphics and Turkish neural AI narration.
Archival photographs are clearly labelled; no fake event footage or music."""
import argparse, datetime as dt, json, pathlib, re, subprocess, os, math, wave
from PIL import Image, ImageDraw, ImageOps
from zoneinfo import ZoneInfo
from media import font, G, Y, W
DARK='#032722'; SOFT='#BFD7CE'; GRID='#0E463E'; LIGHT='#F5F7F3'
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
 im=Image.new('RGB',(w,h),G);d=ImageDraw.Draw(im)
 d.rectangle((0,0,w,9),fill=Y)
 return im,d,w,h
def header(d,w,story,i):
 y=122 if story else 48
 d.rounded_rectangle((48,y,124,y+76),radius=13,fill=Y)
 d.text((86,y+38),'B!',font=font(45),fill=G,anchor='mm')
 d.text((145,y+12),'BAHÇEKENT / SON DAKİKA',font=font(35,'bold'),fill=W)
 d.text((w-48,y+25),timestamp(i).split('  •')[0],font=font(30,'bold'),fill=Y,anchor='ra')
 d.line((48,y+112,w-48,y+112),fill=Y,width=4)
 return y+132
def footer(d,w,h,story,i):
 y=h-(222 if story else 114)
 d.rectangle((0,y,w,h),fill=G);d.rectangle((0,y,w,y+6),fill=Y)
 d.text((48,y+26),'@bahcekentsondakika',font=font(29,'bold'),fill=W)
 d.text((w-48,y+26),'ÖZEL TASLAK' if i.get('kind')!='test' else 'SİSTEM TESTİ',font=font(27,'bold'),fill=Y,anchor='ra')
 d.text((48,y+67),'YAPAY ZEKÂ SESLENDİRMESİ  •  EDİTÖR ONAYI GEREKLİ',font=font(22,'body'),fill=SOFT)
def headline(d,s,x,y,width,height,maxsize=96):
 # White leading lines, gold emphasis at the close; no changed headline facts.
 for size in range(maxsize,31,-2):
  f=font(size);ls=lines(d,s,f,width);step=round(size*1.13)
  if len(ls)*step<=height:break
 limit=max(1,height//step)
 if len(ls)>limit:
  ls=ls[:limit];last=ls[-1]
  while last and d.textlength(last+'…',font=f)>width:last=last[:-1]
  ls[-1]=last+'…'
 for n,l in enumerate(ls):
  d.text((x,y),l,font=f,fill=Y if n==len(ls)-1 else W,anchor='lt');y+=step
 return y
def cover(i,path,story=False):
 im,d,w,h=page(story);y=header(d,w,story,i);m=52;group,status=label(i)
 has=use_archive(i)
 if has:
  # Photo in its own full-aspect panel: no fabricated incident image.
  photo=Image.open(ARCHIVE).convert('RGB')
  pw=w;ph=round(pw*photo.height/photo.width)
  if not story:
   pw=880 if len(clean(i.get('title')))<78 else 720 if len(clean(i.get('title')))<145 else 620
   ph=round(pw*photo.height/photo.width)
  im.paste(photo.resize((pw,ph),Image.Resampling.LANCZOS),((w-pw)//2,y))
  y+=ph+13
  d.text((m,y),'BAHÇEŞEHİR GÖLET PARKI • ARŞİV / 2020',font=font(24,'bold'),fill=W)
  y+=48
 else:
  # No falsely implied picture: a distinct, high-contrast editorial cover.
  d.text((m,y+32),timestamp(i).split('  •  ')[-1]+'  •  HABER RADARI',font=font(30,'bold'),fill=SOFT)
  y+=122
 tw=min(w-2*m,int(d.textlength(group,font=font(39)))+58)
 d.rectangle((m,y,m+tw,y+65),fill=Y);d.text((m+19,y+10),group,font=font(39),fill=G);y+=96
 foot=h-(222 if story else 114)
 title=upper(crop(i.get('title'),260))
 # Densely set leading title, hold 65 px status band.
 height=max(100,foot-y-75)
 headline.top=y;end=headline(d,title,m,y,w-2*m,height,90 if story else 72)
 sy=foot-61
 d.line((m,sy-10,w-m,sy-10),fill=Y,width=3)
 d.text((m,sy+4),status,font=font(28,'bold'),fill=Y)
 footer(d,w,h,story,i);im.save(path)
def details(i,path):
 im,d,w,h=page(True);y=header(d,w,True,i);m=52
 d.rectangle((m,y,m+425,y+68),fill=Y)
 d.text((m+20,y+12),'HABERİN AYRINTISI',font=font(38),fill=G)
 data=[]
 if i.get('kind')=='municipal_event':
  for title,key in [('TARİH / SAAT','start'),('MEKÂN','venue'),('BİLET','price')]:
   if i.get(key):data.append((title,clean(i[key])))
 elif i.get('kind')=='uym':
  data=[('KAYNAK','İBB Ulaşım Yönetim Merkezi'),('KISITLAMA',clean(i.get('closure')) or 'Resmî duyuru'),('DURUM','Yeniden açılma ve anlık yoğunluk doğrulanmadı.')]
 elif i.get('kind')=='test':
  data=[('GÖRSEL','Bahçeşehir Gölet Parkı arşiv fotoğrafı'),('VİDEO','Türkçe yapay zekâ seslendirmesi'),('DURUM','Bu bir sistem testidir, gerçek haber değildir.')]
 else:
  data=[('KAYNAK',crop(i.get('publisher') or 'Haber kaynağı',90)),('KONTROL',timestamp(i)),('DURUM','Editör teyidi gerekiyor.' if i.get('kind')=='rss' else 'Resmî duyuru; güncelliği kontrol edin.')]
 y+=133
 for heading,value in data:
  d.text((m,y),heading,font=font(31,'bold'),fill=Y)
  y+=52
  end=block(d,value,m,y,w-2*m,215,66,32,W,'bold')
  y=max(y+240,end+25)
  d.line((m,y,w-m,y),fill=Y,width=3);y+=45
 footer(d,w,h,True,i);im.save(path)
def closing(i,path):
 im,d,w,h=page(True)
 d.rounded_rectangle((400,480,680,760),radius=42,fill=Y)
 d.text((540,620),'B!',font=font(170),fill=G,anchor='mm')
 d.text((540,865),'BAHÇEKENT',font=font(96),fill=W,anchor='mm')
 d.text((540,980),'SON DAKİKA',font=font(96),fill=Y,anchor='mm')
 d.text((540,1130),'@bahcekentsondakika',font=font(38,'bold'),fill=W,anchor='mm')
 d.text((540,1260),'GELİŞMELERİ TAKİP EDİN',font=font(34,'bold'),fill=Y,anchor='mm')
 d.text((540,1400),'Ses: Seslen TTS • yapay zekâ',font=font(24,'body'),fill=SOFT,anchor='mm')
 footer(d,w,h,True,i);im.save(path)
def voice_scripts(i):
 k=i.get('kind');title=crop(i.get('title'),260);title=title.replace('…','')
 if k=='test':
  return ['Bahçekent Son Dakika. Yeni haber tasarımımızla karşınızdayız!', 'Bu video, Türkçe seslendirme ve görsel gönderim testidir. Bahçeşehir Gölet Parkı görüntüsü arşivden alınmıştır.', 'Bahçekent Son Dakika. Gelişmeleri takip edin.']
 if k=='municipal_event':
  details=' '.join(clean(i.get(x)) for x in ('start','venue','price') if i.get(x))
  return [f'Başakşehir Belediyesinin etkinlik programında: {title}.',f'{details}. Bilet durumu etkinliğin resmî sayfasından kontrol edilebilir.','Bahçekent Son Dakika. Gelişmeleri takip edin.']
 if k in ('municipal_notice','uym'):
  return [f'Resmî duyuru: {title}.','Duyurunun güncel durumu resmî kaynaktan kontrol edilmelidir.','Bahçekent Son Dakika. Gelişmeleri takip edin.']
 return [f'Haber radarında yeni bir başlık: {title}.','Bu haber başlığı editör teyidi bekliyor. Henüz kesinleşmiş bilgi olarak paylaşılmadı.','Bahçekent Son Dakika. Gelişmeleri takip edin.']
def narrate(i,out):
 from seslen_tts import Seslen,wav_yaz
 model=os.environ.get('SESLEN_TTS_MODEL')
 if not model or not pathlib.Path(model).is_dir():raise RuntimeError('Ses modeli kurulmadı.')
 tts=Seslen(klasor=model,is_parcacigi=2,denetim=False)
 durations=[]
 for n,script in enumerate(voice_scripts(i)):
  path=out/f'voice{n}.wav'
  # Engaging but not sensational: neutral for unverified or distressing news.
  tone='heyecan' if n==0 and i.get('kind') in ('test','municipal_event') else 'notr'
  wav_yaz(path,tts.tum(script,ses='nehir',ton=tone,hiz=1.02))
  with wave.open(str(path),'rb') as wav:
   length=wav.getnframes()/wav.getframerate()
  if not 0.7<length<45:raise ValueError('Ses uzunluğu doğrulanamadı.')
  durations.append(math.ceil((length+0.65)*25)/25)
 return durations
def render(i,out):
 out=pathlib.Path(out);out.mkdir(parents=True,exist_ok=True)
 cover(i,out/'haber_4x5.png');cover(i,out/'haber_9x16.png',True);details(i,out/'ayrinti.png');closing(i,out/'kapanis.png')
 durations=narrate(i,out)
 cmd=['ffmpeg','-y','-loglevel','error','-filter_complex_threads','1']
 for p,dur in zip(('haber_9x16.png','ayrinti.png','kapanis.png'),durations):
  cmd+=['-loop','1','-framerate','25','-t',f'{dur:.2f}','-i',str(out/p)]
 for n in range(3):cmd+=['-i',str(out/f'voice{n}.wav')]
 filters=[]
 for n,dur in enumerate(durations):
  filters.append(f'[{n}:v]scale=720:1280,setsar=1,format=yuv420p,fps=25,fade=t=in:st=0:d=0.18,fade=t=out:st={dur-0.20:.2f}:d=0.20[v{n}]')
  filters.append(f'[{n+3}:a]aresample=48000,highpass=f=70,apad,atrim=duration={dur:.2f},asetpts=PTS-STARTPTS[a{n}]')
 filters.append('[v0][a0][v1][a1][v2][a2]concat=n=3:v=1:a=1[v][mix]')
 filters.append('[mix]loudnorm=I=-16:TP=-1.5:LRA=7,aresample=48000[a]')
 cmd+=['-filter_complex',';'.join(filters),'-map','[v]','-map','[a]','-c:v','libx264','-preset','fast','-crf','22','-threads','2','-c:a','aac','-b:a','112k','-movflags','+faststart',str(out/'haber_video.mp4')]
 subprocess.run(cmd,check=True,timeout=95,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
 (out/'media_credits.txt').write_text((ARCHIVE_CREDIT+'\n' if use_archive(i) else '')+VOICE_CREDIT,encoding='utf-8')
 return out/'haber_4x5.png',out/'haber_video.mp4'
def main():
 p=argparse.ArgumentParser();p.add_argument('item',type=pathlib.Path);p.add_argument('--output',required=True,type=pathlib.Path);a=p.parse_args();render(json.loads(a.item.read_text()),a.output)
if __name__=='__main__':main()
