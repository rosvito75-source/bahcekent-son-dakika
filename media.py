"""Original graphical preview of official closure notices. No third-party imagery or music."""
import argparse,datetime as dt, json, pathlib, re, subprocess
from PIL import Image,ImageDraw,ImageFont
from zoneinfo import ZoneInfo
G='#002F2B';Y='#FBC639';R='#CC3C28';W='#FFFFFF';P='#F3F1E8';K='#102F2B'
F='/usr/share/fonts/truetype/artifacts/oswald/Oswald_700Bold.ttf'
H='/usr/share/fonts/truetype/artifacts/roboto/Roboto_700Bold.ttf'
B='/usr/share/fonts/truetype/artifacts/roboto/Roboto_400Regular.ttf'
import os
def font(n,kind='head'):
 paths=[os.environ.get({'head':'HEAD_FONT','bold':'BOLD_FONT','body':'BODY_FONT'}[kind]),{'head':F,'bold':H,'body':B}[kind],'/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if kind!='body' else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf']
 for p in paths:
  if p and pathlib.Path(p).exists():return ImageFont.truetype(p,n)
 return ImageFont.load_default(size=n)
def wrap(d,s,f,w):
 lines=[];line=''
 for word in s.split():
  t=(line+' '+word).strip()
  if line and d.textlength(t,font=f)>w:lines.append(line);line=word
  else:line=t
 if line:lines.append(line)
 return lines
def fit(d,s,w,size=74,maxlines=4):
 for z in range(size,24,-2):
  f=font(z);lines=wrap(d,s,f,w)
  if len(lines)<=maxlines:return f,lines,z+14
 return font(24),wrap(d,s,font(24),w),38
def brand(d,W,y=0):
 d.rectangle((0,y,W,y+110),fill=G);d.rectangle((0,y,W,y+7),fill=Y);d.ellipse((30,y+19,100,y+89),fill=Y)
 d.text((65,y+54),'B!',font=font(42),fill=G,anchor='mm')
 d.text((125,y+23),'BAHÇEKENT',font=font(30),fill='white');d.text((125,y+57),'SON DAKİKA',font=font(30),fill=Y)
 d.text((W-36,y+57),'TRAFİK RADARI',font=font(27),fill='white',anchor='rm')
def card(item,out,story=False,scene=0):
 w,h=(1080,1920) if story else (1080,1350)
 im=Image.new('RGB',(w,h),P);d=ImageDraw.Draw(im);brand(d,w,105 if story else 0)
 m=54; y=240 if story else 144
 checked=dt.datetime.fromisoformat(item['observed']).astimezone(ZoneInfo('Europe/Istanbul')).strftime('%d.%m.%Y • %H:%M')
 d.text((m,y),checked+' • İBB DUYURUSU',font=font(30,'bold'),fill=G);y+=62
 # The reported route and restriction are verbatim facts only; no sensor values or fake map.
 text=item['title'].split(',')[0]
 remaining=item['title'][len(text):].lstrip(', ')
 headline=(text+'\nTRAFİK UYARISI').upper().replace('I','I')
 d.rectangle((m,y,w-m,y+70),fill=R);d.text((m+23,y+12),'TRAFİK KISITLAMASI',font=font(40),fill=W);y+=105
 f,lines,step=fit(d,headline,w-2*m,90 if story else 82,3)
 for line in lines:d.text((m,y),line,font=f,fill=G);y+=step
 y+=28
 # symbolic illustration, not a navigation or geographic map
 road_y=y;road_h=210 if story else 185
 d.rounded_rectangle((m,road_y,w-m,road_y+road_h),radius=18,fill=G)
 cx=w//2
 d.line((m+48,road_y+road_h//2,w-m-48,road_y+road_h//2),fill='#B9D2C8',width=5)
 for x in range(m+68,w-m-100,112):d.line((x,road_y+road_h//2-40,x+66,road_y+road_h//2-40),fill=Y,width=7)
 for x in range(m+68,w-m-100,112):d.line((x,road_y+road_h//2+40,x+66,road_y+road_h//2+40),fill=Y,width=7)
 d.ellipse((cx-49,road_y+road_h//2-49,cx+49,road_y+road_h//2+49),fill=R,outline=W,width=5);d.rounded_rectangle((cx-30,road_y+road_h//2-8,cx+30,road_y+road_h//2+8),radius=3,fill=W)
 y+=road_h+30
 d.text((m,y),'İBB DUYURUSUNDA',font=font(34),fill=R);y+=54
 f=font(42 if story else 36,'bold')
 for line in wrap(d,remaining,f,w-2*m):d.text((m,y),line,font=f,fill=K);y+=56 if story else 46
 y+=22
 d.line((m,y,w-m,y),fill=G,width=3);y+=32
 note='Anlık hız veya yolun yeniden açıldığı teyit edilmedi. Şematik görsel.'
 f=font(28,'body')
 for line in wrap(d,note,f,w-2*m):d.text((m,y),line,font=f,fill=G);y+=39
 foot=h-(245 if story else 130)
 d.rectangle((0,foot,w,h),fill=G);d.rectangle((0,foot,w,foot+8),fill=Y)
 d.text((m,foot+31),'@bahcekentsondakika',font=font(32,'bold'),fill=W)
 d.text((w-m,foot+40),'ONAY BEKLEYEN TASLAK',font=font(24),fill=Y,anchor='ra')
 im.save(out)
def end_card(path):
 im=Image.new('RGB',(1080,1920),G);d=ImageDraw.Draw(im)
 d.rectangle((0,0,1080,12),fill=Y);d.ellipse((400,600,680,880),fill=Y);d.text((540,740),'B!',font=font(160),fill=G,anchor='mm')
 d.text((540,950),'BAHÇEKENT',font=font(82),fill=W,anchor='mm')
 d.text((540,1050),'SON DAKİKA',font=font(82),fill=Y,anchor='mm')
 d.text((540,1170),'@bahcekentsondakika',font=font(35,'bold'),fill=W,anchor='mm')
 d.text((540,1280),'GÜNCEL YOL DURUMUNU KONTROL EDİN',font=font(32),fill=Y,anchor='mm');im.save(path)
def main():
 p=argparse.ArgumentParser();p.add_argument('report',type=pathlib.Path);p.add_argument('--output',type=pathlib.Path,default=pathlib.Path('media'));p.add_argument('--id');p.add_argument('--no-video',action='store_true');a=p.parse_args()
 d=json.loads(a.report.read_text());items=[i for i in d['candidates'] if i['kind']=='uym' and i['recent']]
 if a.id:items=[i for i in items if i['id']==a.id]
 if not items:raise SystemExit('No fresh official closure candidate (no fabricated media).')
 a.output.mkdir(parents=True,exist_ok=True);item=items[0]
 card(item,a.output/'trafik_4x5.png');card(item,a.output/'trafik_9x16.png',True);end_card(a.output/'end.png')
 cap=f"İBB Ulaşım Yönetim Merkezi'nin duyurusuna göre: {item['title']} Duyuru kontrolü: {dt.datetime.fromisoformat(item['observed']).astimezone(ZoneInfo('Europe/Istanbul')).strftime('%d.%m.%Y %H:%M')}. Açılış durumu ayrıca doğrulanmalıdır. Kaynak: {item['link']} #İstanbul #Trafik"
 (a.output/'aciklama.txt').write_text(cap)
 if not a.no_video:
  subprocess.run(['ffmpeg','-y','-loglevel','error','-loop','1','-t','8','-i',str(a.output/'trafik_9x16.png'),'-loop','1','-t','3','-i',str(a.output/'end.png'),'-filter_complex','[0:v]scale=720:1280,setsar=1,format=yuv420p,fps=25,fade=t=in:st=0:d=0.3,fade=t=out:st=7.6:d=0.4[a];[1:v]scale=720:1280,setsar=1,format=yuv420p,fps=25,fade=t=in:st=0:d=0.3,fade=t=out:st=2.6:d=0.4[b];[a][b]concat=n=2:v=1:a=0[v]','-map','[v]','-an','-c:v','libx264','-preset','fast','-crf','21','-movflags','+faststart',str(a.output/'trafik_preview.mp4')],check=True)
if __name__=='__main__':main()
