#!/usr/bin/env python3
"""Draft-only news radar. Public sources, no AI/API keys and no publishing."""
import argparse, concurrent.futures, datetime as dt, email.utils, hashlib, html, json, math, re, unicodedata, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from pathlib import Path
from zoneinfo import ZoneInfo
TZ=ZoneInfo('Europe/Istanbul')
TR='https://trends.google.com/trending?geo=TR&hl=tr'
UYM='https://uym.ibb.gov.tr/'
UYM_FEED=UYM+'Json/DuyuruServis?top=0'
KGM='https://yol.kgm.gov.tr/kapaliyollar/'
HT='{https://trends.google.com/trending/rss}'
LOCALS=('bahcekent','hosdere','bahcesehir','esenkent','ispartakule','esenyurt','basaksehir','hadimkoy','nakkas','kayasehir','kaya sehir','kayabasi','sahintepe','guvercintepe','altinsehir','sazlidere','haramidere','mahmutbey','atakent')
NEARBY=('avcilar','beylikduzu','buyukcekmece','arnavutkoy','kucukcekmece','halkali')
SPORT=('futbol','basketbol','super lig','avrupa ligi','mac sonucu','transfer','gol atti','basaksehir fk','basaksehir futbol','sampiyonlar ligi','deplasman','ilk 11','ilk on bir','teknik direktor','rams basaksehir','bahcesehir koleji')
LOCAL_IMPACT=('trafik','trafig','kaza','yol','metro','marmaray','ulasim','deprem','yangin','kesinti','etkinlik','duyuru','belediye','sel','firtina','kar yagisi','okul','hastane','otopark','insaat','yikim','altyapi','su kesintisi','elektrik','kapan','asayis')
ROADS=('e-5','e5','d-100','d100','tem otoyol','tem baglanti','o-3','o-7','otoyol','tünel','tunel','kopru')
CLOSURE=('trafige kapali','trafige kapat','serit kapali','serit trafige kapali','ulasima kapali','yol kapali','yol kapat')
STOPS={'ve','ile','icin','bir','bu','da','de','son','dakika','haber','haberleri','istanbul','turkiye','oldu','aciklama','aciklandi','yapildi','yeni','gundem','gelen','gore','sonrasi','olan','uzere','olarak','saat','sonuc','nedeniyle'}
def norm(s):
 s=unicodedata.normalize('NFKD',s.lower().replace('ı','i'))
 return ''.join(c for c in s if not unicodedata.combining(c))
def local_relevance(s):
 n=norm(s)
 # The club/school name is not evidence that the story affects residents.
 if any(x in n for x in SPORT):return False
 if any(x in n for x in LOCALS):return True
 if any(x in n for x in NEARBY) and any(x in n for x in LOCAL_IMPACT+ROADS):return True
 # Major, city-wide weather/earthquake/service alerts can affect our readers.
 if 'istanbul' in n and any(x in n for x in ('deprem','sari kod','turuncu kod','okullar tatil','genelinde su kesintisi','genelinde elektrik kesintisi','istanbul genelinde')):return True
 return False
def terms(s): return set(re.findall(r'[a-z0-9]{3,}',norm(s)))-STOPS
def stamp():return dt.datetime.now(dt.timezone.utc)
def parse_time(s):
 try:return email.utils.parsedate_to_datetime(s).astimezone(dt.timezone.utc)
 except (ValueError,TypeError,AttributeError):return None
def utc(s): return s.isoformat() if s else None
def get(url,timeout=15):
 req=urllib.request.Request(url,headers={'User-Agent':'BahcekentNewsRadar/1.0 public-feed reader','Accept':'application/rss+xml,application/xml,application/json,text/html'})
 with urllib.request.urlopen(req,timeout=timeout) as r:
  data=r.read(4_000_001)
  if len(data)>4_000_000: raise ValueError('source too large')
  return data
def gn(q):return 'https://news.google.com/rss/search?'+urllib.parse.urlencode({'q':q,'hl':'tr','gl':'TR','ceid':'TR:tr'})
FEEDS={
 'yerel':gn('("Bahçekent" OR "Hoşdere" OR "Bahçeşehir" OR "Esenyurt" OR "Başakşehir") when:1d -basketbol -PAOK'),
 'istanbul':gn('İstanbul (kaza OR yangın OR ulaşım OR belediye OR deprem OR son dakika) when:1d'),
 'trafik':gn('İstanbul ("E-5" OR "D-100" OR "TEM Otoyolu" OR "Kuzey Marmara Otoyolu") (kapalı OR kaza OR yoğunluk OR çalışma) when:1d'),
 'turkiye':'https://www.trthaber.com/sondakika.rss',
 'belediye_rss':gn('site:basaksehir.bel.tr (Bahçekent OR Bahçeşehir OR Hoşdere OR etkinlik OR duyuru) when:2d'),
 'gzt':'https://www.gzt.com/rss',
 'gzt_video':'https://www.gzt.com/rss?ContentType=video',
 'esenyurt_rss':'https://esenyurthaberleri.com/rss/esenyurt-7',
 'aa':'https://www.aa.com.tr/tr/rss/default?cat=guncel',
 'ahaber':'https://www.ahaber.com.tr/rss/news.xml',
 'trend':'https://trends.google.com/trending/rss?geo=TR',
}
def trusted_image_url(url,group):
 hosts={'gzt':('img.piri.net',),'gzt_video':('img.piri.net',),'turkiye':('trthaberstatic.cdn.wp.trt.com.tr',),'esenyurt_rss':('esenyurthaberleri.com',),'aa':('cdnuploads.aa.com.tr',),'ahaber':('iahbr.tmgrup.com.tr',)}
 try:
  u=urllib.parse.urlparse(url)
  if group=='ahaber' and u.scheme=='https' and u.hostname=='iaahbr.tmgrup.com.tr':
   url=urllib.parse.parse_qs(u.query).get('u',[''])[0];u=urllib.parse.urlparse(url)
  port=u.port
 except ValueError:return ''
 if u.scheme!='https' or u.hostname not in hosts.get(group,()) or u.username or u.password or port or '..' in u.path:return ''
 if not re.search(r'\.(?:jpg|jpeg|png|webp)$',u.path,re.I) or any(x in norm(u.path) for x in ('logo','default','placeholder','no-image','noimage','no_image','temsil','arsiv','archive')):return ''
 return url
def short_description(raw,title):
 # One short complete sentence, never article body, boilerplate or invented details.
 clean=' '.join(html.unescape(re.sub(r'<[^>]*>',' ',raw or '')).split())
 if not clean:return ''
 parts=re.split(r'(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ])',clean)
 for line in parts:
  if 6<=len(line.split())<=20 and not overlap(title,line) and len(line)<=240:return line
 return ''
def ident(*s):return hashlib.sha256('|'.join(s).encode()).hexdigest()[:24]
def rss(data,group,now):
 out=[]
 for item in ET.fromstring(data).findall('.//item'):
  when=parse_time(item.findtext('pubDate')); title=html.unescape(item.findtext('title') or '').strip()
  source=item.findtext('source') or ('TRT Haber' if group=='turkiye' else 'GZT' if group.startswith('gzt') else 'Esenyurt Haberleri' if group=='esenyurt_rss' else 'Anadolu Ajansı' if group=='aa' else 'A Haber' if group=='ahaber' else '')
  link=item.findtext('link') or ''
  if not when or not title or not link.startswith('https://') or not (-10 <= (now-when).total_seconds()/60 <= 1440):continue
  if source and title.endswith(' - '+source):title=title[:-len(source)-3]
  if group=='yerel' and ('bahcesehir koleji' in norm(title) and not any(x in norm(title) for x in ('okul','mahalle','ilce','trafik'))):continue
  if not local_relevance(title):continue
  media=item.find('{http://search.yahoo.com/mrss/}content')
  enc=item.find('enclosure')
  img=item.findtext('imageUrl') or item.findtext('image') or (media.get('url','') if media is not None and media.get('medium')=='image' else '') or (enc.get('url','') if enc is not None and enc.get('type','').startswith('image/') else '')
  img=trusted_image_url(img,group)
  out.append({'title': title,'link':link,'publisher':source or 'Google News','published':utc(when),'group':group,'kind':'rss','image_url':img,'brief':short_description(item.findtext('description'),title)})

 return out
def trends(data,now):
 out=[]
 for i in ET.fromstring(data).findall('.//item'):
  title=i.findtext('title') or ''; when=parse_time(i.findtext('pubDate'))
  if not title or not when or not (-10 <= (now-when).total_seconds()/60 <= 1440):continue
  volume=i.findtext(HT+'approx_traffic') or ''
  try: count=int(re.sub(r'[^0-9]','',volume))
  except ValueError:count=0
  sources=[{'title':j.findtext(HT+'news_item_title') or '', 'link':j.findtext(HT+'news_item_url') or '', 'publisher':j.findtext(HT+'news_item_source') or ''} for j in i.findall(HT+'news_item')]
  out.append({'title':title,'published':utc(when),'count':count,'volume':volume,'sources':[j for j in sources if j['link'].startswith('https://')]})
 return out
def uym(data,now):
 """One-time snapshot or an explicitly authorized announcement feed. No implied live sensor data."""
 today=now.astimezone(TZ).date(); out=[]
 for a in json.loads(data):
  title=' '.join(str(a.get('Metin','')).split()); n=norm(title)
  try:entry=dt.datetime.strptime(a['GirisTarihi'],'%d.%m.%Y').date(); end=dt.datetime.strptime(a['BitisTarihi'],'%d.%m.%Y').date()
  except (ValueError,KeyError):continue
  if not title or entry>today or end<today:continue
  # Only a new or previous-day entry can be a breaking candidate; older still-active notices remain background.
  recent=(today-entry).days<=1
  dur=norm(str(a.get('Sure','')))
  if re.search(r'\b(?:[2-9]|\d{2,})\s+gun\b|\bay\b',dur):recent=False
  close=any(x in n for x in CLOSURE)
  full=close and any(x in n for x in ('tum serit','cift yonlu')) and not any(x in n for x in ('yan yoldan','karsi yonden'))
  priority=100 if close and recent and full else 85 if close and recent else 40
  out.append({'id':ident('uym',title),'title':title,'group':'trafik','kind':'uym','publisher':'İBB UYM','link':UYM,'observed':utc(now),'entry_date':entry.isoformat(),'end_date':end.isoformat(),'source_age':a.get('Sure',''),'recent':recent,'priority':priority,'closure':'tüm şeritler/çift yön (duyuru)' if full else 'kısıtlama (duyuru)' if close else 'diğer duyuru','status':'RESMİ_DUYURU_TASLAK','note':'İBB duyurusu; canlı hız oranı veya yeniden açılma teyidi değildir. Tarih/saat ve güzergâh editörce kontrol edilmeli.'})
 return out
def incident_signature(s):
 n=norm(s); places=[x for x in LOCALS if x in n]
 if places and ('yikim' in n or ('bina' in n and ('cok' in n or 'devril' in n or 'yikil' in n))):
  return places[0]+':bina-yikimi'
 return None
def overlap(a,b):
 sig=incident_signature(a)
 if sig and sig==incident_signature(b):return True
 aa,bb=terms(a),terms(b)
 return bool(min(len(aa),len(bb))>=3 and len(aa&bb)>=3 and len(aa&bb)/len(aa|bb)>=.42)
def rank(items,trend_items,now):
 clusters=[]
 for a in sorted(items,key=lambda a:a['published'],reverse=True):
  if not local_relevance(a['title']):continue
  found=next((c for c in clusters if a['link'] in [z['link'] for z in c] or overlap(a['title'],c[0]['title'])),None)
  if found is None:clusters.append([a])
  elif a['link'] not in [z['link'] for z in found]:found.append(a)
 out=[]
 for c in clusters:
  a=next((z for z in c if trusted_image_url(z.get('image_url',''),z.get('group',''))),c[0]); title=a['title']; n=norm(title); age=max(0,(now-dt.datetime.fromisoformat(a['published'])).total_seconds()/3600)
  sources={norm(x['publisher']) for x in c}
  local=any(x in n for x in LOCALS)
  road=any(x in n for x in ROADS)
  related=[t for t in trend_items if overlap(title,t['title']) or (len(terms(t['title']))>=2 and terms(t['title'])<=terms(title)) or any(overlap(title,s['title']) for s in t['sources'])]
  bonus=max([min(24,round(math.log10(max(10,t['count']))*5)) for t in related] or [0])
  
  if any(i in n for i in ('fragmani yayinlandi mi','mac ne zaman','mac saat kacta','hangi kanalda','burc yorumu')):continue
  score=round(max(0,30-age*3)+(32 if local else 10)+(20 if road and any(x in n for x in CLOSURE) else 0)+min(22,6*(len(sources)-1))+bonus)
  # A cluster has publication/corroboration signals only, not verified incident or social engagement.
  counts={m for z in c for m in re.findall(r'\b(\d+)\s+katli\b',norm(z['title']))}
  if len(counts)>1 and incident_signature(title):
   title='Esenyurt bina yıkımı: kaynaklarda kat sayısı çelişkisi; resmî açıklamayı kontrol et' if 'esenyurt' in n else 'Bina yıkımı: kaynaklar arasında sayı çelişkisi; resmî açıklama gerekli'
  out.append(dict(a,title=title,id=ident('news',incident_signature(a['title']) or norm(a['title'])),priority=score,sources=c[:5],trends=[{'query':t['title'],'estimated_searches':t['volume'],'source':TR} for t in related[:2]],kind='rss',status='TEYİT_BEKLİYOR',note='Kaynak başlıkları aday haberdir; doğrulama ve görsel hakkı kontrol edilmeden yayımlanmaz. Arama trendi, sosyal medya etkileşim ölçümü değildir.'))
 return sorted(out,key=lambda a:a['priority'],reverse=True)
def read_inputs(args,now):
 errors={};items=[];trend_items=[];alerts=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
  futures={pool.submit(get,v):k for k,v in FEEDS.items()}
  for f in concurrent.futures.as_completed(futures):
   k=futures[f]
   try:
    raw=f.result()
    if k=='trend':trend_items=trends(raw,now)
    else:items+=rss(raw,k,now)
   except Exception as e:errors[k]=str(type(e).__name__)+': '+str(e)[:220]
 if args.uym_snapshot or args.uym_authorized:
  try:alerts=uym(Path(args.uym_snapshot).read_bytes() if args.uym_snapshot else get(UYM_FEED),now)
  except Exception as e:errors['uym']=str(e)[:220]
 else:errors['uym']='Kesintisiz otomatik erişim izni teyit edilmedi; canlı veri varmış gibi davranılmaz.'
 return items,trend_items,alerts,errors
def save_json(path,data):
 path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2));tmp.replace(path)
def main():
 p=argparse.ArgumentParser()
 p.add_argument('--output',type=Path,default=Path('out'));p.add_argument('--state',type=Path,default=Path('state.json'))
 p.add_argument('--uym-snapshot',help='one-time official snapshot file, not live sensor data')
 p.add_argument('--uym-authorized',action='store_true',help='enable recurring announcement retrieval only after official authorization')
 p.add_argument('--defer-seen',action='store_true',help='mark only after successful private delivery')
 p.add_argument('--baseline',action='store_true',help='record initial seen IDs, no new alert from backlog')
 args=p.parse_args();now=stamp();items,tr,alerts,errors=read_inputs(args,now)
 ranked=rank(items,tr,now)
 old=json.loads(args.state.read_text()) if args.state.exists() else {}
 municipal=[];municipal_ok=[];last=old.get('__municipal_last_check_v2')
 if not last or now-dt.datetime.fromisoformat(last)>=dt.timedelta(minutes=50):
  try:
   from municipality import collect
   municipal,municipal_ok,municipal_errors=collect(lambda url:get(url,timeout=25),now);errors.update(municipal_errors)
   if municipal_ok:old['__municipal_last_check_v2']=utc(now)
  except Exception as e:errors['belediye']=str(e)[:180]
 # An alert without matching event imagery remains in the internal report, not Telegram.
 top=sorted([a for a in ranked if trusted_image_url(a.get('image_url',''),a.get('group',''))]+[a for a in municipal if a.get('image_url') and local_relevance(a.get('title','')+' '+a.get('venue',''))],key=lambda a:a['priority'],reverse=True)
 keep={k:v for k,v in old.items() if now-dt.datetime.fromisoformat(v)<dt.timedelta(days=14)}
 # First run baseline unless explicit local inspection; no external notification is implemented by default.
 candidates=[a for a in top if a['id'] not in keep and a['priority']>=40][:10]
 if not args.defer_seen:
  for a in candidates:keep[a['id']]=utc(now)
 if args.baseline:
  for a in top:keep[a['id']]=utc(now)
  candidates=[]
 save_json(args.state,keep)
 report={'status':'ONAY_BEKLİYOR','checked_at':utc(now),'feeds_ok':[k for k in FEEDS if k not in errors]+municipal_ok,'municipal_candidates':len(municipal),'source_errors':errors,'trend_count':len(tr),'source_items':len(items),'ranked_candidates':len(ranked),'photo_eligible_candidates':len(top),'recent_official_notices':sum(a['recent'] for a in alerts),'active_notices':alerts,'candidates':candidates,'no_publishing':True,'editorial_reference':{'gzt_web':'https://www.gzt.com/','gzt_instagram':'https://www.instagram.com/gzt/','gzt_x':'https://x.com/gztcom','social_metrics':'yetkili API olmadan ölçülmedi'},'note':'Kaynaklar gecikebilir; trafik yoğunluğu oranı, kamera ve sosyal medya ölçümleri bu sürümde doğrulanmış değil.'}
 save_json(args.output/'radar.json',report)
 print(json.dumps({k:report[k] for k in ('status','checked_at','feeds_ok','source_errors','trend_count','source_items','ranked_candidates','recent_official_notices')},ensure_ascii=False))
 for a in candidates:print(f"{a['priority']:3} | {a['status']} | {a['title'][:140]}")
if __name__=='__main__':main()
