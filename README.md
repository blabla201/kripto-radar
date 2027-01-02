# Kripto Radar

Birden fazla borsanın USDT spot paritelerini tarar; alım, stop ve hedef seviyelerini iPhone'a uygun bir panelde gösterir.
**Emir göndermez, API anahtarı istemez.** Yatırım tavsiyesi değildir.

## Çalıştırma
Panel, sürekli açık bir bilgisayarda ya da sunucuda çalışır; iPhone yalnızca ekranıdır.

Docker ile: `docker compose up -d --build`

Docker'sız (Python 3.11 veya üstü):
```
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m tarayici
```

## iPhone'dan açma
1. Safari'de `http://SUNUCU-ADRESI:8080` adresine gidin. Bot evdeki bilgisayardaysa aynı Wi-Fi'da o bilgisayarın yerel IP adresini kullanın.
2. Paylaş > Ana Ekrana Ekle.

Panelde parola yoktur: adresi bilen herkes görebilir, ama içinde hesap ya da anahtar bulunmaz.

## Borsalar
OKX, KuCoin, Gate, MEXC, Binance, Bybit. Son ikisi bazı ülkelerdeki sunuculara kapalıdır; panel bunu yazar ve kalanlarla sürer.
Aynı coin, hacmi en yüksek olan borsada analiz edilir. Sabit coin'ler ve kaldıraçlı token'lar (BTC3L gibi), hisse token'ları ve ETH/BTC/SOL kopyaları (BETH, WBTC gibi) taranmaz.
1.000 USDT'lik alım fiyatı %0,3'ten çok kaydırıyorsa coin en fazla "Takip" olur ve karneye yazılmaz.

## Kurallar
| Sekme | Sinyal | Trend |
|---|---|---|
| Scalp (kısa vade) | 1 dk, 5 dk | 15 dk |
| Gün içi (kısa vade) | 15 dk, 1 saat | 4 saat |
| Swing (uzun vade: günler, haftalar) | 4 saat, günlük | günlük |

- **Alım:** trend yukarıyken, son 20 mumun zirvesi en az 1,5 kat hacimle aşılınca.
- **Stop:** son 10 mumun dibinin biraz altı; 1-3 ATR arası, en fazla %15.
- **Hedef 1 / 2:** stop mesafesinin 2 / 3 katı.
- Komisyon sonrası kazanç/risk oranı 1,2'nin altındaysa plan gösterilmez.
- **Puan** koşulların toplamıdır, kazanma olasılığı değildir. Puanın kendisi geçmişte sınanmadı; yalnızca alım kuralı sınandı.

## Grafik yorumu ve haberler
Karta dokununca RSI, MACD, Bollinger, ADX, ortalamalar, hacim akışı, destek/direnç ve grafik şekilleri yorumlanır; puana katılmaz.
OKX ve KuCoin duyuruları ile CoinDesk ve Cointelegraph başlıkları 10 dakikada bir çekilir. Analiz edildiği borsanın kaldıracağı coin aday olmaz.

## Geçmiş sonuçlar
`python -m tarayici test` 12 büyük coinde kuralı ölçer (Kasım 2026'ya kadar):

| Dilim | İşlem | Kârlı | İşlem başına ortalama (R) |
|---|---|---|---|
| 1 dk | 55 | %33 | -0,30 |
| 5 dk | 1055 | %34 | -0,23 |
| 15 dk | 482 | %38 | -0,16 |
| 1 saat | 2385 | %39 | -0,04 |
| 4 saat* | 2074 | %34 | -0,10 |
| Günlük* | 75 | %47 | +0,32 |

\* 2024'ten beri, her gün en hacimli 50 coin, borsadan kaldırılanlar dahil. Ayrıntı: `docs/kural-arastirmasi.md`.

R, işlemde riske atılan tutardır. Günlük dışında kural para kaybettirmiştir; günlükte örnek az, 2026 sonucu eksidir.

## Sanal cüzdan
Karttaki "Sanal al", 1.000 sanal USDT ile kendi seçimini denemeni sağlar; borsaya emir gitmez. Stop ve Hedef 1 yaklaşık 2 dakikada bir denetlenir.
Cüzdan, tarayıcının ürettiği gizli kodla tanınır ve `karne.db` içinde durur (`tarayici/cuzdan.py`).

## Sanal botlar
Üç bot yarışır; her birinin 1.000 sanal USDT'si vardır ve borsaya emir göndermezler.

**Trend botu** 1.000 sanal USDT'yi günde bir kez Bitcoin, Ethereum ve nakit arasında böler (`tarayici/trend.py`): 9 trend ölçüsünün kaçı yukarıysa payı o kadardır.
Sonuç, aynı anda Bitcoin alıp beklemekle karşılaştırılır. Borsaya emir gitmez. Kuralın geçmiş sınavı ve sınırları: `docs/trend-arastirmasi.md`.

**Seçici bot** her gün Binance'te en çok işlem gören 50 coini öğrenilmiş bir modelle sıralar, 5'ini tutar; Bitcoin ve Ethereum almaz (`tarayici/secici.py`).
Geçmiş sınavını geçemedi (+%3), yalnız denemek için yarışıyor: `docs/ogrenen-model-arastirmasi.md`.

**Sıkışma botu** aynı 50 coinden, uzun süre dar aralıkta kalıp artan hacimle yukarı kırılanı alır ve yükselen stopla çıkar; Bitcoin ve Ethereum almaz (`tarayici/sikisma.py`).
Geçmiş sınavı +%15, Bitcoin alıp beklemenin altında: `docs/fikir-defteri.md` (F-14).

Kırılım sinyallerini alan ilk bot 1 Ocak 2027'de durduruldu; sonucu panelde durur (`tarayici/bot.py`).

## Deneysel sinyaller
Kısa vadeli (1 dk - 1 saat) sinyaller panelde "Deneysel" işaretlidir ve yeşil gösterilmez; Karne ortalamaları kutuda yazar.

## Listeler
Sinyaller dışında Favoriler (telefonda saklanır), Popüler (24 saatlik hacim), Yükselen ve Düşen listeleri vardır.
Üstteki kart bütün kayıtların özetini, Karne sekmesindeki takvim biten işlemleri gün gün gösterir.

## Karne
Panelin Karne sekmesi, günlük hacmi $1 milyonun üstündeki her kırılım sinyalini ilk görüldüğü anki fiyattan kaydeder ve
stop, Hedef 1 ya da 48 mum sonunda kapatır. Kayıtlar `state/karne.db` dosyasındadır; `KAYIT_KLASORU` ile değiştirilir.
Railway'de kayıtların silinmemesi için servise `/data` yolunda bir Volume bağlayın.

## Testler
`pip install pytest && python -m pytest`
