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
# Kullanicinin gonderdigi malzemedeki stratejiler (2 Ocak 2027). Sonuclar gorulmeden yazildi; ayar aranmaz, her fikir kaynaktaki kuralla bir kez denenir.
Veri: gunluk Binance, kaldirilanlar dahil, her gun onceki 30 gunun hacmine gore ilk 50 coin. Karar kapanista, alim ertesi acilista, stop gun ici. Maliyet her yonde %0,15. Yalniz spot, kaldirac ve aciga satis yok.
V  (video) ADX14>25 ve EMA50>EMA200: son 10 gunde EMA50'ye geri cekilme (dip <= EMA50*1,02), RSI14'un 30'u yukari kesmesi ve MACD yukari kesisimi tamamlaninca al; cikis: yarisi 1,5R, kalan 3xATR izleyen stop ya da EMA20 alti kapanis. ADX<20: RSI14<30 iken al, RSI14>70'te sat. Stop min(10 gunun dibi, giris-2,5 ATR). Risk %1, islem en cok paranin %30'u.
   V1 yalniz BTC (videodaki gibi), V50 ilk 50 coin.
S  (slayt) kapanis>SMA200, kapanis>SMA20, RSI14<70 al; kapanis<SMA20 sat; stop 2,5 ATR; risk %1, islem en cok %5. S1 yalniz BTC (islem siniri %100), S50 ilk 50.
M  (istem) 30 gunluk en guclu 3 coin, haftada bir yenilenir.
K  (istem) 55 gunun zirvesini kirinca al, 3xATR izleyen stop, risk %1, en cok %20.
B  (istem) sikisma: Bollinger genisligi son 120 gunun en dar %10'unda iken (son 5 gun) ust bant kirilimi, hacim > 1,5x 20 gun ort.; 3xATR izleyen stop.
L  (istem) tasfiye fitili, 4 saatlik mum: dip, acilistan en az 3 ATR asagida, hacim 42 mum ort. 3 katindan cok, kapanis mumun alt yarisinin ustunde; ertesi acilista al, stop fitilin dibi, 6 mum sonra sat.
F  (istem) fonlama: 7 gunluk ortalama fonlamasi en dusuk (en negatif) 5 coin, haftada bir yenilenir; para Bitcoin trend oraninda yatirilir. (Aciga satis olmadigindan yuksek fonlama yalniz "alma" demektir.)
Denenmeyenler: acik pozisyon farki (gecmisi yalniz gunluk dosyalarda), borsalar arasi fark ve takvim olaylari (gunluk veriyle olculemez).
7 ELEME (istemdeki tablo), 2024-01..2026-11: 1 gerekce yazili; 2 cift maliyetle net>0; 3 hem 2021-2023 hem 2024-2026 net>0; 4 komsu ayarlarin (ana sureler x0,75 ve x1,25) ikisi de net>0;
 5 sans: islemlerin sirasi karistirilinca en kotu %5'te dusus < %35; 6 net getiri BTC al-bekle'den yuksek ve ayni cikisli rastgele girislerin %95'inden iyi; 7 en az 100 islem (V1, S1 icin 50).
Yedisini de gecen canli yarisa aday olur. Bu donem daha once goruldu; gecen cikarsa bile tek temiz kanit canli yaristir.
ZARAR SINIRI (slayt): canlidaki trend kuralina "zirveden %10 duserse 30 gun nakitte bekle" eklenirse 2021-2026 sonucu ne olur? Yalniz bilgi icin.

Duzeltme (sonuclar goruldukten sonra): 5. elemenin kodunda pay ve payda farkli karistirmalardan geliyordu; tek karistirmaya cevrildi. Olcut degismedi.

## Sikisma botu canliya girmeden once (2 Ocak 2027, sonuc gorulmeden karar)
BTC ve ETH haric tutulacak (kullanici istegi); sonuc ne cikarsa ciksin panelde bu surumun rakami yazilacak. Ayni gun sirasi: testteki gibi alfabe; rastgele siralarla araligi da raporlanir.

# F-18: en cok kazanan hesaplarin alimlari (Hyperliquid, 2 Ocak 2027, veri gorulmeden yazildi)
Soru: O GUNE KADAR en cok kazanmis hesaplarin aldigi coinleri spotta almak, komisyon sonrasi ise yariyor mu?
Veri: acik lider listesi + hesap basina kar gecmisi (portfolio) + islemler (userFillsByTime, hesap basina son 10.000 islem). Fiyat: Binance gunluk mumlar. BTC ve ETH alinmaz (kullanici istegi). Yalniz LONG taklit edilir (spot).
Hesap havuzu: listede hesap degeri >= 10.000 USD ve tum zaman hacmi/hesap degeri piyasa yapici olmayanlar (30 gunluk hacim <= 200 x hesap degeri).
 ONEMLI: bugunku listeden secmek geriye bakmaktir. Bu yuzden secim her ay, o tarihe kadarki karla yapilir; kontrol grubu ayni havuzdan rastgele hesaplardir.
Ana kural (tek, sabit): her ay basi, son 90 gun kari en yuksek 50 hesap (o gun hesap degeri >= 10.000). Her gun 00:00 UTC: bu hesaplardan kacinin net long oldugu sayilir; en cok hesabin longda oldugu 5 coin (en az 3 hesap; Binance 50 coin evreni) esit agirlik, %20'ser, kalani nakit. Alis ertesi acilis, maliyet 0.15%/yon.
Yan soru 1 (sureklilik): ay t'de en iyi %10 hesap, ay t+1'de ortancanin ustunde mi? Sira korelasyonu.
Yan soru 2 (olay): secili hesap bir coinde SIFIRDAN long actiginda 1/3/7 gun sonraki getiri, ayni gun evren ortalamasina gore; rastgele hesaplarin acislariyla karsilastirilir.
Elemeler: (1) net kar > 0 (2) BTC tutmaktan iyi (3) rastgele 50 hesabi taklit eden 200 denemenin %95'inden iyi (4) evren esit agirliktan iyi (5) cift maliyette > 0 (6) komsular (25/100 hesap, 30/180 gun, 3/10 coin) cogunlukla > 0 (7) en az 12 ay veri ve 200 islem.
Bilinen zaaflar: batan hesaplar listeden dusmus olabilir (sonuc oldugundan IYI gorunur); cok islem yapan hesabin eski islemleri alinamaz (bu hesap o aylarda sayilmaz, oran raporlanir).

## Degisiklik (2 Ocak 2027, yalniz liste ozeti goruldu, hicbir sonuc gorulmedi)
- "Bugunku degeri >= 10.000" sarti KALDIRILDI: batanlari bastan eler. Liste, tum zaman hacmi >= 10 milyon USD olan herkesi tutuyor; 49.170 hesabin 24.145'inde simdi 100 USD'den az var. Yani batanlar listede.
- Havuz, sonuca bakmadan rastgele ornek: hacmi 100 milyon - 3 milyar olanlardan 800, 10 - 100 milyon olanlardan 300 hesap (tohum 7). "En iyi 50" bu ornegin en iyi 50'sidir, butun sitenin degil.
- Hesabin o gunku degeri >= 10.000 USD sarti gecmis degerden (accountValueHistory) bakilir. Piyasa yapici sarti kaldirildi; ayda 2.000'den cok islem yapan hesap kopyalanamaz sayilir ve sayima girmez.
- Kontrol: ayni havuzdan 150 rastgele hesap (tohum 8).
- Kalan zaaf: 10 milyon hacme hic ulasamadan batanlar listede yok.
- Kar gecmisi seyrek noktali (hesap basina ~80 nokta). Secimde yalniz o tarihten ONCEKI son nokta kullanilir, ara deger uydurulmaz (gelecege bakmamak icin). Sonraki ayin kari da ayni noktadan baslar.
- Toz pozisyonlar sayilmaz: net long en az 1.000 USD. Arka arkaya 2.000 islemi 30 gunden kisa surede yapan hesap kopyalanamaz sayilir.
