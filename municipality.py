"""Official municipality events & local bulletins; low-frequency public page checks."""
import concurrent.futures, datetime as dt, hashlib, html, re, urllib.parse, urllib.error, unicodedata
from html.parser import HTMLParser
from zoneinfo import ZoneInfo
TZ=ZoneInfo('Europe/Istanbul')
BASE='https://www.basaksehir.bel.tr/'
TICKET='https://bilet.basaksehir.bel.tr/'
VENUE=TICKET+'mekan/bahcesehir-kultur-sanat-merkezi'
MONTHS={'ocak':1,'subat':2,'mart':3,'nisan':4,'mayis':5,'haziran':6,'temmuz':7,'agustos':8,'eylul':9,'ekim':10,'kasim':11,'aralik':12}
LOCAL=('bahcekent','bahcesehir','hosdere','esenkent')
def norm(t):
 t=unicodedata.normalize('NFKD',t.lower().replace('ı','i'))
 return ''.join(c for c in t if not unicodedata.combining(c))
def clean(t):return ' '.join(html.unescape(re.sub('<[^>]*>',' ',t)).split())
def uid(*args):return hashlib.sha256('|'.join(args).encode()).hexdigest()[:24]
class LinkParser(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.out=[];self.a=None
 def handle_starttag(self,tag,attrs):
  if tag=='a':
   d=dict(attrs);self.a=[d.get('href',''),d.get('class',''),[]]
 def handle_data(self,data):
  if self.a:self.a[2].append(data)
 def handle_endtag(self,tag):
  if tag=='a' and self.a:
   self.out.append((self.a[0],self.a[1],' '.join(' '.join(self.a[2]).split())));self.a=None
def links(data):
 p=LinkParser();p.feed(data.decode('utf-8','replace'));return p.out
def venue_links(data):
 return sorted({urllib.parse.urljoin(TICKET,x) for x,_,_ in links(data) if re.fullmatch(r'/etkinlik/\d+/[a-z0-9-]+',x)})
def announce_links(data):
 return list(dict.fromkeys(urllib.parse.urljoin(BASE,x) for x,c,t in links(data) if 'newsSliderBody' in c and x.startswith('/') and any(a in norm(t) for a in LOCAL)))[:6]
class DivCards(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.active=False;self.depth=0;self.buf=[];self.cards=[]
 def handle_starttag(self,tag,attrs):
  if tag=='div':
   if not self.active and 'event-card' in dict(attrs).get('class','').split():self.active=True;self.depth=1;self.buf=[]
   elif self.active:self.depth+=1
 def handle_data(self,d):
  if self.active:self.buf.append(d)
 def handle_endtag(self,tag):
  if tag=='div' and self.active:
   self.depth-=1
   if not self.depth:self.cards.append(' '.join(' '.join(self.buf).split()));self.active=False
def event_image_url(data):
 # Only the official event art explicitly designated on this event page.
 class ImageParser(HTMLParser):
  def __init__(self):super().__init__(convert_charrefs=True);self.url=''
  def handle_starttag(self,tag,attrs):
   a=dict(attrs)
   if tag=='meta' and a.get('property')=='og:image' and not self.url:self.url=a.get('content','')
 p=ImageParser();p.feed(data.decode('utf-8','replace'))
 u=urllib.parse.urljoin(TICKET,p.url)
 return u if re.fullmatch(r'https://bilet\.basaksehir\.bel\.tr/upload/etkinlik/[A-Za-z0-9_./-]+\.(?:jpg|jpeg|png)',u,re.I) and '..' not in u else ''
def events_from_detail(data,url,now):
 raw=data.decode('utf-8','replace');p=DivCards();p.feed(raw);out=[];today=now.astimezone(TZ).date()
 age_match=re.search(r'(\d+)\s+ve\s+üzeri\s+yaş',clean(raw),re.I);age=(age_match.group(1)+'+') if age_match else ''
 for s in p.cards:
  m=re.match(r'(\d{1,2})\s+([A-Za-zÇĞİÖŞÜçğıöşü]+)\s+(20\d{2})\s+(\d{2}:\d{2})\s+(.+?)\s+Mekan:\s*(.+?)\s+/',s,re.I)
  if not m:continue
  day,month,year,time,title,venue=m.groups()
  try:date=dt.date(int(year),MONTHS[norm(month)],int(day))
  except (KeyError,ValueError):continue
  if not(today<=date<=today+dt.timedelta(days=60)) or not any(a in norm(venue) for a in LOCAL):continue
  price=re.search(r'(\d[\d.,]*\s*₺\s*\x27den başlayan fiyatlarla|Ücretsiz)',s,re.I)
  price=price.group(1) if price else 'Bilet/ücret bilgisi resmî sayfada'
  if 'biletler tukendi' in norm(s) or 'tukendi' in norm(s):continue
  title=title.strip();when=date.isoformat()+' '+time
  note=f'Başakşehir Belediyesi resmî etkinlik sayfasında listeleniyor. {date.strftime("%d.%m.%Y")} {time} • {venue} • {price}.'+(f' Yaş: {age}.' if age else '')+' Bilet durumu değişebilir; yayımlamadan önce kontrol et.'
  out.append({'id':uid('municipal-event',url,when,price),'title':title,'image_url':event_image_url(data),'group':'belediye','kind':'municipal_event','publisher':'Başakşehir Belediyesi','link':url,'priority':83,'status':'RESMİ_ETKİNLİK_TASLAĞI','start':when,'venue':venue,'price':price,'age':age,'observed':now.isoformat(),'note':note})
 return out
def notice_from_detail(data,url,now):
 raw=data.decode('utf-8','replace');m=re.search(r'<div\s+class="date"[^>]*>\s*(\d{1,2}\.\d{1,2}\.\d{2,4})',raw,re.I)
 if not m:return None
 try:date=dt.datetime.strptime(m.group(1),'%d.%m.%y' if len(m.group(1).split('.')[-1])==2 else '%d.%m.%Y').date()
 except ValueError:return None
 today=now.astimezone(TZ).date()
 if not 0<=(today-date).days<=3:return None
 t=re.search(r'<h1[^>]*>(.*?)</h1>',raw,re.S|re.I)
 if not t:return None
 title=clean(t.group(1))
 if not title:return None
 note=f'Başakşehir Belediyesi sayfası {date.strftime("%d.%m.%Y")} tarihli. Ayrıntı ve güncellik için resmî bağlantıyı incele.'
 return {'id':uid('municipal-notice',url),'title':title,'group':'belediye','kind':'municipal_notice','publisher':'Başakşehir Belediyesi','link':url,'priority':74,'status':'RESMİ_DUYURU_TASLAĞI','observed':now.isoformat(),'note':note}
def ticket_root(get):
 # A second public index is only a fallback for temporary network/server failures.
 # Do not fall back if the server explicitly refuses access or rate limits us.
 try:return get(VENUE)
 except urllib.error.HTTPError as e:
  if e.code not in (500,502,503,504):raise
 except urllib.error.URLError as e:
  if not isinstance(e.reason,TimeoutError):raise
 except TimeoutError:pass
 return get(TICKET)
def collect(get,now):
 errors={};output=[]
 roots={}
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
  for key,job in [('belediye_takvim',pool.submit(ticket_root,get)),('belediye_duyuru',pool.submit(get,BASE))]:
   try:roots[key]=job.result()
   except Exception as e:errors[key]=type(e).__name__+': '+str(e)[:140]
 work=[]
 for k,raw in roots.items():
  if k=='belediye_takvim':
   work.extend((k,u) for u in venue_links(raw)[:8])
  else:work.extend((k,u) for u in announce_links(raw))
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
  jobs={pool.submit(get,url):(kind,url) for kind,url in work}
  for f in concurrent.futures.as_completed(jobs):
   kind,url=jobs[f]
   try:
    b=f.result()
    if kind=='belediye_takvim':output.extend(events_from_detail(b,url,now))
    else:
     a=notice_from_detail(b,url,now)
     if a:output.append(a)
   except Exception as e:errors[kind+'_detail']=type(e).__name__
 return output,[k for k in roots if k not in errors],errors
