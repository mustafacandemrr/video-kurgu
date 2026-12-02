import os,re
SON = " 🛑 hikâyenin 2. bölümü profilimdeki bağlantıda veya youtube'da “redditgunluguplus” kanalını aratarak bulabilirsiniz. 🛑 #redditturkiye"
def kucuk(t): return t.replace("İ","i").replace("I","ı").lower()
KAP = "Hikâyenin devamı ve tamamı YouTube'da, Reddit Günlüğü Plus kanalında. Devamı için profilime göz atabilirsin. Beğendiysen sağdaki paylaş butonuyla bu hikâyeyi bir arkadaşına gönder."
P = {
"2026-11-25-a-kaza": dict(ad="A: Kaza", zaman="SABAH", yt="08:00", t1="09:00", t2="14:00",
 test="ARKA PLAN testi (iki TikTok'ta da H1, aynı metin/tempo/altyazı; TikTok 1 = karışık kategoriler, TikTok 2 = yalnızca bakım (spa, cilt) + el sanatı)",
 testkisa="arka plan", d1="karışık", d2="bakım + el sanatı",
 H=["", "Kazadan sonra yoğun bakımdayken iki yıllık sevgilimin telefonu dokuz saat kapalı kaldı. Geldiğinde beni hiç tanımadığımı sandı. Ve bunu bir fırsat bildi.", "İki yıllık sevgilim beni hiç ailesiyle tanıştırmadı. Karısıyla tanışmam için bir kamyonun kırmızıda geçmesi gerekti."],
 sec="H1. İlk iki saniyede somut bir yer (hastane) ve sıra dışı bir hamle (hafıza kaybı numarası), sonra çarpıcı bir replik ('ofisten iş arkadaşınız'); izleyici 'neden böyle dedi?' sorusuyla kalıyor. H2 duyguya, H3 sonuca (karısı) yaslanıyor; H3 finali erken ele veriyor.",
 akis=[("0:00-0:14","Hook: hastane, sessizlik, 'iş arkadaşınız'."),("0:14-0:45","Ceren kim; fuar; Kaan'ın tuhaflıkları."),("0:45-1:30","Çatışma: Duygu'nun uyarısı, Kızılay'daki 'kuzen', balkon telefonu."),("1:30-2:40","Kaza, yoğun bakım, kapalı telefon, dokuz saat."),("2:40-3:40","Dönüm: hemşire, karar, Kaan giriyor, rahatlıyor, 'Ofisten…'"),("3:40-sonu","Doğal merak: papatyalı kadın, alyans, 'Kaan'ın eşiyim' + kapanış.")],
 arka="Hipotez: Hastane ve bakım temalı bir hikaye; spa/cilt bakımı ve el sanatı sahneleri sakin, kadın izleyiciye yakın bir ton taşıyabilir. Test: TikTok 1 karışık (varyant 3), TikTok 2 yalnızca bakım + el sanatı (aynı varyant).",
 vurgu=["ARKADAŞINIZ","TERS","MEKTUP","KAMYON","DOKUZ","MANDALİNA","RAHATLADI"],
 bas1="TRAFİK KAZASINDAN SONRA HASTANEDE UYANDIM. SEVGİLİM ODAYA GİRDİ VE \"BEN OFİSTEN İŞ ARKADAŞINIZ\" DEDİ...",
 bas2="TRAFİK KAZASINDAN SONRA HASTANEDE UYANDIM. SEVGİLİM ODAYA GİRDİ VE \"BEN OFİSTEN İŞ ARKADAŞINIZ\" DEDİ...",
 ytbas="Trafik Kazasından Sonra Hastanede Uyandım. Sevgilim \"Ben Ofisten İş Arkadaşınız\" Dedi…",
 ozet="Bir trafik kazasından sonra hastanede uyandım. Hemşire iki yıllık sevgilime hafıza kaybı olabileceğimi söylemişti. Her şeyi hatırlıyordum ama sustum, sadece kendini nasıl tanıtacağını görmek istedim. Odaya girdi, beni tanımadığımı sanınca rahatladı ve \"Ben ofisten iş arkadaşınız\" dedi. Sonra kapı tekrar açıldı.",
 tag="reddit hikayeleri, reddit türkçe, reddit günlüğü, trafik kazası, hastane, hafıza kaybı, sevgili, aldatma, evli, aile dramı, gerçek hikayeler, sesli hikaye, minecraft hikaye",
 kisa="Ben Ofisten İş Arkadaşınız"),
"2026-11-25-b-sofor": dict(ad="B: Şoför", zaman="ÖĞLEN", yt="12:00", t1="13:00", t2="18:00",
 test="ALTYAZI testi, 3. tekrar (iki TikTok'ta da H1, aynı gövde/arka plan/tempo; TikTok 1 = tek kelime kırmızı, TikTok 2 = 2-3 kelime beyaz + sarı vurgu)",
 testkisa="altyazı", d1="tek kelime kırmızı", d2="2-3 kelime beyaz + sarı vurgu",
 H=["", "Altı ay boyunca kendi aklımdan şüphe ettim. Toplantıları unutuyordum, dosyaları karıştırıyordum. Annem gibi demans oluyorum sandım. Sonra şoförümün sevgilisini arka koltukta, benim sözleşmelerimin fotoğrafını çekerken gördüm.", "Kocam bana \"Annen de bu yaşlarda unutmaya başlamıştı\" dedi. İki hafta sonra kimin hatırladığımı, kimin unutturduğunu bir arabanın camından öğrendim."],
 sec="H1. Tanıdık ama sinir bozucu bir durum (şoförün sevgilisi) ile ilk saniyede başlıyor, ardından gerçek bir ihanet anı (fotoğraf) geliyor; izleyici 'kime gönderiyor?' sorusuyla kalıyor. H2 duygusal ama olay geç; H3 kocayı erken işaret ediyor.",
 akis=[("0:00-0:14","Hook: ön koltuktaki sevgili, sözleşme fotoğrafları."),("0:14-0:50","Nesrin, fabrika, hisseler, Orhan."),("0:50-1:40","Yavuz ve Merve; meraklı sorular; annenin demansı."),("1:40-2:50","Yükselme: unutulan toplantı, yanlış fiyat, 'Annen de…', gece üçte isim listesi."),("2:50-3:30","Dönüm: kurul önerisi, Ece'nin telefonu, bankada unutulan mavi dosya."),("3:30-sonu","Doğal merak: arka koltuktaki Merve, ekrandaki Uludağ fotoğrafı + kapanış.")],
 arka="Hipotez: İş ve aile ihaneti hikayesi; metal/ahşap (fabrika, emek) ve temizlik sahneleri tona uyabilir. Bu videoda test altyazı olduğu için iki TikTok'ta aynı karışık sıra (varyant 4) kullanıldı.",
 vurgu=["SÖZLEŞMELERİMİN","YAVUZ","MERVE","UNUTTUM","HATIRLAMIYORDUM","DOSYA"],
 bas1="ŞOFÖRÜM HER İŞE SEVGİLİSİNİ GETİRİYORDU. BİR SABAH ONU SÖZLEŞMELERİMİN FOTOĞRAFINI ÇEKERKEN GÖRDÜM...",
 bas2="ŞOFÖRÜM HER İŞE SEVGİLİSİNİ GETİRİYORDU. BİR SABAH ONU SÖZLEŞMELERİMİN FOTOĞRAFINI ÇEKERKEN GÖRDÜM...",
 ytbas="Şoförüm Beni Her İşe Götürdüğünde Ön Koltukta Sevgilisini de Getiriyordu…",
 ozet="Şoförüm altı ay boyunca her işe ön koltukta sevgilisini de getirdi, ses çıkarmadım. Bu arada toplantıları unutmaya, dosyaları karıştırmaya başladım; annem gibi demans olduğumdan korktum. Bir sabah arabada unuttuğum dosya için geri döndüm ve sevgilisini arka koltukta sözleşmelerimin fotoğrafını çekip birine gönderirken gördüm. Ekrandaki profil fotoğrafını ben çekmiştim.",
 tag="reddit hikayeleri, reddit türkçe, reddit günlüğü, şoför, fabrika, koca, ihanet, demans, aile şirketi, kadın patron, aile dramı, gerçek hikayeler, sesli hikaye, minecraft hikaye",
 kisa="Şoförüm Sevgilisini Getiriyordu"),
"2026-11-25-c-istasyon": dict(ad="C: İstasyon", zaman="AKŞAM", yt="19:00", t1="20:00", t2="22:00",
 test="HOOK testi (TikTok 1 = H1 'viral paylaşımda kendimi gördüm', TikTok 2 = H2 '27 yıllık sır'; gövde, arka plan, tempo, altyazı aynı)",
 testkisa="hook", d1="H1 (viral paylaşım)", d2="H2 (27 yıllık sır)",
 H=["", "", "Beş yaşındaki bir kıza bir gece boyunca \"Baban gelecek\" dedim. Babası gerçekten geldi. Ona kızını vermedim."],
 sec="H1 ilk iki saniyede somut bir sahne (pompa, telefon, viral paylaşım) ve kişisel bir şok (fotoğraftaki benim) veriyor. H2 sırrı ve duygusal yükü öne alıyor; merak daha güçlü ama sahne daha soyut — test bunu ölçecek. H3 çok güçlü ama hikayenin dönüm noktasını ilk saniyede ele veriyor, bu yüzden seçilmedi.",
 akis=[("0:00-0:14","Hook: pompa, viral paylaşım, fotoğraf."),("0:14-0:40","Hakan kim; yirmi dokuz yıllık istasyon."),("0:40-1:30","Zeynep'in paylaşımı; 'O adam bendim'; taşan benzin."),("1:30-2:30","1998 gecesi: dondurma dolabı, tek çizme, kardan adam masalı, 'Baban gelecek'."),("2:30-3:40","Dönüm: gece üçte gelen sarhoş baba, yumruk, kapıda durmak, telsizdeki kaza."),("3:40-sonu","Doğal merak: 'Neden gelmediğini bir tek ben biliyordum' + kapanış.")],
 arka="Hipotez: Kış gecesi, emek ve sıcaklık hikayesi; ahşap, metal ve yemek (sıcak çay, ekmek) sahneleri tona uyabilir. Bu videoda test hook olduğu için iki TikTok'ta aynı karışık sıra (varyant 0) kullanıldı.",
 vurgu=["İSTİYORUM","ZEYNEP","BENDİM","ÇİZME","KARDAN ADAM","GELMİŞTİ","YUMRUK"],
 bas1="BENZİN DOLDURURKEN BİR MÜŞTERİ TELEFONUNU UZATTI: \"ABİ, BU SİZİN İSTASYON DEĞİL Mİ?\"...",
 bas2="YİRMİ YEDİ YILDIR BİR SIR SAKLIYORUM. BİR KIZIN BABASININ O KARLI GECE NEDEN GELMEDİĞİNİ...",
 ytbas="Benzin Doldururken Bir Müşteri Telefonunu Uzattı: \"Abi, Bu Sizin İstasyon Değil mi?\"…",
 ozet="Yirmi dokuz yıllık pompacıyım. Bir gün bir müşteri bana şehrin sayfasında viral olan bir paylaşımı gösterdi: 1998'de istasyonumuzda babası tarafından bırakılan beş yaşındaki kız, düğününde onu gelin olarak çıkarması için o gece kendisine bakan pompacıyı arıyordu. Fotoğraftaki adam bendim. Ama o kızın babasının o gece neden gelmediğini bir tek ben biliyordum.",
 tag="reddit hikayeleri, reddit türkçe, reddit günlüğü, benzin istasyonu, pompacı, viral paylaşım, kayıp çocuk, baba, düğün, sır, aile dramı, gerçek hikayeler, sesli hikaye, minecraft hikaye",
 kisa="Abi, Bu Sizin İstasyon Değil mi?"),
}

ARKA = {
 "2026-11-25-a-kaza": ["karışık", "bakım + el sanatı", "pasta + yemek"],
 "2026-11-25-b-sofor": ["karışık", "metal + temizlik", "sabun + el sanatı"],
 "2026-11-25-c-istasyon": ["karışık", "ahşap + metal", "yemek + pasta"],
}
TARIH = {"2026-11-25-a-kaza": ("2026-11-25","25 Kasım"), "2026-11-25-b-sofor": ("2026-11-26","26 Kasım"), "2026-11-25-c-istasyon": ("2026-11-27","27 Kasım")}
for k,d in P.items():
    tr, gun = TARIH[k]; ar = ARKA[k]
    d['H'][0]=open(f"{k}/tiktok.txt",encoding="utf-8").read().split("\n\n",1)[0].replace("*","").strip()
    gov = open(f"{k}/tiktok.txt",encoding="utf-8").read().split("\n\n",1)[1].replace("*","").strip()
    test = f"ARKA PLAN testi (üç TikTok'ta da H1, aynı metin/tempo/altyazı; TikTok 1 = {ar[0]}, TikTok 2 = {ar[1]}, TikTok 3 = {ar[2]})"
    md = [f"# TikTok planı — {d['ad'][3:]} ({tr})\n", f"**Bu hikayenin testi:** {test}\n", "## 1. Üç hook\n"]
    md += [f"**H{i}:** {h}\n" for i,h in enumerate(d['H'],1)]
    md += ["## 2. En güçlü hook ve gerekçe\n", d['sec']+" Üç TikTok'ta da H1 kullanıldı (yeni plan: aynı video, farklı arka plan).\n", "*(Hipotez; TikTok verisiyle doğrulanacak.)*\n",
           "## 3. TikTok anlatım metni (~4 dk)\n", "**Akış:**\n"] + [f"- {a} — {b}" for a,b in d['akis']]
    md += ["", "**Metin (üç TikTok'ta aynı):**\n", d['H'][0]+"\n", gov+"\n",
           "## 4. Arka plan\n", f"TikTok 1: {ar[0]} · TikTok 2: {ar[1]} · TikTok 3: {ar[2]}. Her sahne tek kategoriden 30-60 sn.\n",
           "## 5. Altyazı vurguları\n", "Videoda sarı: " + ", ".join(d['vurgu']) + ".\n",
           "## 6. TikTok başlığı ve açıklaması (üçünde aynı)\n", f"{kucuk(d['bas1'])}{SON}\n",
           "## 7. YouTube'a yönlendiren kapanış\n", f"\"{KAP}\"\n"]
    open(f"{k}/tiktok_plan.md","w",encoding="utf-8").write("\n".join(md))
    b2="??:??"
    if os.path.exists(f"{k}/bolum2.txt"): b2=open(f"{k}/bolum2.txt").read().split("\n")[1].split()[0]
    ek = "da" if b2[-1] in "0" and b2[-2] in "1345" else None
    tt = "\n".join(f"## TikTok {n} (tiktok{'' if n==1 else n}-gonder.mp4) — {s} — arka plan: {a}\n{kucuk(d['bas1'])}{SON}\n" for n,(s,a) in enumerate(zip(["08:15 (ilk)","08:16 (hemen ardından)","08:17 (hemen ardından)"],ar),1))
    open(f"{k}/metadata.md","w",encoding="utf-8").write(f"""# Hikaye: {d['ad'][3:]} — YAYIN {gun.upper()}

## YouTube ({gun} 08:00, bir önceki akşam zamanla)
**Başlık:**
{d['ytbas']}

**Açıklama:**
{d['ozet']}

00:00 Hikaye başlıyor
{b2} 2. bölüm

Sence doğru olanı mı yaptım? Yorumlara yaz.

Hikayeyi beğendiysen abone olmayı ve zil butonuna basmayı unutma, kanalımız yeni ve her abonelik bize çok büyük destek!

#reddit #reddithikayeleri #redditgunlugu

**Etiketler:**
{d['tag']}

**Kapak:** kapak.jpg (özel küçük resim; üzerinde sadece "{d.get('kapak','')}")

{tt}
## TikTok sabitlenmiş yorum (üçüne de)
2. bölüm youtube'da: redditgunluguplus kanalında "{kucuk(d['kisa'])}" videosu, dakika {b2} 👆

## Yüklerken
- TikTok profil bağlantısını bu YouTube videosuna çevir.
- "Yapay zekâ ile oluşturulan içerik" seçeneğini aç.
- 48 saat sonra üç TikTok'un metriklerini TIKTOK_TEST.md'ye yaz (fark sadece arka plan).
""")
print("ok")
