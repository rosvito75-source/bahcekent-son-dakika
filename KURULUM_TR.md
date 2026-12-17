# Bahçekent Son Dakika — Otomatik Yayın Sistemi Kurulumu

Bu paket hiçbir ücretli otomasyon aracına (Make/Zapier/RSS.app) ihtiyaç duymadan günde **4 kez** otomatik haber, trafik, okul duyurusu ve etkinlik paylaşır:

- **08:00:** Gönderi (4:5) + Hikaye (9:16)
- **12:30:** Sesli Reels (MP4)
- **17:30:** Akşam Trafik Hikayesi (9:16)
- **20:30:** Gönderi (4:5) + Hikaye (9:16)

## Tek Seferlik 3 Adım

1. **Test edin (bilgisayarda):**
   ```bash
   pip install -r requirements.txt
   python bahcekent_oto.py --dry-run
   ```
   `cikti/` klasöründe `gonderi_4x5.jpg`, `hikaye_9x16.jpg`, `seslendirme.mp3`, `reels_9x16.mp4` ve `aciklama.txt` hazır oluşur.

2. **Anahtarları girin (`.env`):**
   `.env.example` dosyasını `.env` olarak kopyalayıp şu 3 zorunlu alanı doldurun:
   - `GEMINI_API_KEY` (Google AI Studio'dan ücretsiz)
   - `IG_USER_ID` ve `IG_ACCESS_TOKEN` (Meta Developer > Instagram Graph API)
   - `PUBLIC_MEDIA_BASE_URL` (Instagram'ın görsel/videoyu indireceği herkese açık klasör adresi)
   *(ElevenLabs alanı opsiyoneldir; boş kalırsa ücretsiz Türkçe `edge-tts` sesi otomatik kullanılır.)*

3. **Bilgisayarı kapatıp 7/24 çalıştırın (Ücretsiz GitHub Actions):**
   Bu klasörü kendi GitHub reponuza yükleyin ve **Settings > Secrets and variables > Actions** altına aynı anahtarları ekleyin. `.github/workflows/yayinla.yml` dosyası her gün belirtilen 4 saatte kendi kendine çalışır.
