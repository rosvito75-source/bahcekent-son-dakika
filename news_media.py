"""Branded original news graphics. No stock or simulated event photographs,
no music and no publication. A silent motion-card preview, not event footage."""
import argparse, datetime as dt, json, pathlib, re, subprocess
from PIL import Image, ImageDraw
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
def page(story):
 w,h=1080,1920 if story else 1350
 im=Image.new('RGB',(w,h),DARK);d=ImageDraw.Draw(im)
 for y in range(0,h,100): d.line((0,y,w,y),fill=GRID,width=1)
 for x in range(0,w,100): d.line((x,0,x,h),fill=GRID,width=1)
 d.polygon([(770,0),(1080,0),(1080,650)],fill=G)
 d.line((770,0,1080,650),fill=Y,width=4)
 d.rectangle((0,0,w,12),fill=Y)
 return im,d,w,h
def header(d,w,y):
 d.rounded_rectangle((54,y,130,y+76),radius=14,fill=Y)
 d.text((92,y+38),'B!',font=font(46),fill=DARK,anchor='mm')
 d.text((151,y+5),'BAHÇEKENT',font=font(30,'bold'),fill=W)
 d.text((151,y+42),'SON DAKİKA',font=font(30,'bold'),fill=Y)
def footer(d,w,h,story):
 y=h-(240 if story else 132)
 d.rectangle((0,y,w,h),fill=G);d.rectangle((0,y,w,y+6),fill=Y)
 d.text((54,y+32),'@bahcekentsondakika',font=font(30,'bold'),fill=W)
 d.text((54,y+76),'ÖZEL EDİTÖR TASLAĞI  •  OTOMATİK YAYIN YOK',font=font(22,'body'),fill=SOFT)
def icon(d,group,x,y,size):
 # Clearly schematic geometry, not source photography.
 c=Y;line=max(4,size//28);a=size//2;left=x-a;top=y-a;right=x+a;bottom=y+a
 d.ellipse((left,top,right,bottom),outline=GRID,width=line+2)
 d.ellipse((left+24,top+24,right-24,bottom-24),outline=SOFT,width=max(2,line//2))
 r=int(size*.26);lw=max(5,line)
 if group=='ETKİNLİK':
  d.rounded_rectangle((x-r,y-r,x+r,y+r),radius=10,outline=c,width=lw)
  d.line((x-r,y-r//3,x+r,y-r//3),fill=c,width=lw)
  for dx in (-r//2,r//2):d.line((x+dx,y-r-12,x+dx,y-r+18),fill=c,width=lw)
  for dx in (-r//2,0,r//2):d.ellipse((x+dx-4,y+14,x+dx+4,y+22),fill=W)
 elif group=='TRAFİK':
  d.line((x-r,y+r,x-r//2,y-r),fill=c,width=lw);d.line((x+r,y+r,x+r//2,y-r),fill=c,width=lw)
  for dy in (-r+12,-r//2+14,r//3):d.line((x,y+dy,x,y+dy+16),fill=W,width=lw)
 else:
  d.rounded_rectangle((x-r,y-r,x+r,y+r),radius=8,outline=c,width=lw)
  d.rectangle((x-r+16,y-r+16,x-r+42,y-r+48),fill=SOFT)
  for dy in (-r+18,-r+40,2*r//5):
   d.line((x-r+52 if dy<0 else x-r+16,y+dy,x+r-16,y+dy),fill=W,width=lw)
def cover(i,path,story=False):
 im,d,w,h=page(story);header(d,w,145 if story else 55);m=54
 group,status=label(i);y=315 if story else 200
 d.text((m,y),timestamp(i),font=font(29,'body'),fill=SOFT)
 y+=66;d.rectangle((m,y,m+min(570,round(d.textlength(group,font=font(39)))+66),y+68),fill=Y)
 d.text((m+20,y+12),group,font=font(39),fill=DARK)
 y+=112
 end=block(d,upper(crop(i.get('title'),280)),m,y,w-2*m,800 if story else 480,85 if story else 77,36)
 box_y=max(end+35,1120 if story else 840)
 bottom=h-(285 if story else 175)
 box_y=min(box_y,bottom-210)
 gap=box_y-end-30
 if gap>=174:
  size=min(295,gap-12)
  icon(d,group,w-54-size//2,end+gap//2,size)
  if gap>=240:
   d.text((m,end+gap//2-25),'BAHÇEKENT HABER RADARI',font=font(27,'bold'),fill=SOFT)
 d.rounded_rectangle((m,box_y,w-m,bottom),radius=18,fill=G,outline=GRID,width=3)
 d.text((m+28,box_y+26),status,font=font(30,'bold'),fill=Y)
 if i.get('kind')=='municipal_event':
  note=' • '.join(clean(i.get(k)) for k in ['start','venue','price'] if i.get(k))
 elif i.get('kind')=='test':note='Bu bir deneme görselidir; gerçek haber değildir.'
 else:note='Kaynak başlığı / resmî duyuru. Paylaşımdan önce güncelliği kontrol edin.'
 block(d,note,m+28,box_y+86,w-2*m-56,bottom-box_y-102,38 if story else 32,24,SOFT,'bold')
 footer(d,w,h,story);im.save(path)
def details(i,path):
 im,d,w,h=page(True);header(d,w,145);m=54
 group,status=label(i)
 d.text((m,315),'HABERİN AYRINTISI',font=font(40,'bold'),fill=Y)
 data=[]
 if i.get('kind')=='municipal_event':
  for title,key in [('TARİH / SAAT','start'),('MEKÂN','venue'),('BİLET','price')]:
   if i.get(key):data.append((title,clean(i[key])))
 elif i.get('kind')=='uym':
  data=[('KAYNAK','İBB Ulaşım Yönetim Merkezi'),('KISITLAMA',clean(i.get('closure')) or 'Resmî duyuru'),('DURUM','Yeniden açılma ve anlık yoğunluk doğrulanmadı.')]
 elif i.get('kind')=='test':
  data=[('FORMAT','4:5 haber kapağı'),('VİDEO','9:16 hareketli grafik'),('DURUM','Özel Telegram test gönderimi')]
 else:
  src=clean(i.get('publisher') or 'Kaynak') 
  data=[('KAYNAK',crop(src,90)),('KONTROL',timestamp(i)),('DURUM','Haber metni ve gerçek görseller editör teyidi bekliyor.')]
 y=430
 for heading,value in data:
  d.rounded_rectangle((m,y,w-m,y+320),radius=18,fill=G,outline=GRID,width=3)
  d.text((m+30,y+28),heading,font=font(30,'bold'),fill=Y)
  block(d,value,m+30,y+96,w-2*m-60,195,55,28,W,'bold')
  y+=350
 footer(d,w,h,True);im.save(path)
def closing(i,path):
 im,d,w,h=page(True)
 d.rounded_rectangle((400,605,680,885),radius=50,fill=Y)
 d.text((540,745),'B!',font=font(170),fill=DARK,anchor='mm')
 d.text((540,960),'BAHÇEKENT',font=font(88),fill=W,anchor='mm')
 d.text((540,1070),'SON DAKİKA',font=font(88),fill=Y,anchor='mm')
 d.text((540,1210),'@bahcekentsondakika',font=font(36,'bold'),fill=W,anchor='mm')
 d.text((540,1340),'EDİTÖR ONAYI BEKLENİYOR',font=font(31,'bold'),fill=SOFT,anchor='mm')
 footer(d,w,h,True);im.save(path)
def render(i,out):
 out=pathlib.Path(out);out.mkdir(parents=True,exist_ok=True)
 cover(i,out/'haber_4x5.png')
 cover(i,out/'haber_9x16.png',True);details(i,out/'ayrinti.png');closing(i,out/'kapanis.png')
 # A continuous slow zoom, crossfade and clean branded hold. Silent motion graphic;
 # no synthetic event footage, background music, or unverified voiceover.
 cmd=['ffmpeg','-y','-loglevel','error','-filter_complex_threads','1']
 for p,dur in [('haber_9x16.png',6),('ayrinti.png',5),('kapanis.png',3)]:
  cmd+=['-loop','1','-framerate','25','-t',str(dur),'-i',str(out/p)]
 filt=('[0:v]scale=1080:1920,zoompan=z=\'min(zoom+0.00020,1.03)\':x=\'iw/2-iw/zoom/2\':y=\'ih/2-ih/zoom/2\':d=1:s=720x1280:fps=25,setsar=1,format=yuv420p,settb=1/25[a];'
       '[1:v]scale=720:1280,setsar=1,format=yuv420p,settb=1/25[b];'
       '[2:v]scale=720:1280,setsar=1,format=yuv420p,settb=1/25[c];'
       '[a][b]xfade=transition=fade:duration=0.55:offset=5.45[ab];[ab][c]xfade=transition=fade:duration=0.5:offset=9.95,format=yuv420p[v]')
 cmd+=['-filter_complex',filt,'-map','[v]','-an','-c:v','libx264','-preset','fast','-crf','22','-threads','2','-movflags','+faststart',str(out/'haber_video.mp4')]
 subprocess.run(cmd,check=True,timeout=65,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
 return out/'haber_4x5.png',out/'haber_video.mp4'
def main():
 p=argparse.ArgumentParser();p.add_argument('item',type=pathlib.Path);p.add_argument('--output',required=True,type=pathlib.Path);a=p.parse_args();render(json.loads(a.item.read_text()),a.output)
if __name__=='__main__':main()
