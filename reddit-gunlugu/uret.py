#!/usr/bin/env python3
"""Reddit Günlüğü video üretim hattı (Python + FFmpeg).

Girdiler (çalışma klasöründe):
    hikaye.txt     uzun Reddit hikayesi (YouTube için)
    tiktok.txt     kısaltılmış + hook'lu metin (TikTok için, onaylı)
    logo.png       yuvarlak kanal logosu (şeffaf arka plan)
    minecraft.png  YouTube arka planı

Komutlar:
    python3 uret.py youtube            -> youtube.mp4  (1920x1080, hikayenin tamamı)
    python3 uret.py tiktok             -> tiktok.mp4   (1080x1920)
    python3 uret.py test               -> test-youtube.mp4 + test-tiktok.mp4 (30 sn)
    python3 uret.py klipler            -> Pexels'ten dikey klipleri indirir
    python3 uret.py teslim             -> youtube-gonder.mp4 / tiktok-gonder.mp4 (<380 MiB)

logo.png ve minecraft.png bölüm klasöründe yoksa girdi/ klasöründekiler kullanılır.

Seçenekler: --klasor DIR (girdi/çıktı klasörü), --sure SN (sadece ilk N saniye)

Pexels anahtarı PEXELS_API_KEY ortam değişkeninden okunur (isteğe bağlı).
Sıra: Pexels -> klipler/ klasöründeki hazır dikey videolar -> Mixkit'in
ücretsiz dikey slime klipleri (anahtar gerekmez). Kırpma yapılmaz;
sadece doğal 9:16 dikey (en az 1080x1920) klipler kullanılır.
"""
import argparse
import time
import asyncio
import glob
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request

BURA = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(BURA, "fonts")
FONT = "Montserrat ExtraBold"
SES = "tr-TR-EmelNeural"          # 8 Aralık (kullanıcı): hikâyeyi kadın anlatıcı okur (Sultan'da tutuyor)
SES_SUNUCU = "tr-TR-AhmetNeural"  # giriş/kapanış hep aynı erkek ses: "Merhaba, ben Mustafa…"
SUNUCU = "@@"                     # paragraf bu işaretle başlıyorsa SES_SUNUCU ile okunur
YT_MERHABA = "Merhaba, ben Mustafa."
SON_RICA = "Düşüncelerinizi yorumlara yazmayı unutmayın."
HIZ = "+0%"           # YouTube (9 Aralık: kadın ses daha hızlı; +5%te 3205 kelime = 29:49 çıktı)
HIZ_TIKTOK = "+20%"   # TikTok: rakip (@emirreddit) ~5,5 hece/sn konuşuyor
BOSLUK_TIKTOK = 0.10  # TikTok: kelimeler arası en uzun sessizlik (sn); rakipte 0,25 sn üstü duraklama yok
KIRMIZI = "&H002A1AFF&"          # #FF1A2A, rakip altyazı rengi (BGR)
TURKUAZ = "&H00F5E03E&"          # #3EE0F5, ASS renk sırası BGR
# TikTok kapanışı (rakip @emirreddit de izleyiciye paylaş butonuna bastırıyor: paylaşım TikTok'ta en güçlü sinyallerden)
KAPANIS = ("Hikâyenin devamı ve tamamı YouTube'da, Reddit Günlüğü Plus kanalında. "
           "Devamı için profilime göz atabilirsin. "
           "Beğendiysen sağdaki paylaş butonuyla bu hikâyeyi bir arkadaşına gönder.")
SARI = "&H0000D4FF&"            # #FFD400 vurgu rengi (BGR)
# TikTok test ayarları (21 Kasım 2026, kullanıcı: "Reddit hikâye kanalı – TikTok içerik optimizasyonu").
# Her TikTok'un yanında isteğe bağlı <ad>.json: {"altyazi": "tek"|"grup", "tempo": "hizli"|"dogal",
# "arka": "karisik" ya da kategori listesi}. Bir testte tek değişken değiştirilir; yoksa kontrol (varsayılan) ayarı.
VARSAYILAN_AYAR = {"altyazi": "tek", "tempo": "hizli", "arka": "karisik"}
TEMPO = {"hizli": ("+20%", 0.10), "dogal": ("+12%", 0.40)}   # (edge-tts hızı, en uzun duraklama sn)
# YouTube: kanal yeni, abone hatırlatmaları (sesli + ekranda abone ol animasyonu)
YT_GIRIS = ("Başlamadan önce küçük bir rica. Kanalımız daha çok yeni. Bu hikayeyi beğendiyseniz abone olmayı "
            "ve zil butonuna basmayı unutmayın. Şimdi hikayeye geçelim.")
YT_KAPANIS = ("Hikayeyi sonuna kadar dinlediğiniz için teşekkürler. Kanalımız daha çok yeni ve her abonelik bize "
              "çok büyük destek oluyor. Abone olmayı ve videoyu beğenmeyi unutmayın. "
              "Bir sonraki hikayede görüşmek üzere. " + SON_RICA)
ABONE_ARALIK = 300   # sn: ekranda abone ol animasyonu sıklığı
PEXELS_ARAMALAR = ["satisfying slime", "soap cutting", "kinetic sand"]
FPS = 30


def calistir(komut):
    subprocess.run(komut, check=True)


def sure_olc(yol):
    return float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", yol]).decode())


# ---------------------------------------------------------------- SES ----
def parcala(metin, sinir=1500):
    """Uzun metni paragraf sınırlarından ~1500 karakterlik parçalara böler: [(metin, ses), …].
    SUNUCU (@@) ile başlayan paragraflar erkek sunucu sesiyle, diğerleri anlatıcı sesiyle okunur."""
    parcalar, simdiki, ses = [], "", SES
    for p in [x.strip() for x in metin.split("\n") if x.strip()]:
        pses = SES_SUNUCU if p.startswith(SUNUCU) else SES
        p = p[len(SUNUCU):].strip() if p.startswith(SUNUCU) else p
        if simdiki and (len(simdiki) + len(p) > sinir or pses != ses):
            parcalar.append((simdiki, ses))
            simdiki = ""
        ses = pses
        simdiki = (simdiki + "\n" + p).strip()
    if simdiki:
        parcalar.append((simdiki, ses))
    return parcalar


async def _tts_parca(metin, mp3, hiz=HIZ, ses=SES):
    import edge_tts
    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    com = edge_tts.Communicate(metin, ses, rate=hiz, boundary="WordBoundary", proxy=proxy)
    kelimeler = []
    with open(mp3, "wb") as f:
        async for c in com.stream():
            if c["type"] == "audio":
                f.write(c["data"])
            elif c["type"] == "WordBoundary":
                b = c["offset"] / 1e7
                kelimeler.append([b, b + c["duration"] / 1e7, c["text"]])
    return kelimeler


def whisper_zamanlari(mp3):
    """WordBoundary gelmezse yedek: faster-whisper ile Türkçe kelime zamanları."""
    from faster_whisper import WhisperModel
    model = WhisperModel("small", device="cpu", compute_type="int8")
    segs, _ = model.transcribe(mp3, language="tr", word_timestamps=True)
    return [[w.start, w.end, w.word.strip()] for s in segs for w in s.words]


def seslendir(metin, hedef, hiz=HIZ):
    """metin -> hedef.mp3 + hedef.json (kelime zamanları). Varsa yeniden üretmez."""
    mp3, js = hedef + ".mp3", hedef + ".json"
    if os.path.exists(mp3) and os.path.exists(js):
        return mp3, json.load(open(js, encoding="utf-8"))
    os.makedirs(hedef + "_parca", exist_ok=True)
    tum, ofset, liste = [], 0.0, []
    parcalar = parcala(metin)
    for i, (p, pses) in enumerate(parcalar):
        pm = os.path.join(hedef + "_parca", f"{i:03d}.mp3")
        print(f"  seslendirme {i + 1}/{len(parcalar)}", flush=True)
        beklenen = len(p.split())
        son_kelime = re.sub(r"\W", "", p.split()[-1]).lower()
        for deneme in range(6):
            try:
                k = asyncio.run(_tts_parca(p, pm, hiz, pses))
            except Exception as e:   # edge-tts bazen "No audio was received" verir: bekle, tekrar dene
                print(f"    seslendirme hatası ({type(e).__name__}), 5 sn sonra tekrar", flush=True)
                time.sleep(5)
                k = []
            # edge-tts bazen akışı erken keser: son kelime metnin sonuna ulaşmadıysa tekrar dene
            son_ok = bool(k) and re.sub(r"\W", "", k[-1][2]).lower() == son_kelime
            if son_ok and len(k) >= 0.9 * beklenen:
                break
            print(f"    eksik seslendirme ({len(k)}/{beklenen} kelime), tekrar deneniyor", flush=True)
        else:
            sys.exit(f"Parça {i + 1} seslendirilemedi.")
        if not k:
            k = whisper_zamanlari(pm)
        tum += [[b + ofset, s + ofset, t] for b, s, t in k]
        ofset += sure_olc(pm)
        liste.append(pm)
    lst = hedef + "_parca/liste.txt"
    with open(lst, "w") as f:
        f.writelines(f"file '{os.path.abspath(x)}'\n" for x in liste)
    calistir(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
              "-c:a", "libmp3lame", "-b:a", "128k", mp3])
    json.dump(tum, open(js, "w", encoding="utf-8"), ensure_ascii=False)
    return mp3, tum


def sessizlik_kisalt(mp3, kelimeler, hedef, en_fazla=BOSLUK_TIKTOK):
    """Kelimeler arası en_fazla saniyeden uzun boşlukları kısaltır; kelime zamanlarını kaydırır.
    Rakip TikTok'larda cümle arası duraklama yok; bizde edge-tts her cümlede ~1 sn susuyordu."""
    import numpy as np
    out_mp3, out_js = hedef + ".mp3", hedef + ".json"
    if os.path.exists(out_mp3) and os.path.exists(out_js):
        return out_mp3, json.load(open(out_js, encoding="utf-8"))
    SR = 24000
    ham = subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-i", mp3, "-ac", "1", "-ar", str(SR),
                                   "-f", "s16le", "-"])
    x = np.frombuffer(ham, np.int16)
    # Sessizlikleri sesin kendisinden ölç (edge-tts kelime bitişleri sessizliği kısa gösteriyor)
    log = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", mp3, "-af",
                          f"silencedetect=n=-38dB:d={en_fazla:.2f}", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    bas = [float(v) for v in re.findall(r"silence_start: ([0-9.]+)", log)]
    son = [float(v) for v in re.findall(r"silence_end: ([0-9.]+)", log)]
    kes = []   # (başlangıç, bitiş) saniye: silinecek aralıklar
    for s, e in zip(bas, son):
        if e - s > en_fazla:
            kes.append((s + en_fazla / 2, e - en_fazla / 2))
    parcalar, onceki = [], 0
    for s, e in kes:
        parcalar.append(x[onceki:int(s * SR)])
        onceki = int(e * SR)
    parcalar.append(x[onceki:])
    y = np.concatenate(parcalar)
    yeni = []
    def esle(z):   # eski zaman -> yeni zaman
        k = 0.0
        for s, e in kes:
            if z >= e:
                k += e - s
            elif z > s:
                return s - k
            else:
                break
        return z - k
    for w in kelimeler:
        yeni.append([esle(w[0]), esle(w[1]), w[2]])
    p = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "1",
                          "-i", "-", "-c:a", "libmp3lame", "-b:a", "128k", out_mp3], stdin=subprocess.PIPE)
    p.communicate(y.tobytes())
    json.dump(yeni, open(out_js, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"  sessizlik kısaltıldı: {len(x) / SR:.0f} sn -> {len(y) / SR:.0f} sn")
    return out_mp3, yeni


# ----------------------------------------------------------- ALTYAZI ----
def tr_buyuk(s):
    return s.replace("i", "İ").replace("ı", "I").upper()


def gruplar(kelimeler, en_fazla=3):
    """2-3 kelimelik gruplar: noktalama ya da uzun duraklamada grup kapanır."""
    out, g = [], []
    for i, w in enumerate(kelimeler):
        g.append(w)
        son = w[2].rstrip()[-1:] in ".!?,;:…\""
        bosluk = i + 1 < len(kelimeler) and kelimeler[i + 1][0] - w[1] > 0.45
        if len(g) >= en_fazla or son or bosluk:
            out.append(g)
            g = []
    if g:
        out.append(g)
    # tek kelimelik grupları bir öncekine ekle (3'ü geçmeyecekse)
    birlesik = []
    for g in out:
        if birlesik and len(g) == 1 and len(birlesik[-1]) < en_fazla \
                and g[0][0] - birlesik[-1][-1][1] < 0.3:
            birlesik[-1] += g
        else:
            birlesik.append(g)
    return birlesik


def ts(s):
    s = max(0.0, s)
    return f"{int(s // 3600)}:{int(s % 3600 // 60):02d}:{s % 60:05.2f}"


def ass_yaz(kelimeler, yol, W, H, boyut, metin_y, sinir=None, tek_kelime=False, kart=False, vurgu=None, grup=False,
            kalin=False, baslangic=0.0):
    """Grup ekranda dururken o an okunan kelime turkuaz yanar."""
    sat = [f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Ana,{FONT},{boyut},&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,0,0,0,0,100,100,1,0,1,{max(4, boyut // (7 if kalin else 11))},{4 if kalin else 2},5,{W // 12},{W // 12},0,1
Style: Kart,{FONT},{boyut},&H00000000,&H00000000,&H00FFFFFF,&H00FFFFFF,0,0,0,0,100,100,1,0,1,0,0,5,{W // 12},{W // 12},0,1
Style: Kirmizi,{FONT},{boyut},{KIRMIZI},{KIRMIZI},&H00000000,&H80000000,0,0,0,0,100,100,1,0,1,{max(3, boyut // 16)},3,5,{W // 20},{W // 20},0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"""]
    vurgu = vurgu or set()
    sade = lambda t: re.sub(r"\W", "", t).lower()
    if grup:   # test: 2-3 kelimelik beyaz gruplar, sadece işaretli önemli kelimeler sarı
        gs = gruplar(kelimeler)
        for gi, g in enumerate(gs):
            if sinir and g[0][0] >= sinir:
                continue
            g_bit = min(g[-1][1] + 0.25, gs[gi + 1][0][0]) if gi + 1 < len(gs) else g[-1][1] + 0.4
            t = " ".join((f"{{\\c{SARI}}}{tr_buyuk(w[2].strip())}{{\\c&H00FFFFFF&}}" if sade(w[2]) in vurgu
                          else tr_buyuk(w[2].strip())) for w in g)
            sat.append(f"Dialogue: 0,{ts(g[0][0])},{ts(g_bit)},Ana,,0,0,0,,{{\\pos({W // 2},{metin_y})}}{t}")
        open(yol, "w", encoding="utf-8").write("\n".join(sat) + "\n")
        return
    if tek_kelime:   # rakip stili: ekranda tek kelime, kırmızı (işaretli önemli kelimeler sarı)
        for i, w in enumerate(kelimeler):
            if sinir and w[0] >= sinir:
                continue
            bit = kelimeler[i + 1][0] if i + 1 < len(kelimeler) else w[1] + 0.4
            bit = min(bit, w[1] + 0.5)
            t = tr_buyuk(re.sub(r'[“”"«»]', "", w[2].strip()))
            renk = f"{{\\c{SARI}}}" if sade(w[2]) in vurgu else ""
            sat.append(f"Dialogue: 0,{ts(w[0])},{ts(bit)},Kirmizi,,0,0,0,,{{\\pos({W // 2},{metin_y})}}{renk}{t}")
        open(yol, "w", encoding="utf-8").write("\n".join(sat) + "\n")
        return
    gs = gruplar(kelimeler)
    for gi, g in enumerate(gs):
        g_son = gs[gi + 1][0][0] if gi + 1 < len(gs) else g[-1][1] + 0.4
        g_son = min(g_son, g[-1][1] + 0.6)
        for wi, w in enumerate(g):
            bas = w[0]
            bit = g[wi + 1][0] if wi + 1 < len(g) else g_son
            if (sinir and bas >= sinir) or bas < baslangic:
                continue
            parcalar = []
            for wj, w2 in enumerate(g):
                t = tr_buyuk(w2[2].strip())
                if kart:   # beyaz kart üstünde: siyah yazı, okunan kelime kırmızı
                    parcalar.append(f"{{\\c{KIRMIZI}}}{t}{{\\c&H00000000&}}" if wj == wi else t)
                else:
                    renk = SARI if kalin else TURKUAZ
                    parcalar.append(f"{{\\c{renk}}}{t}{{\\c&H00FFFFFF&}}" if wj == wi else t)
            stil = "Kart" if kart else "Ana"
            sat.append(f"Dialogue: 0,{ts(bas)},{ts(bit)},{stil},,0,0,0,,{{\\pos({W // 2},{metin_y})}}" + " ".join(parcalar))
    open(yol, "w", encoding="utf-8").write("\n".join(sat) + "\n")


# -------------------------------------------------------- ARKA PLAN ----
def youtube_arka_plan(resim, cikti, W=1920, H=1080):
    """minecraft.png'den 40 sn'lik ileri-geri yavaş zoom döngüsü (sonra döngülenir)."""
    if os.path.exists(cikti):
        return cikti
    n = 20 * FPS
    # 1.00 -> 1.08 -> 1.00 yumuşak zoom (kosinüs), kenar titremesini önlemek için 2x ölçekten
    z = f"1+0.04*(1-cos(2*PI*on/{2 * n}))"
    calistir(["ffmpeg", "-nostdin", "-v", "error", "-y", "-loop", "1", "-i", resim, "-vf",
              f"scale={W * 2}:{H * 2}:force_original_aspect_ratio=increase,crop={W * 2}:{H * 2},"
              f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS},format=yuv420p",
              "-frames:v", str(2 * n), "-c:v", "libx264", "-preset", "medium", "-crf", "18", cikti])
    return cikti


def pexels_indir(klasor, adet=8):
    """Pexels'ten SADECE doğal dikey (≥1080x1920, 9:16) klipleri indirir."""
    anahtar = os.environ.get("PEXELS_API_KEY")
    if not anahtar:
        print("PEXELS_API_KEY yok: Pexels atlandı.")
        return []
    os.makedirs(klasor, exist_ok=True)
    alinan = []
    for q in PEXELS_ARAMALAR:
        url = "https://api.pexels.com/videos/search?" + urllib.parse.urlencode(
            {"query": q, "orientation": "portrait", "size": "large", "per_page": 30})
        req = urllib.request.Request(url, headers={"Authorization": anahtar, "User-Agent": "reddit-gunlugu/1.0"})
        veri = json.load(urllib.request.urlopen(req, timeout=60))
        say = 0
        for v in veri.get("videos", []):
            if v["height"] <= v["width"] or v["width"] < 1080 or v["height"] < 1920:
                continue
            dosyalar = [f for f in v["video_files"] if f.get("width") and f.get("height")
                        and f["height"] > f["width"] and f["width"] >= 1080 and f["height"] >= 1920
                        and abs(f["width"] / f["height"] - 9 / 16) < 0.01]
            if not dosyalar:
                continue
            f = min(dosyalar, key=lambda x: x["width"])        # en küçük uygun çözünürlük
            yol = os.path.join(klasor, f"pexels-{v['id']}.mp4")
            if not os.path.exists(yol):
                print(f"  indiriliyor: {q} -> {v['id']} ({f['width']}x{f['height']})")
                urllib.request.urlretrieve(f["link"], yol)
            alinan.append(yol)
            say += 1
            if say >= adet // len(PEXELS_ARAMALAR) + 1:
                break
    return alinan


# Mixkit ücretsiz lisanslı, doğal dikey (1080x1920) slime klipleri. Anahtar gerekmez.
MIXKIT_DIKEY = [47343, 47351, 47342, 47346, 47340, 47348, 47349, 47337, 47347, 47350, 47341, 47345]


def mixkit_indir(klasor):
    """Pexels anahtarı yoksa: Mixkit'in dikey slime kliplerini indirir."""
    os.makedirs(klasor, exist_ok=True)
    alinan = []
    for i in MIXKIT_DIKEY:
        yol = os.path.join(klasor, f"mixkit-{i}.mp4")
        if not os.path.exists(yol):
            print(f"  indiriliyor: Mixkit {i}")
            try:
                urllib.request.urlretrieve(f"https://assets.mixkit.co/videos/{i}/{i}-1080.mp4", yol)
            except Exception as e:
                print(f"  atlandı ({e})")
                continue
        alinan.append(yol)
    return alinan


# Rakip hesaplardaki gibi çeşitli "satisfying" klipler (Mixkit ücretsiz lisans).
# Yatay klipler ortadan 9:16 kırpılır; dikey slime klipleri araya serpiştirilir.
# Rakip (@emirreddit) tarzı arka plan: fabrika/makine, kıvılcım, ahşap kesme, araba köpük-cila, halı/koltuk
# temizleme, pasta/çikolata yakın çekimleri. Mixkit ücretsiz lisans (13 Kasım 2026'da seçildi). Yatay; 9:16 ortadan kırpılır.
EMIR_TARZI = [2230, 2233, 2236, 2250, 2252, 2861, 4730, 4750, 14785, 16059, 17024, 17675, 20770, 20906, 32817, 34612, 39692, 39699, 41112, 41115, 41117, 44862, 44863, 45039, 45041, 45674, 45755, 46082, 46965, 47257, 47291, 47295, 47586, 47588, 47642, 47830, 48836, 50015, 50017, 50053, 52208]
# 17 Kasım 2026: rakipler (@emirreddit, @sultan.reddit) makineden "elle yapılan iş" yakın çekimlerine geçti
# (kaykay/tuval boyama, pasta süsleme, yemek hazırlama, güzellik). Aynı tarz, Mixkit ücretsiz lisans.
EL_ISI = [50015, 50017, 50019, 50020, 50022, 50023, 50052, 50018, 50053, 50033, 50032,
          41115, 41125, 41110, 41120, 41112, 41117, 44096,
          43444, 41611, 5258, 43446, 43445, 40319, 51019, 2858,
          9765, 32170, 32103, 32107, 40013,
          7412, 13084, 7118, 22417, 15804,
          42465, 42466, 42471, 46770, 45920, 46009, 46008, 46007, 47555, 43037, 47103, 45726, 9278,
          367, 40552]
# 20 Kasım 2026 (kullanıcı: "arka planı biraz daha değiştir"): Sultan ve Zengin Reddit'in en çok izlenen TikTok'larında
# altyazı yok ve her sahne 30-75 sn sürüyor (yüz bakımı, pasta kaplama, berber, beton/mobilya, oto cila). Bizde de klipler
# artık 3,5 sn değil, klibin tamamı (en fazla UZUN_KLIP_SN) oynuyor; türler genişletildi. Mixkit ücretsiz lisans.
UZUN_KLIP_SN = 20
# 21 Kasım 2026: kategori bazlı sahneler. Her sahne aynı kategoriden art arda klipler, 30-60 sn (SAHNE_SN);
# klipler bütün oynar (doğal bitiş). Mixkit ücretsiz lisans. Kinetik kum için lisanslı klip bulunamadı.
KATEGORI = {
    "sac":      [40128, 43222, 40129, 13122, 43229, 43224, 357, 40122, 40130, 47845, 47842],
    "pasta":    [50015, 50019, 50052, 50023, 50033, 50018, 50017, 50020, 50022, 50053, 41115, 41125, 41110, 44096],
    "slime":    [47340, 47351, 47348, 47347, 47349, 47325, 47327, 47335, 47332, 47334, 47330, 47331, 47333],
    "sabun":    [2803, 2808, 2815, 2805, 2804, 2812],
    "el_sanati": [43444, 41611, 43446, 43445, 40319, 51019, 9765, 32170, 32103, 32107, 40013, 7412, 13084, 7118],
    "ahsap":    [772, 44858, 39692, 39699, 39691, 39683, 39700, 39689, 39695, 44862, 44863],
    "metal":    [47642, 46082, 47293, 32817, 32818, 47295, 47291, 47290, 47298, 47294, 47297, 47292],
    "temizlik": [34661, 45040, 46626, 10340, 47834, 47830, 47586, 47587, 49064, 36522, 12726, 47585, 47588, 47832],
    "yemek":    [45920, 46009, 46008, 46007, 42465, 42466],
    "bakim":    [52153, 52168, 52167, 52151, 51185, 50412, 394, 393, 390],
}
SAHNE_SN = (30, 60)
SAHNE = [i for v in KATEGORI.values() for i in v]
MIXKIT_SATISFYING = SAHNE


def _klip_indir(i, kdir):
    yol = os.path.join(kdir, f"{i}.mp4")
    if os.path.exists(yol):
        return yol
    try:
        try:
            urllib.request.urlretrieve(f"https://assets.mixkit.co/videos/{i}/{i}-1080.mp4", yol)
        except Exception:
            urllib.request.urlretrieve(f"https://assets.mixkit.co/videos/{i}/{i}-720.mp4", yol)
        return yol
    except Exception as e:
        print(f"  atlandı {i} ({e})")
        if os.path.exists(yol):
            os.remove(yol)
        return None


def satisfying_arka_plan(cikti, varyant=0, kategoriler="karisik", toplam_sn=420, hizli=False, W=1080, H=1920):
    """Kategori bazlı sahneler: her sahne tek kategoriden 30-60 sn, klipler bütün halinde; 1080x1920, sessiz.
    kategoriler: "karisik" (hepsi dönüşümlü) ya da ["sac", "pasta", ...]. varyant: farklı sıra."""
    if os.path.exists(cikti):
        return cikti
    import random
    kdir = os.path.join(ORTAK, "sahne_klipler")
    os.makedirs(kdir, exist_ok=True)
    adlar = list(KATEGORI) if kategoriler == "karisik" else list(kategoriler)
    rnd = random.Random(varyant + 7)
    rnd.shuffle(adlar)
    havuz = {}
    for a in adlar:
        yollar = [y for y in (_klip_indir(i, kdir) for i in KATEGORI[a]) if y]
        rnd.shuffle(yollar)
        havuz[a] = yollar
    gecici, toplam, n, ki = [], 0.0, 0, 0
    while toplam < toplam_sn and n < 400:
        a = adlar[ki % len(adlar)]
        ki += 1
        if not havuz[a]:
            continue
        sahne = 0.0
        # hizli (27.11, @helloefis gözlemi): her klip 3-5 sn, her klipte kategori değişir (hızlı, renkli kesim)
        while (sahne < SAHNE_SN[0] or hizli) and havuz[a]:
            k = havuz[a].pop(0)
            havuz[a].append(k)          # kategori biterse başa döner
            w, h = map(int, subprocess.check_output(
                ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                 "-of", "csv=p=0", k]).decode().strip().split(",")[:2])
            if W < H:   # dikey (TikTok)
                vf = "scale=1080:1920" if h > w else "scale=-2:1920,crop=1080:1920"
            else:       # yatay (YouTube, 10 Aralık)
                vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}"
            uz = max(3.0, min(UZUN_KLIP_SN, sure_olc(k) - 0.5, SAHNE_SN[1] - sahne))
            if hizli:
                uz = min(uz, rnd.uniform(3.0, 5.0))
            g = os.path.join(kdir, f"_parca{W}_{n:03d}.mp4")
            calistir(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", "0.2", "-t", f"{uz:.2f}", "-i", k, "-an",
                      "-vf", f"{vf},fps={FPS},setsar=1,format=yuv420p",
                      "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", g])
            gecici.append(g)
            sahne += uz
            n += 1
            if hizli:
                break
        toplam += sahne
        print(f"  sahne {a}: {sahne:.0f} sn (toplam {toplam:.0f})", flush=True)
    lst = os.path.join(kdir, f"_liste{W}.txt")
    with open(lst, "w") as f:
        f.writelines(f"file '{os.path.abspath(x)}'\n" for x in gecici)
    calistir(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", cikti])
    for g in gecici:
        os.remove(g)
    return cikti


def dikey_mi(yol):
    w, h = map(int, subprocess.check_output(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
         "-of", "csv=p=0", yol]).decode().strip().split(",")[:2])
    return h > w and w >= 1080 and h >= 1920 and abs(w / h - 9 / 16) < 0.01


def tiktok_arka_plan(klasor, cikti):
    """Dikey klipleri 1080x1920'ye ölçekleyip (kırpmadan) art arda ekler, sesi atar."""
    if os.path.exists(cikti):
        return cikti
    kdir = os.path.join(klasor, "klipler")
    hazir = pexels_indir(kdir) + glob.glob(os.path.join(kdir, "*.mp4"))
    if not hazir:
        hazir = mixkit_indir(kdir)
    klipler = sorted(set(hazir))
    klipler = [k for k in klipler if dikey_mi(k)]
    if not klipler:
        sys.exit("Dikey klip yok: PEXELS_API_KEY ayarlayın ya da klipler/ klasörüne dikey video koyun.")
    print(f"  {len(klipler)} dikey klip birleştiriliyor")
    gecici = []
    for i, k in enumerate(klipler):
        g = os.path.join(klasor, f"_klip{i:02d}.mp4")
        calistir(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", k, "-an", "-vf",
                  f"scale=1080:1920,fps={FPS},setsar=1,format=yuv420p",
                  "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", g])
        gecici.append(g)
    lst = os.path.join(klasor, "_klipler.txt")
    with open(lst, "w") as f:
        f.writelines(f"file '{os.path.abspath(x)}'\n" for x in gecici)
    calistir(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", cikti])
    for g in gecici:
        os.remove(g)
    return cikti


# ------------------------------------------------------------ VİDEO ----
def youtube_hareketli_arka_plan(resim, cikti, W=1920, H=1080, sure=60):
    """2 Aralık: sabit görünüm yerine yavaş, kesintisiz kayan Minecraft manzarası + koyu katman.
    Görüntü 1.4x büyütülür; kamera kosinüsle sağa-sola ve hafif yukarı-aşağı kayar (60 sn'de bir döngü, dikişsiz)."""
    if os.path.exists(cikti):
        return cikti
    n = sure * FPS
    bw, bh = round(W * 1.4), round(H * 1.4)
    x = f"({bw - W}/2)*(1-cos(2*PI*n/{n}))"
    y = f"({bh - H}/2)*(1-cos(4*PI*n/{n}))/2+{(bh - H) // 4}"
    calistir(["ffmpeg", "-nostdin", "-v", "error", "-y", "-loop", "1", "-i", resim, "-vf",
              f"scale={bw}:{bh}:force_original_aspect_ratio=increase,crop={bw}:{bh},"
              f"crop={W}:{H}:x='{x}':y='{y}',drawbox=c=black@0.38:t=fill,format=yuv420p",
              "-frames:v", str(n), "-r", str(FPS), "-c:v", "libx264", "-preset", "medium", "-crf", "20", cikti])
    return cikti


OYUN_TEMALAR = ["yaz", "gun", "kar", "col", "gece"]


YT_SAT_KATEGORI = ["slime", "sabun", "pasta", "el_sanati", "yemek"]


def youtube_oyun_arka_plan(klasor, cikti, W=1920, H=1080):
    """10 Aralık (kullanıcı: "arkasına oyun videosu veya slime videosu koy"): 2 dk oyun (kendi blok dünyamız,
    girdi/oyun_klipler/<tema>.mp4) ile 2 dk slime/satisfying (lisanslı Mixkit, yatay) dönüşümlü. Tema ve klip sırası
    bölüm adına göre değişir. Oyun klipleri yoksa sadece satisfying kullanılır."""
    import hashlib
    h = int(hashlib.md5(os.path.basename(os.path.normpath(klasor)).encode()).hexdigest(), 16) % 4
    cikti = os.path.join(ORTAK, f"_youtube_karma_{h}.mp4")   # 4 hazır versiyon, bölümler arasında döner
    if os.path.exists(cikti):
        return cikti
    kd = os.path.join(ORTAK, "oyun_klipler")
    var = [t for t in OYUN_TEMALAR if os.path.exists(os.path.join(kd, f"{t}.mp4"))]
    k = h % len(var) if var else 0
    oyun = [os.path.join(kd, f"{t}.mp4") for t in (var[k:] + var[:k])]
    sat = satisfying_arka_plan(os.path.join(ORTAK, f"_youtube_sat_{h}.mp4"), varyant=h,
                               kategoriler=YT_SAT_KATEGORI, toplam_sn=600, W=W, H=H)
    parca = 120
    vf = f"scale={W}:{H},setsar=1,fps={FPS},eq=saturation=1.15,drawbox=c=black@0.32:t=fill,format=yuv420p"
    gecici = []
    for i in range(max(5, len(oyun))):        # parça parça kes (tek filtre grafiği bellek taşırıyordu)
        kaynaklar = ([(oyun[i], 0)] if i < len(oyun) else []) + [(sat, (i * parca) % 600)]
        for j, (src, bas) in enumerate(kaynaklar):
            g = cikti[:-4] + f"_p{i:02d}{j}.mp4"
            calistir(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", str(bas), "-t", str(parca), "-i", src,
                      "-an", "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", g])
            gecici.append(g)
    print(f"  arka plan: oyun {[os.path.basename(o)[:-4] for o in oyun]} + slime/satisfying, 2 dk dönüşümlü")
    lst = cikti[:-4] + "_liste.txt"
    with open(lst, "w") as f:
        f.writelines(f"file '{os.path.abspath(x)}'\n" for x in gecici)
    calistir(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", cikti])
    for g in gecici:
        os.remove(g)
    return cikti


def video_yap(arka, mp3, ass, logo, cikti, W, H, logo_y, sure=None, kose_logo=False):
    """Arka planı döngüler; logo ve ASS altyazıyı gömer; sesi ekler."""
    toplam = sure if sure else sure_olc(mp3) + 0.6
    logo_w = round(W * (0.09 if kose_logo else 0.18))
    konum = f"x=W-w-{W // 25}:y=H-h-{H // 9}" if kose_logo else f"x=(W-w)/2:y={logo_y}-h/2"
    if KOSE_LOGO_YOK:   # 2 Aralık: köşedeki RG logosu kaldırıldı
        fc = f"[0:v]scale={W}:{H},setsar=1[v1];[v1]ass='{ass}':fontsdir='{FONT_DIR}'[v]"
    else:
        fc = (f"[0:v]scale={W}:{H},setsar=1[bg];"
              f"[2:v]scale={logo_w}:-1[lg];"
              f"[bg][lg]overlay={konum}[v1];"
              f"[v1]ass='{ass}':fontsdir='{FONT_DIR}'[v]")
    calistir(["ffmpeg", "-nostdin", "-v", "error", "-stats", "-y", "-stream_loop", "-1", "-i", arka,
              "-i", mp3, "-i", logo, "-filter_complex", fc, "-map", "[v]", "-map", "1:a",
              "-t", f"{toplam:.2f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
              "-r", str(FPS), "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", cikti])
    print(f"Hazır: {cikti}")


def youtube_kartli(arka, mp3, ass, kart_png, logo, abone_mov, cikti, W, H, t_giris, t_kapanis, rozet=None, t_bolum2=None):
    """Minecraft arka planı + Emir tarzı büyük kart + altyazı (kartın altında) + sol altta logo
    + ABONE_ARALIK'ta bir ve kapanışta ortada abone ol animasyonu."""
    toplam = sure_olc(mp3) + 0.6
    logo_w = round(W * 0.085)
    # 2 Aralık: kart sadece giriş (hook) boyunca; sonra tam ekran hareketli arka plan + büyük altyazı. Köşe logosu yok.
    fc = (f"[0:v]scale={W}:{H},setsar=1[bg];"
          f"[bg][2:v]overlay=0:0:enable='lt(t,{t_giris:.2f})'[v2];"
          f"[v2]ass='{ass}':fontsdir='{FONT_DIR}'[v3];"
          f"[v3][4:v]overlay=0:0:enable='gte(t,{t_giris:.2f})*lt(mod(t-{t_giris:.2f},{ABONE_ARALIK}),4)'[v4];"
          f"[v4][5:v]overlay=0:0:eof_action=pass" + ("[v5];" if rozet else "[v]"))
    ek = []
    if rozet:   # TikTok'un kesildiği yerde 8 sn "2. BÖLÜM BURADAN BAŞLIYOR"
        fc += f"[v5][6:v]overlay=0:0:enable='between(t,{t_bolum2:.2f},{t_bolum2 + 8:.2f})'[v]"
        ek = ["-loop", "1", "-i", rozet]
    calistir(["ffmpeg", "-nostdin", "-v", "error", "-stats", "-y", "-stream_loop", "-1", "-i", arka,
              "-i", mp3, "-loop", "1", "-i", kart_png, "-i", logo,
              "-itsoffset", f"{t_giris:.2f}", "-stream_loop", "-1", "-i", abone_mov,
              "-itsoffset", f"{t_kapanis:.2f}", "-i", abone_mov, *ek,
              "-filter_complex", fc, "-map", "[v]", "-map", "1:a",
              "-t", f"{toplam:.2f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
              "-r", str(FPS), "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", cikti])
    print(f"Hazır: {cikti}")


def tiktok_kesim_zamani(klasor, kelimeler):
    """tiktok.txt'nin son kelimeleri YouTube sesinde nerede bitiyor? (2. bölümün başladığı an, sn)"""
    yol = os.path.join(klasor, "tiktok.txt")
    if not os.path.exists(yol):
        return None
    temiz = lambda s: re.sub(r"\W", "", s).lower()
    son = [temiz(w) for w in open(yol, encoding="utf-8").read().split()[-8:] if temiz(w)]
    yt = [temiz(k[2]) for k in kelimeler]
    for i in range(len(yt) - len(son) + 1):
        if yt[i:i + len(son)] == son:
            j = i + len(son)
            return kelimeler[min(j, len(kelimeler) - 1)][0]
    return None


def kart_basligi(klasor, metin):
    """Kartta/kapakta yazacak başlık: kart.txt varsa o; yoksa ilk paragrafın ilk ~22 kelimesi + '...'."""
    yol = os.path.join(klasor, "kart.txt")
    if os.path.exists(yol):
        return open(yol, encoding="utf-8").read().strip()
    ilk = metin.strip().split("\n")[0].split()
    return " ".join(ilk[:22]).rstrip(".,;:") + ("..." if len(ilk) > 22 else "")


def tiktok_paylas_oku(mp4, kelimeler):
    """TikTok kapanışında sağdaki paylaş butonunu gösteren, sallanan ok."""
    import kart
    ok = kart.paylas_oku(os.path.join(ORTAK, "_paylas_ok.png"))
    n = len((KAPANIS + " " + SON_RICA).split())
    t0 = kelimeler[max(0, len(kelimeler) - n)][0]
    gecici = mp4[:-4] + "_ok.mp4"
    calistir(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", mp4, "-i", ok, "-filter_complex",
              f"[0:v][1:v]overlay=x=W-w-130+18*sin(t*9):y=1300:enable='gte(t,{t0:.2f})'[v]",
              "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
              "-c:a", "copy", "-movflags", "+faststart", gecici])
    os.replace(gecici, mp4)


ORTAK = os.path.join(BURA, "girdi")   # paylaşılan logo.png ve minecraft.png


KOSE_LOGO_YOK = True


def logo_yolu(klasor):
    """Kanal logosu: turuncu-siyah maskot (girdi/maskot.png) varsa o, yoksa RG logosu."""
    m = os.path.join(ORTAK, "maskot.png")
    return m if os.path.exists(m) else varlik(klasor, "logo.png")


def varlik(klasor, ad):
    """Bölüm klasöründe yoksa ortak girdi/ klasöründekini kullanır."""
    yol = os.path.join(klasor, ad)
    return yol if os.path.exists(yol) else os.path.join(ORTAK, ad)


def teslim(klasor, sinir_mb=380):
    """Gönderilebilir küçük kopyalar: *-gonder.mp4 (her biri sinir_mb altında)."""
    for ad in tiktok_metinleri(klasor) + ["youtube"]:
        tur = "youtube" if ad == "youtube" else "tiktok"
        kaynak = os.path.join(klasor, f"{ad}.mp4")
        if not os.path.exists(kaynak):
            continue
        hedef = os.path.join(klasor, f"{ad}-gonder.mp4")
        sure = sure_olc(kaynak)
        kbps = int(sinir_mb * 8 * 1024 * 1024 / sure / 1000) - 140   # ses + kap payı
        kbps = max(400, min(kbps, 1500 if tur == "tiktok" else 2500))
        ek = ["-tune", "stillimage"] if tur == "youtube" else []
        calistir(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", kaynak, "-c:v", "libx264", "-preset", "medium",
                  *ek, "-b:v", f"{kbps}k", "-maxrate", f"{kbps * 2}k", "-bufsize", f"{kbps * 4}k",
                  "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", hedef])
        mb = os.path.getsize(hedef) / 1024 / 1024
        print(f"Teslim: {hedef} ({mb:.0f} MiB, {sure / 60:.1f} dk)")
        if mb > 395:
            sys.exit(f"{hedef} 395 MiB üstünde, daha düşük sinir_mb ile tekrar çalıştırın.")


def uret(tur, klasor, sure=None, onek="", ad=None):
    """ad: TikTok metin dosyasının adı (tiktok, tiktok2, …); çıktı <ad>.mp4."""
    ad = ad or tur
    if tur == "youtube":
        W, H, metin = 1920, 1080, open(os.path.join(klasor, "hikaye.txt"), encoding="utf-8").read()
        paragraflar = metin.strip().split("\n\n")
        giris_kelime = len(YT_MERHABA.split()) + len(paragraflar[0].split())
        metin = (SUNUCU + YT_MERHABA + "\n\n" + paragraflar[0] + "\n\n" + SUNUCU + YT_GIRIS + "\n\n"
                 + "\n\n".join(paragraflar[1:]) + "\n\n" + SUNUCU + YT_KAPANIS)
        boyut, metin_y = 124, 560
    else:
        W, H = 1080, 1920
        yol = os.path.join(klasor, f"{ad}.txt")
        if not os.path.exists(yol):
            sys.exit(f"{ad}.txt yok: önce TikTok metnini hazırlayın.")
        metin = open(yol, encoding="utf-8").read().strip()
        ayar = dict(VARSAYILAN_AYAR)
        if os.path.exists(os.path.join(klasor, f"{ad}.json")):
            ayar.update(json.load(open(os.path.join(klasor, f"{ad}.json"), encoding="utf-8")))
        # *kelime* = altyazıda vurgulanacak önemli kelime (seslendirmeye yıldız gitmez)
        vurgu = {re.sub(r"\W", "", v).lower() for v in re.findall(r"\*([^*\s]+)\*", metin)}
        metin = metin.replace("*", "")
        if KAPANIS not in metin:
            metin += "\n" + SUNUCU + KAPANIS + " " + SON_RICA
        print(f"  ayar: {ayar}, vurgu: {sorted(vurgu)}")
        boyut, metin_y = 104, 960
    if sure:   # test: yaklaşık süreye yetecek kadar metin (≈2.6 kelime/sn)
        kel = metin.split()
        metin = " ".join(kel[:int(sure * 2.8) + 10])
    print(f"[{ad}] seslendiriliyor…")
    if tur == "youtube":
        mp3, kelimeler = seslendir(metin, os.path.join(klasor, f"_{onek}{ad}_ses"))
    else:
        hiz, bosluk = TEMPO[ayar["tempo"]]
        mp3, kelimeler = seslendir(metin, os.path.join(klasor, f"_{onek}{ad}_ses"), hiz=hiz)
        mp3, kelimeler = sessizlik_kisalt(mp3, kelimeler, os.path.join(klasor, f"_{onek}{ad}_ses_sik"), en_fazla=bosluk)
    # logo: altyazı bloğunun hemen üstünde, ortalı
    logo_h = round(W * 0.18)
    logo_y = metin_y - boyut * 1.15 - logo_h / 2 - 12
    ass = os.path.join(klasor, f"_{onek}{ad}.ass")
    if tur == "youtube":
        t_kart = kelimeler[min(giris_kelime, len(kelimeler) - 1)][0]
        ass_yaz(kelimeler, ass, W, H, boyut, metin_y, sinir=sure, kalin=True, baslangic=t_kart)
    else:
        grup = ayar["altyazi"] == "grup"
        ass_yaz(kelimeler, ass, W, H, 86 if grup else boyut, metin_y, sinir=sure, tek_kelime=not grup,
                vurgu=vurgu, grup=grup)
    if tur == "youtube":
        import kart
        arka = youtube_oyun_arka_plan(klasor, os.path.join(klasor, f"_{onek}oyun_bg.mp4")) \
            or youtube_hareketli_arka_plan(varlik(klasor, "minecraft.png"), os.path.join(ORTAK, "_youtube_bg_hareketli.mp4"))
        baslik = kart_basligi(klasor, open(os.path.join(klasor, "hikaye.txt"), encoding="utf-8").read())
        k, _ = kart.kart_ciz(baslik, logo_yolu(klasor), W, H, kenar=(110, 45), alt_bosluk=230, baslik_max=100)
        kart_png = os.path.join(klasor, f"_{onek}kart.png")
        k.save(kart_png)
        abone = kart.abone_animasyonu(os.path.join(ORTAK, "_abone.mov"), W, H)
        t_giris = kelimeler[min(giris_kelime, len(kelimeler) - 1)][0]
        t_kapanis = kelimeler[max(0, len(kelimeler) - len(YT_KAPANIS.split()))][0]
        t_bolum2 = tiktok_kesim_zamani(klasor, kelimeler)
        rozet = kart.bolum2_rozeti(os.path.join(ORTAK, "_bolum2.png")) if t_bolum2 else None
        if t_bolum2:
            dk = f"{int(t_bolum2 // 60):02d}:{int(t_bolum2 % 60):02d}"
            open(os.path.join(klasor, "bolum2.txt"), "w").write(
                f"00:00 Hikaye başlıyor\n{dk} TikTok'ta kaldığın yer: 2. bölüm burada başlıyor\n")
            print(f"  TikTok kesim noktası YouTube'da {dk}")
        youtube_kartli(arka, mp3, ass, kart_png, varlik(klasor, "logo.png"), abone,
                       os.path.join(klasor, f"{onek}{ad}.mp4"), W, H, t_giris, t_kapanis, rozet, t_bolum2)
        # 8 Aralık (kullanıcı): ayrı kapak yok; kapak = videonun başındaki başlık kartı karesi
        calistir(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", "1.5", "-i", os.path.join(klasor, f"{onek}{ad}.mp4"),
                  "-frames:v", "1", "-vf", "scale=1280:720", "-q:v", "2", os.path.join(klasor, "kapak.jpg")])
        return
    else:
        v = ayar.get("varyant", int(ad[6:] or 1) - 1)     # tiktok -> 0, tiktok2 -> 1; json ile sabitlenebilir
        kat = ayar["arka"]
        etiket = "karisik" if kat == "karisik" else "-".join(kat)
        hizli = ayar.get("kesim") == "hizli"
        etiket += "_hizli" if hizli else ""
        arka = satisfying_arka_plan(os.path.join(ORTAK, f"_tiktok_kat_{etiket}_{v}.mp4"), varyant=v, kategoriler=kat,
                                    hizli=hizli)
    cikti = os.path.join(klasor, f"{onek}{ad}.mp4")
    video_yap(arka, mp3, ass, varlik(klasor, "logo.png"), cikti, W, H, round(logo_y), sure, kose_logo=True)
    if not sure:
        tiktok_paylas_oku(cikti, kelimeler)


def tiktok_metinleri(klasor):
    """tiktok.txt, tiktok2.txt, … sıralı adlar."""
    adlar = [os.path.basename(p)[:-4] for p in glob.glob(os.path.join(klasor, "tiktok*.txt"))
             if re.fullmatch(r"tiktok\d*", os.path.basename(p)[:-4])]
    return sorted(adlar, key=lambda a: int(a[6:] or 1))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("komut", choices=["youtube", "tiktok", "test", "klipler", "teslim"])
    p.add_argument("--klasor", default=".")
    p.add_argument("--sure", type=float)
    a = p.parse_args()
    k = os.path.abspath(a.klasor)
    if a.komut == "klipler":
        print(pexels_indir(os.path.join(k, "klipler")))
    elif a.komut == "teslim":
        teslim(k)
    elif a.komut == "test":
        for t in ("youtube", "tiktok"):
            uret(t, k, sure=a.sure or 30, onek="test-")
    elif a.komut == "tiktok":
        adlar = tiktok_metinleri(k)
        if not adlar:
            sys.exit("tiktok.txt yok: önce TikTok metnini hazırlayın.")
        for ad in adlar:          # tiktok.txt, tiktok2.txt, … her biri ayrı video
            uret("tiktok", k, sure=a.sure, ad=ad)
    else:
        uret(a.komut, k, sure=a.sure)


if __name__ == "__main__":
    main()
