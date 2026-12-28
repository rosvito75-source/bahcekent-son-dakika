# Bahçekent Son Dakika | 7/24 Haber Radarı (test sürümü)
**Durum: yerel canlı kaynak testi ve taslak üretimi tamamlandı; GitHub'a yüklenmedi, otomasyon henüz yayında değil.**
Instagram'a yayın yapan hiçbir fonksiyon yok. Kullanıcı onayı şarttır. Eski otomatik paylaşım workflow'u yeni sistem kullanılmadan önce yetkili kişi tarafından devre dışı bırakılmalıdır.

## İşleyiş
1. 10 dakikada bir önerilen tarama: Bahçekent/Hoşdere/Bahçeşehir/Başakşehir/Esenyurt; İstanbul; Türkiye gündemi; E-5/D-100/TEM/KMO/ana arterler.
2. Google News RSS, TRT Haber RSS, GZT resmi RSS ve GZT video RSS, Google Trends Türkiye. Başlıklar ve linkler alınır; telifli fotoğraf/video veya müzik otomatik indirilmez.
3. Tazelik, yerel önem, ana arterlerde kapanma, farklı kaynakların aynı haberi ele alması ve yaklaşık arama ilgisiyle aday önceliği. Trendler Instagram/X etkileşimi değildir; farklı haber sayfaları aynı ajans metnini kullanabilir. Kaynak başlıkları teyit edilmiş olay sayılmaz. Teyit bekleyen haberler taslak adaydır.
4. İBB UYM'nin herkese açık duyurusu tek seferlik anlık incelemede okunabildi. 7/24 sürekli trafik haritası/veri erişimi için İBB'den yetki ve resmi veri kaynağı doğrulanmalı. İBB UYM: https://uym.ibb.gov.tr/ ; KGM: https://yol.kgm.gov.tr/kapaliyollar/ (bülten kontrolünde 503 alındı); İBB trafik bilgilendirme: https://uym.ibb.gov.tr/hizmetler/trafik-bilgilendirme . Tarih ve şerit ayrımı yapılır. Eski aktif çalışma yeni kapanma olarak bildirilmez. Yoğunluk kapanma anlamına gelmez. Anlık uydu görüntüsü değildir.
5. 1080×1350 haber grafiği, 1080×1920 hikâye ve 11 saniyelik sessiz grafik video örneği. Yeşil-sarı Beyaz, GZT tarzı editoryal başlık ve kırmızı trafik uyarısı. Şematik görsel gerçek harita veya kamera değildir. Harita/gerçek çekim ve doğal spiker seslendirmesi sonraki aşamada; görüntü kullanım yetkisi ve güncellik kontrolü gerekir.
6. GZT örnekleri: https://www.gzt.com/ ve https://www.gzt.com/rss-listesi, https://www.instagram.com/gzt/, https://x.com/gztcom. Kısa başlık, neden/etki, görsel açıklama, gerçek görüntü ve güçlü kapanış örnek alınır; tasarım ve metin kopyalanmaz. Ölçülebilir platform etkileşimleri için yetkili API gerekir. X ücretli, Meta erişimi izinlere bağlıdır: https://docs.x.com/x-api/getting-started/pricing , https://developers.facebook.com/docs/insights/overview .
7. Tekrarlar için 14 günlük hash tabanlı kayıt; ilk çalışmada `--baseline` ile eski adayları kaydet. Kaynak hatası raporlanır, veri yokken “trafik açık” denmez. Kesin tekrar ayrımı ve güncelleme kontrolü editör incelemesi gerektirir.

## Yerel çalıştırma
Python 3.12+; temel tarama standart kütüphane ile ücretsiz. Görsel/video için Pillow ve FFmpeg gerekli.
```
python -m unittest discover -s . -p "test_*.py" -v
python radar.py --baseline
python radar.py
```
İBB UYM bir defalık, yetkili şekilde edinilen JSON snapshot varsa:
```
python radar.py --uym-snapshot /yerel/duyuru.json
python media.py out/radar.json
```
Sürekli İBB duyuruları için yalnız izin teyidi sonrası `--uym-authorized` seçeneği. Erişim yoksa bu seçeneği kullanma. Sensör yüzdesi, hız ve harita bu sürümde entegre değildir. Görsel motoru yerel Oswald/Roboto fontlarını, yoksa DejaVuSans fontunu kullanır. HEAD_FONT, BOLD_FONT ve BODY_FONT ile gerekirse font yolları ayarlanır.

## Yayına alma ön koşulları
- GitHub yetkili erişimi; eski otomatik yayın işini kapatma, değişiklikleri test etme.
- Özel onay kanalı (ör. kişisel Telegram botu veya e-posta) seçimi ve izinli ayarları; şu anda gönderim entegrasyonu yok. Şifre/token sohbette paylaşılmamalı. Repo herkese açık olduğu için taslak dosyaları veya özel bilgileri artifact olarak yükleme.
- İlk manuel test başarılı olduktan sonra önerilen cron etkinleştirme: 10 dakikada bir. GitHub public standard runner ücretsiz, gecikme/düşme olabilir; 7/24 kesin garanti yok. Alternatif: ücretsiz yazılımla kendi açık kalan sunucunda çalıştırma.
- İBB canlı erişim ve gerçek görüntü izinleri. Kullanıcı onayı olmadan Instagram yayını yok.

## Telegram bağlantısı (özel, Instagram'a gönderim yok)
1. Telegram'da [@BotFather](https://t.me/BotFather) üzerinden `/newbot` ile kendi botunu aç. İsim: Bahçekent Haber Radarı. Benzersiz bot kullanıcı adı sonu `bot` ile biter.
2. GitHub'da repo Settings → Secrets and variables → Actions → New repository secret. BotFather token'ını **TELEGRAM_BOT_TOKEN** olarak buraya kaydet; hiçbir sohbete, dosyaya, koda veya loga yazma.
3. **TELEGRAM_PAIR_CODE** için rastgele en az 12 harf/rakamdan oluşan gizli eşleştirme kodu üret ve repository secret olarak kaydet. Telegram'da yalnız kendi botunla özel sohbet aç, `/start` sonra `/pair KODUN` gönder. Bu kodu da kimseyle paylaşma.
4. Actions → Bahcekent Haber Radari → Run workflow → `pair`. Bot kesin eşleşmeyi özel sohbette yanıtlar; yanıt içindeki ID'yi **TELEGRAM_CHAT_ID** repository secret olarak kaydet. Eşleştirme tamamlanınca TELEGRAM_PAIR_CODE secret'ını sil.
5. `test` modunda özel test mesajını telefonunda kontrol et. `baseline` ile geçmişi başlat; ardından `scan` ile sadece yeni adayları dene. Onaydan sonra cron açılır.
6. Telegram sadece doğrulanan kişisel sohbet tipine gönderir; grup/kanala gönderim engellenir. Kaynakları teyit bekleyen genel haberler metin adayı, taze resmi tam kapanmalar görsel+video albümü olarak gelir. İBB otomatik duyuru erişimi resmi izin alınana dek kapalıdır. Kısmi kapanmalar metinle iletilir. Kullanıcı onayı yayın izni değildir; Instagram entegrasyonu yoktur.

**Güvenlik:** Bu sürümde Telegram API entegrasyonu sahte (mock) yanıtlarla 10 birim testinde doğrulandı; gerçek Telegram hesabına henüz bağlanılmadı, test mesajı gönderilmedi. Önceki notlarda belirtilen bildirim entegrasyonu yok durumu artık kod düzeyinde giderildi, canlı kurulum hâlâ bekliyor. Gönderim belirsizse otomatik tekrar engellenir; özel sohbetten kontrol edilir. GitHub cache sadece haber kimliği hash'leri ve tarihleri taşır, özel gönderiler veya alıcı ID içermez.
