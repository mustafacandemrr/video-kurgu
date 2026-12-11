#!/usr/bin/env python3
"""Bölüm klasöründeki bolum.json'dan metadata.md ve tiktok_plan.md üretir.

Kullanım:  python3 metadata_yaz.py bolumler/2026-12-12-yedek
bolum.json alanları: ad, tarih ("2026-12-12"), H (3 hook; H[0] boşsa hikaye.txt'nin ilk paragrafı), sec,
akis [[zaman, açıklama], …], vurgu [..], bas1 (TikTok başlığı, büyük harf), ytbas, ozet, tag, kisa, arka [3 tema].
2. bölüm dakikası bolum2.txt'den (uret.py youtube yazar) okunur.
"""
import json
import os
import re
import sys

AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
EK = ("🛑 hikâyenin 2. bölümü profilimdeki bağlantıda veya youtube'da “redditgunluguplus” kanalını aratarak "
      "bulabilirsiniz. 🛑 #redditturkiye")


def kucuk(t):
    return t.replace("I", "ı").replace("İ", "i").lower()


def main(klasor):
    d = json.load(open(os.path.join(klasor, "bolum.json"), encoding="utf-8"))
    y, a, g = map(int, d["tarih"].split("-"))
    gun_ay = f"{g} {AYLAR[a - 1]}"
    hikaye = open(os.path.join(klasor, "hikaye.txt"), encoding="utf-8").read().strip()
    H = list(d["H"])
    if not H[0]:
        H[0] = hikaye.split("\n\n")[0]
    dk = "??:??"
    b2 = os.path.join(klasor, "bolum2.txt")
    if os.path.exists(b2):
        m = re.search(r"^(\d\d:\d\d) TikTok", open(b2, encoding="utf-8").read(), re.M)
        if m:
            dk = m.group(1)
    baslik = kucuk(d["bas1"]) + " " + EK
    arka = d.get("arka", ["karışık", "pasta + el sanatı", "renkli hızlı kesim (slime, pasta, sabun, el sanatı, yemek)"])

    md = f"""# Hikaye: {d['ad'].split(': ')[-1]} — YAYIN {gun_ay.upper()}

## YouTube ({gun_ay} 08:00, bir önceki akşam zamanla)
**Başlık:**
{d['ytbas']}

**Açıklama:**
{d['ozet']}

00:00 Hikaye başlıyor
{dk} 2. bölüm

Sence doğru olanı mı yaptım? Yorumlara yaz.

Hikayeyi beğendiysen abone olmayı ve zil butonuna basmayı unutma, kanalımız yeni ve her abonelik bize çok büyük destek!

#reddit #reddithikayeleri #redditgunlugu

**Etiketler:**
{d['tag']}

**Kapak:** kapak.jpg (özel küçük resim = videonun ilk karesi: arka plan üstünde başlık kartı)

## TikTok 1 (tiktok-gonder.mp4) — 08:15 (ilk) — arka plan: {arka[0]}
{baslik}

## TikTok 2 (tiktok2-gonder.mp4) — 08:16 (hemen ardından) — arka plan: {arka[1]}
{baslik}

## TikTok 3 (tiktok3-gonder.mp4) — 08:17 (hemen ardından) — arka plan: {arka[2]}
{baslik}

## TikTok sabitlenmiş yorum (üçüne de)
2. bölüm youtube'da: redditgunluguplus kanalında "{kucuk(d['kisa'])}" videosu, dakika {dk} 👆

## Yüklerken
- TikTok profil bağlantısını bu YouTube videosuna çevir.
- "Yapay zekâ ile oluşturulan içerik" seçeneğini aç.
- 48 saat sonra üç TikTok'un metriklerini TIKTOK_TEST.md'ye yaz (fark sadece arka plan).
"""
    open(os.path.join(klasor, "metadata.md"), "w", encoding="utf-8").write(md)

    tt = open(os.path.join(klasor, "tiktok.txt"), encoding="utf-8").read().strip().replace("*", "")
    akis = "\n".join(f"- {z} — {t}" for z, t in d["akis"])
    plan = f"""# TikTok planı — {d['ad'].split(': ')[-1]} ({d['tarih']})

**Bu hikayenin testi:** ARKA PLAN testi (üç TikTok'ta da H1, aynı metin/tempo/altyazı; TikTok 1 = {arka[0]}, TikTok 2 = {arka[1]}, TikTok 3 = {arka[2]})

## 1. Üç hook

**H1:** {H[0]}

**H2:** {H[1]}

**H3:** {H[2]}

## 2. En güçlü hook ve gerekçe

{d['sec']} Üç TikTok'ta da H1 kullanıldı (aynı video, farklı arka plan).

*(Hipotez; TikTok verisiyle doğrulanacak.)*

## 3. TikTok anlatım metni (~4 dk)

**Akış:**

{akis}

**Metin (üç TikTok'ta aynı):**

{tt}

## 4. Arka plan

TikTok 1: {arka[0]} · TikTok 2: {arka[1]} · TikTok 3: {arka[2]}. Her sahne tek kategoriden 30-60 sn.

## 5. Altyazı vurguları

Videoda sarı: {', '.join(d['vurgu'])}.

## 6. TikTok başlığı ve açıklaması (üçünde aynı)

{baslik}

## 7. Ses

Hikâye kadın anlatıcı (tr-TR-EmelNeural); kapanış ve yorum ricası erkek sunucu sesi (tr-TR-AhmetNeural).
"""
    open(os.path.join(klasor, "tiktok_plan.md"), "w", encoding="utf-8").write(plan)
    print("yazıldı:", os.path.join(klasor, "metadata.md"), "+ tiktok_plan.md", "| 2. bölüm", dk)


if __name__ == "__main__":
    main(sys.argv[1])
