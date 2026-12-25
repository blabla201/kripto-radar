# Kural araştırması (Aralık 2026)

Ölçüt ve finalistler, 2024-2026 sonuçlarına bakılmadan önce yazıldı. **Hiçbir kural sınavı geçemedi**, panele yeni kural eklenmedi.

## Yöntem
- Binance spot USDT arşivi, borsadan kaldırılan coinler dahil. Her gün, o güne kadarki 30 günlük hacme göre ilk 50 coin.
- Seçim 2020-2023, sınav 2024-01 - 2026-11 (bir kez). Giriş sonraki açılışta, aynı mumda stop önce, her yönde %0,15 maliyet.
- 28 kural ve 2 kontrol, günlük ve 4 saatlik: kırılım, izleyen stoplu trend, düşüşte alım; her biri BTC trend süzgeciyle ve süzgeçsiz.
- Geçme koşulu: en az 100 işlem; ortalama, düzeltilmiş alt sınır, iki yarı ve iki kat maliyet artıda; aynı süzgeçli rastgele alımdan iyi.
  Rastgele alım koşulu seçim döneminden sonra, sınavdan önce eklendi.

## Sınav sonucu (R, işlem başına ortalama net)
| Kural | İşlem | Kârlı | Ortalama | Alt sınır | Sonuç |
|---|---|---|---|---|---|
| Günlük, 55 mum zirvesi, 3,5 ATR izleyen stop, BTC süzgeci | 302 | %29 | -0,04 | -0,38 | kaldı |
| 4 saat, 100 mum zirvesi, 5 ATR izleyen stop, BTC süzgeci | 902 | %32 | +0,10 | -0,27 | kaldı |
| 4 saat, paneldeki kural + BTC süzgeci | 1457 | %34 | -0,08 | -0,34 | kaldı |
| Bilgi: paneldeki kural, 4 saat | 2074 | %34 | -0,10 | -0,25 | |
| Bilgi: paneldeki kural, günlük | 75 | %47 | +0,32 | -0,22 | örnek az |
| Kontrol: rastgele alım, günlük / 4 saat | 598 / 3812 | %27 / %29 | -0,02 / -0,04 | | |

2020-2023'te rastgele alım bile kârlıydı (günlük +0,54 R): o dönemin kârı kuraldan çok piyasadan geliyordu.
Sınav verisi artık görüldü; bu kuralların ayarlarını değiştirip aynı dönemde yeniden sınamak geçerli kanıt olmaz.

## 1 saatlik ek deneme
Aynı 28 kural, 2 kontrol, evren ve maliyetle. Şart sonuçtan önce yazıldı: seçim döneminde (2020-2023) ortalama ve %95 alt sınır artıda,
aynı süzgeçli rastgele alımdan iyi. **Hiçbir kural şartı sağlamadı**, bu yüzden 2024-2026 sınavı yapılmadı.

| Kural (BTC süzgeciyle, 2020-2023) | İşlem | Kârlı | Ortalama R | Alt sınır | Maliyetsiz ortalama |
|---|---|---|---|---|---|
| 20 mum zirvesi, 5 ATR izleyen stop | 7719 | %33 | +0,05 | -0,03 | +0,10 |
| Düşüşte alım, RSI(2) < 5 | 8887 | %64 | +0,01 | -0,01 | +0,07 |
| 20 mum kırılımı, 2R hedef (paneldekine benzer) | 9395 | %39 | -0,02 | -0,08 | +0,05 |
| Kontrol: rastgele alım | 19784 | %35 | -0,02 | -0,06 | +0,04 |

## Grafik şekilleri
`tarayici/sekil.py` şekilleri 2020-2026 verisinde, ilk 50 coinde arandı. Şekilden 24 mum sonra fiyatın yükselmiş olma oranı:

| Şekil | 1 saat | 4 saat |
|---|---|---|
| Sıradan an | %48 | %46 |
| Yükselen üçgen | %45 | %44 |
| Boğa bayrağı | %45 | %47 |
| Çift dip (boyun aşıldı) | %45 | %45 |
| Ters omuz baş omuz (boyun aşıldı) | %46 | %45 |
| Çift tepe (boyun kırıldı) | %52 | %46 |
| Omuz baş omuz (boyun kırıldı) | %47 | %48 |
| Alçalan üçgen | %47 | %41 |
| Daralan üçgen | %49 | %40 |

"Yükseliş" şekillerinin yükselişi öngördüğüne dair kanıt yok. Bu yüzden şekiller ve göstergeler panelde bilgi olarak durur, puanı ve sinyali etkilemez.
