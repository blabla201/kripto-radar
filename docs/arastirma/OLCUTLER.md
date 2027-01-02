# Gunluk trend denemesi: sonuclar gorulmeden yazildi (1 Ocak 2027)
Kok neden: kisa dilim kirilimi %35 tutuyor (basabas %33), maliyet islem basina 0,14-0,22 R. Hipotez: gunluk trend, az islem ve orana gore pozisyon maliyeti tasir.
Kural yayimlanmis calismadan (Zarattini, Pagani, Barbon 2025), AYARLAR DEGISTIRILMEZ: 9 Donchian (5,10,20,30,60,90,150,250,360 gun); kapanis >= son n kapanisin en yuksegi ise al;
iz suren stop = kanal ortasi, yalniz yukselir; kapanis stopun altindaysa cik. Agirlik = acik model orani. Kaldirac yok. Agirlik farki hedefin %20'sini gecince islem. Maliyet her yonde %0,15.
Uc surum, baska yok: R1 yalniz BTC; R2 yari BTC yari ETH; R3 o gune kadarki 30 gunluk hacme gore ilk 20 coin, 1/oynaklik (90 gun) agirlikli.
Donem: 2020-2023 bilgi; SINAV 2024-01..2026-11. Ayrica yayindan sonrasi 2025-05..2026-11 (en temiz kanit).
Kiyas: BTC alip bekle; ilk 20 esit agirlik.
SANAL BOTA KONUR (sanal para): sinavda net getiri > 0 VE cift maliyetle > 0 VE Sharpe BTC'den yuksek VE en buyuk dusus BTC'den kucuk.
  Birden cok gecerse: once sinav Sharpe'i degil, 2020-2023 Sharpe'i yuksek olan secilir.
GERCEK KANIT sayilir (ayri, daha zor): gunluk getiri blok bootstrap (30 gun) tek yonlu %98,33 alt siniri > 0. Saglanmazsa "kanitlanmadi" denir.
Hicbiri gecmezse bota konmaz, kullaniciya aynen soylenir.
# Ogrenen secim modeli: sonuclar gorulmeden yazildi (2 Ocak 2027)
Soru: taranan bilgi (fiyat, hacim, trend, gosterge) hangi coinin digerlerinden iyi gidecegini onceden soyluyor mu?
Evren: Binance spot USDT, kaldirilanlar dahil, o gune kadarki 30 gunluk hacme gore ilk 50. Maliyet her yonde %0,15.

## Aile A: coin siralama (gunluk mum)
Ozellikler yalniz t kapanisina kadarki veriden; her gun evren icinde siraya cevrilir. Hedef: sonraki 7 gunun getirisinin evren ici sirasi.
Model: A1 ridge, A2 LightGBM, A3 egitimsiz 30 gunluk momentum (kiyas). Her 3 ayda bir, yalniz gecmisle (7 gun bosluk) yeniden egitilir.
Portfoy: en iyi 5 coin esit, 7 gunde bir degisir; 7 baslangic gununun ortalamasi (esit 7 dilim). s0: hep yatirimda; s1: yatirim orani = BTC trend orani (trend botunun olcusu).
## Aile B: kirilim suzgeci (4 saatlik mum)
Paneldeki kirilim kurali (2R hedef). LightGBM, kirilimin hedefe ulasip ulasmayacagini ayni ozelliklerle ogrenir; 3 ayda bir yeniden egitim.
B1: tahmini gecmis egitim ortancasinin ustunde olanlar. B2: en iyi dortte bir.

## Karar
Secim donemi 2021-2023 (ileriye yuruyen tahmin). SINAV 2024-01..2026-11 bir kez, her aileden secimde en iyi bir surumle.
GECER (bota konur) ancak hepsi saglanirsa: sinavda net > 0; cift maliyetle > 0; BTC alip beklemekten yuksek net getiri; Sharpe BTC'den ve trend botundan yuksek;
  ayni evren ve ayni yatirim oraniyla RASTGELE coin secen 300 portfoyun en az %95'inden iyi (bilginin ise yaradiginin kaniti). Aile B icin: ortalama net R > 0 ve suzulmemis kirilimdan iyi.
Hic biri gecmezse kullaniciya aynen soylenir; ayar degistirilip ayni sinav tekrarlanmaz.

## Sinavdan ONCE yazildi: A ailesinden A2 s1 (secim Sharpe 1,75), B ailesinden B2 (secim ort +0,135 R) sinava giriyor.
# Secici bot, BTC ve ETH haric (kullanici istegi). Sonuclar gorulmeden yazildi (2 Ocak 2027)
A2 modeli AYNEN (yeniden egitilmez, ozellik eklenmez). BTC ve ETH secilemez. Alti surum, yalniz 2021-2023'te karsilastirilir:
 duzen: D = 7 dilim; T = tek portfoy, her gun bakilir, eldeki coin ilk 15'te kaldikca tutulur, cikanin yerine en iyisi alinir (5 coin)
 pay: b = BTC trend orani; k = her coinin KENDI trend orani; o = ikisinin ortalamasi
2021-2023 Sharpe'i en yuksek surum 2024-01..2026-11'de bir kez olculur. Sartlar OLCUT3 ile ayni (BTC'yi gecme dahil).
UYARI: bu donem ayni model icin ikinci kez goruluyor; sonuc ne olursa olsun tek temiz kanit canli yaristir ve kullaniciya boyle soylenir.

Sinavdan ONCE: secilen surum T b (Sharpe 1,94).
# Avci bot: 4 saatlik kirilimlari ogrenerek secen bot. Yeni (bosluksuz) veriyle; sonuclar gorulmeden yazildi (2 Ocak 2027)
Neden yeniden: eski 4s veride 164 coinde 3 gunden uzun bosluk vardi; gostergeler ve sonuclar bosluktan gecince bozuluyor. Kural ve model ayarlari AYNI kalir.
Degisen: tam gecmis; 'yas' ozelligi cikarilir (canlida uretilemez); surum F: + alici hacmi orani (1, 6, 42 mum) ve islem basina tutar. Kalan bosluklarda seri bolunur.
Surumler: {ozellik: eski, F} x {esik: egitim ortancasi, ust ceyrek}. Yalniz 2021-07..2023-12'de secilir: portfoy Sharpe'i en yuksek olan.
Portfoy: 1.000 USDT, ayni anda en cok 5 islem, her birine paranin beste biri; ayni anda fazla aday varsa tahmini yuksek olan; bir coinde tek islem; stop / 2R hedef / 48 mum. Maliyet her yonde %0,15.
SINAV 2024-01..2026-11:
 SANAL YARISA GIRER: net > 0 VE cift maliyetle > 0 VE ayni kirilimlardan rastgele secen 300 portfoyun en az %95'inden iyi.
 BASARILI denir: ayrica net getiri BTC alip beklemekten yuksek ve en buyuk dusus daha kucuk.
 Hicbiri saglanmazsa konmaz. Bu donem B2 icin bozuk veriyle bir kez goruldu; kullaniciya soylenir. Bundan sonra bu donemde yeni deneme yok.

Sinavdan ONCE: secilen surum F + ust ceyrek (portfoy Sharpe 0,70).
