#!/usr/bin/env python3
"""
Bahçekent Son Dakika — Tam Otomatik Instagram Haber, Trafik & Reels Sistemi

Özellikler:
- Google News RSS üzerinden Bahçekent, Bahçeşehir, Başakşehir, okul duyuruları
  ve İstanbul trafik haberlerini otomatik çeker (ücretsiz, RSS.app gerekmez).
- Daha önce paylaşılan haberleri seen_articles.json içinde saklar, tekrar paylaşmaz.
- Gemini API ile vurucu başlık, sesli Reels spiker metni ve Instagram açıklaması üretir.
- edge-tts (ücretsiz Türkçe ses) veya ElevenLabs API ile seslendirme yapar.
- Marka renkleriyle (#0F172A, #DC2626, #F59E0B) 4:5 gönderi, 9:16 hikaye ve
  sesli MP4 Reels üretir.
- Instagram Graph API ile Gönderi / Hikaye / Reels olarak otomatik yayınlar.

Kullanım:
  python bahcekent_oto.py --dry-run          # Yayınlamadan yerel çıktı üretir
  python bahcekent_oto.py --mode post        # 4:5 Gönderi + 9:16 Hikaye yayınlar
  python bahcekent_oto.py --mode reels       # Sesli 9:16 Reels yayınlar
  python bahcekent_oto.py --mode story       # Sadece Hikaye yayınlar
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import re
import subprocess
import sys
import textwrap
import time
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests
from PIL import Image, ImageDraw, ImageFont

# ---------- AYARLAR ----------
BRAND_NAVY = (15, 23, 42)       # #0F172A
BRAND_RED = (220, 38, 38)       # #DC2626
BRAND_AMBER = (245, 158, 11)    # #F59E0B
BRAND_WHITE = (248, 250, 252)   # #F8FAFC
BRAND_CARD = (30, 41, 59)       # #1E293B

BASE_DIR = Path(__file__).resolve().parent
STATE_FILE = BASE_DIR / "seen_articles.json"
OUT_DIR = BASE_DIR / "cikti"

RSS_QUERIES = [
    ("TRAFİK", "İstanbul trafik son dakika OR kaza"),
    ("SEMT", "Bahçekent OR Bahçeşehir haber"),
    ("BELEDİYE", "Başakşehir Belediyesi duyuru OR etkinlik"),
    ("OKUL", "Başakşehir okul tatil OR eğitim duyuru"),
]


def load_env_file(path: Path) -> None:
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def load_seen() -> set[str]:
    if not STATE_FILE.exists():
        return set()
    try:
        data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        return set(data.get("seen", []))
    except Exception:
        return set()


def save_seen(seen: set[str]) -> None:
    STATE_FILE.write_text(
        json.dumps({"seen": sorted(seen)[-500:]}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def google_news_rss_url(query: str) -> str:
    encoded = urllib.parse.quote(query)
    return f"https://news.google.com/rss/search?q={encoded}&hl=tr&gl=TR&ceid=TR:tr"


def strip_html(text: str) -> str:
    clean = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", clean).strip()


def fetch_latest_article(seen: set[str]) -> dict[str, str] | None:
    headers = {"User-Agent": "Mozilla/5.0 (compatible; BahcekentSonDakikaBot/1.0)"}
    for category, query in RSS_QUERIES:
        url = google_news_rss_url(query)
        try:
            resp = requests.get(url, headers=headers, timeout=15)
            resp.raise_for_status()
            root = ET.fromstring(resp.content)
        except Exception as exc:
            print(f"[RSS UYARI] {category} çekilemedi: {exc}")
            continue

        for item in root.findall(".//item")[:5]:
            title = strip_html(item.findtext("title", ""))
            link = (item.findtext("link", "") or "").strip()
            pub_date = (item.findtext("pubDate", "") or "").strip()
            desc = strip_html(item.findtext("description", ""))
            if not title:
                continue
            uid = hashlib.sha256(f"{title}|{link}".encode("utf-8")).hexdigest()[:16]
            if uid in seen:
                continue
            return {
                "id": uid,
                "category": category,
                "title": title,
                "description": desc,
                "link": link,
                "pub_date": pub_date,
            }
    return None


def generate_copy_with_gemini(article: dict[str, str]) -> dict[str, str]:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    fallback = {
        "headline": " ".join(article["title"].split()[:7]).upper(),
        "voice_script": (
            f"Bahçekent Son Dakika'dan {article['category'].lower()} gelişmesi. "
            f"{article['title']}. Detaylar açıklamamızda."
        ),
        "caption": (
            f"{article['title']}\n\n"
            f"Gelişmeler için @bahcekentsondakika hesabını takip edin.\n"
            "#Bahçekent #Bahçeşehir #Başakşehir #İstanbulTrafik #SonDakika"
        ),
    }
    if not api_key:
        print("[BİLGİ] GEMINI_API_KEY bulunamadı, varsayılan metin kullanılıyor.")
        return fallback

    prompt = (
        "Sen 'Bahçekent Son Dakika' Instagram haber sayfasının editörüsün. "
        "Aşağıdaki haberi sadece geçerli JSON olarak dönüştür. Başka hiçbir metin yazma.\n"
        'Şema: {"headline": "...", "voice_script": "...", "caption": "..."}\n'
        "Kurallar:\n"
        "- headline: Görsel üstü için maksimum 6 kelimelik, tamamı BÜYÜK HARF vurucu Türkçe başlık.\n"
        "- voice_script: Sesli Reels için 15-20 saniyelik, akıcı, haber spikeri dilinde Türkçe metin. Emoji kullanma.\n"
        "- caption: 2 kısa bilgilendirici cümle + sonuna şu etiketler: #Bahçekent #Bahçeşehir #Başakşehir #İstanbulTrafik #SonDakika\n\n"
        f"Kategori: {article['category']}\n"
        f"Başlık: {article['title']}\n"
        f"Özet: {article['description']}\n"
    )
    endpoint = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-2.5-flash:generateContent?key={api_key}"
    )
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json"},
    }
    try:
        r = requests.post(endpoint, json=payload, timeout=25)
        r.raise_for_status()
        text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
        parsed = json.loads(text)
        return {
            "headline": str(parsed.get("headline", fallback["headline"])).strip(),
            "voice_script": str(parsed.get("voice_script", fallback["voice_script"])).strip(),
            "caption": str(parsed.get("caption", fallback["caption"])).strip(),
        }
    except Exception as exc:
        print(f"[AI UYARI] Gemini API hatası ({exc}), varsayılan metin kullanılıyor.")
        return fallback


def pick_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/Library/Fonts/Arial Bold.ttf",
        "C:\\Windows\\Fonts\\arialbd.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size=size)
    return ImageFont.load_default()


def render_brand_card(
    headline: str,
    category: str,
    out_path: Path,
    size: tuple[int, int],
) -> Path:
    w, h = size
    img = Image.new("RGB", (w, h), BRAND_NAVY)
    draw = ImageDraw.Draw(img)

    # Üst kırmızı şerit
    bar_h = int(h * 0.11)
    draw.rectangle([(0, 0), (w, bar_h)], fill=BRAND_RED)
    brand_font = pick_font(int(w * 0.056), bold=True)
    draw.text((int(w * 0.06), int(bar_h * 0.28)), "BAHÇEKENT SON DAKİKA", font=brand_font, fill=BRAND_WHITE)

    # Kategori etiketi (amber)
    badge_font = pick_font(int(w * 0.036), bold=True)
    badge_y = bar_h + int(h * 0.045)
    badge_w = int(w * 0.30)
    badge_h = int(h * 0.048)
    draw.rounded_rectangle([(int(w * 0.06), badge_y), (int(w * 0.06) + badge_w, badge_y + badge_h)], radius=14, fill=BRAND_AMBER)
    draw.text((int(w * 0.095), badge_y + int(badge_h * 0.20)), category, font=badge_font, fill=BRAND_NAVY)

    # Tarih/Saat
    now_str = datetime.now(timezone.utc).astimezone().strftime("%d.%m.%Y  %H:%M")
    meta_font = pick_font(int(w * 0.032), bold=False)
    draw.text((int(w * 0.65), badge_y + int(badge_h * 0.24)), now_str, font=meta_font, fill=BRAND_WHITE)

    # Orta haber kartı
    card_top = badge_y + badge_h + int(h * 0.04)
    card_bottom = int(h * 0.80)
    draw.rounded_rectangle(
        [(int(w * 0.06), card_top), (w - int(w * 0.06), card_bottom)],
        radius=28,
        fill=BRAND_CARD,
        outline=BRAND_AMBER,
        width=4,
    )

    head_font = pick_font(int(w * 0.072), bold=True)
    wrapped = textwrap.wrap(headline, width=18)
    line_step = int(w * 0.095)
    total_text_h = len(wrapped) * line_step
    y_cursor = card_top + (card_bottom - card_top - total_text_h) // 2
    for line in wrapped[:6]:
        bbox = draw.textbbox((0, 0), line, font=head_font)
        tw = bbox[2] - bbox[0]
        draw.text(((w - tw) // 2, y_cursor), line, font=head_font, fill=BRAND_WHITE)
        y_cursor += line_step

    # Alt sarı vurgu çizgisi ve hesap adı
    footer_y = int(h * 0.85)
    draw.rectangle([(int(w * 0.06), footer_y), (w - int(w * 0.06), footer_y + 6)], fill=BRAND_AMBER)
    foot_font = pick_font(int(w * 0.038), bold=True)
    draw.text((int(w * 0.06), footer_y + 24), "@bahcekentsondakika", font=foot_font, fill=BRAND_AMBER)

    img.save(out_path, quality=95)
    return out_path


def synthesize_voice(script: str, audio_path: Path) -> bool:
    eleven_key = os.getenv("ELEVENLABS_API_KEY", "").strip()
    eleven_voice = os.getenv("ELEVENLABS_VOICE_ID", "").strip()

    if eleven_key and eleven_voice:
        try:
            r = requests.post(
                f"https://api.elevenlabs.io/v1/text-to-speech/{eleven_voice}",
                headers={
                    "xi-api-key": eleven_key,
                    "Content-Type": "application/json",
                },
                json={
                    "text": script,
                    "model_id": "eleven_multilingual_v2",
                    "voice_settings": {"stability": 0.55, "similarity_boost": 0.75},
                },
                timeout=45,
            )
            r.raise_for_status()
            audio_path.write_bytes(r.content)
            return True
        except Exception as exc:
            print(f"[SES UYARI] ElevenLabs hatası ({exc}), edge-tts deneniyor.")

    try:
        import edge_tts  # type: ignore

        async def _run() -> None:
            communicate = edge_tts.Communicate(script, voice="tr-TR-AhmetNeural", rate="+5%")
            await communicate.save(str(audio_path))

        asyncio.run(_run())
        return audio_path.exists()
    except Exception as exc:
        print(f"[SES UYARI] Ses üretilemedi ({exc}).")
        return False


def build_reels_mp4(image_path: Path, audio_path: Path, out_mp4: Path) -> bool:
    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-i", str(image_path),
        "-i", str(audio_path),
        "-c:v", "libx264", "-tune", "stillimage", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest",
        str(out_mp4),
    ]
    try:
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return out_mp4.exists()
    except Exception as exc:
        print(f"[VİDEO UYARI] ffmpeg ile MP4 oluşturulamadı: {exc}")
        return False


def ig_publish_image(image_url: str, caption: str, is_story: bool = False) -> None:
    ig_user_id = os.environ["IG_USER_ID"]
    token = os.environ["IG_ACCESS_TOKEN"]
    api_base = f"https://graph.facebook.com/v21.0/{ig_user_id}"

    payload: dict[str, Any] = {"image_url": image_url, "access_token": token}
    if is_story:
        payload["media_type"] = "STORIES"
    else:
        payload["caption"] = caption

    c = requests.post(f"{api_base}/media", data=payload, timeout=30)
    c.raise_for_status()
    creation_id = c.json()["id"]

    p = requests.post(
        f"{api_base}/media_publish",
        data={"creation_id": creation_id, "access_token": token},
        timeout=30,
    )
    p.raise_for_status()
    print(f"[YAYINLANDI] {'Hikaye' if is_story else 'Gönderi'} ID: {p.json().get('id')}")


def ig_publish_reels(video_url: str, caption: str) -> None:
    ig_user_id = os.environ["IG_USER_ID"]
    token = os.environ["IG_ACCESS_TOKEN"]
    api_base = f"https://graph.facebook.com/v21.0/{ig_user_id}"

    c = requests.post(
        f"{api_base}/media",
        data={
            "media_type": "REELS",
            "video_url": video_url,
            "caption": caption,
            "share_to_feed": "true",
            "access_token": token,
        },
        timeout=30,
    )
    c.raise_for_status()
    creation_id = c.json()["id"]

    for _ in range(18):
        s = requests.get(
            f"https://graph.facebook.com/v21.0/{creation_id}",
            params={"fields": "status_code", "access_token": token},
            timeout=20,
        )
        s.raise_for_status()
        status = s.json().get("status_code")
        if status == "FINISHED":
            break
        if status == "ERROR":
            raise RuntimeError("Instagram Reels işleme hatası verdi.")
        time.sleep(5)

    p = requests.post(
        f"{api_base}/media_publish",
        data={"creation_id": creation_id, "access_token": token},
        timeout=30,
    )
    p.raise_for_status()
    print(f"[YAYINLANDI] Reels ID: {p.json().get('id')}")


def main() -> int:
    load_env_file(BASE_DIR / ".env")
    parser = argparse.ArgumentParser(description="Bahçekent Son Dakika Otomasyon Botu")
    parser.add_argument("--mode", choices=["post", "story", "reels"], default="post")
    parser.add_argument("--dry-run", action="store_true", help="Yayınlamadan sadece dosya üretir")
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    seen = load_seen()
    article = fetch_latest_article(seen)
    if not article:
        print("[BİLGİ] Paylaşılacak yeni haber bulunamadı.")
        return 0

    print(f"[HABER] [{article['category']}] {article['title']}")
    copy = generate_copy_with_gemini(article)

    post_img = render_brand_card(copy["headline"], article["category"], OUT_DIR / "gonderi_4x5.jpg", (1080, 1350))
    story_img = render_brand_card(copy["headline"], article["category"], OUT_DIR / "hikaye_9x16.jpg", (1080, 1920))
    (OUT_DIR / "aciklama.txt").write_text(copy["caption"], encoding="utf-8")

    reels_mp4 = OUT_DIR / "reels_9x16.mp4"
    audio_mp3 = OUT_DIR / "seslendirme.mp3"
    if args.mode == "reels" or args.dry_run:
        if synthesize_voice(copy["voice_script"], audio_mp3):
            build_reels_mp4(story_img, audio_mp3, reels_mp4)

    if args.dry_run:
        print("[DRY-RUN TAMAMLANDI] Dosyalar 'cikti/' klasörüne kaydedildi.")
        print(f"Başlık: {copy['headline']}")
        print(f"Ses Metni: {copy['voice_script']}")
        return 0

    public_base = os.getenv("PUBLIC_MEDIA_BASE_URL", "").rstrip("/")
    if not (os.getenv("IG_USER_ID") and os.getenv("IG_ACCESS_TOKEN") and public_base):
        print("[HATA] Otomatik yayın için IG_USER_ID, IG_ACCESS_TOKEN ve PUBLIC_MEDIA_BASE_URL gerekli.")
        return 1

    if args.mode == "post":
        ig_publish_image(f"{public_base}/gonderi_4x5.jpg", copy["caption"], is_story=False)
        ig_publish_image(f"{public_base}/hikaye_9x16.jpg", "", is_story=True)
    elif args.mode == "story":
        ig_publish_image(f"{public_base}/hikaye_9x16.jpg", "", is_story=True)
    elif args.mode == "reels":
        if not reels_mp4.exists():
            print("[HATA] Reels videosu üretilemediği için yayın iptal edildi.")
            return 1
        ig_publish_reels(f"{public_base}/reels_9x16.mp4", copy["caption"])

    seen.add(article["id"])
    save_seen(seen)
    return 0


if __name__ == "__main__":
    sys.exit(main())
