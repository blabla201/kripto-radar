# Trend botu araştırması (1 Ocak 2027)

## Kırılım botu neden zarar etti?
Canlı karnede biten 2.402 kırılım sinyalinin %35'i kârlı. Hedef riskin 2 katı olduğundan maliyetsiz başabaş %33'tür; aradaki küçük farkı maliyet
(işlem başına ortalama 0,19 R) siler. 15 dakikalık sinyallerde geçmiş testi -0,16 R, canlı karne -0,17 R: sonuç şanssızlık değil, kuralın kendisi.

## Denenen kural
Zarattini, Pagani, Barbon, "Catching Crypto Trends" (Swiss Finance Institute 25-80, 2025). Ayrıntılar ikincil özetlerden alındı, makalenin tamamına erişilemedi.
9 Donchian ölçüsü (5-360 gün), kanal ortasını izleyen stop, pay = açık ölçü oranı. Bizim farkımız: kaldıraç ve oynaklık hedefi yok; pay %20'den az saptıysa işlem yapılmaz.
Ölçüt sonuçlardan önce yazıldı: sınavda (2024-01 - 2026-11) net ve iki kat maliyetle kâr, Sharpe Bitcoin'den yüksek, en büyük düşüş Bitcoin'den küçük.
Birden çok geçerse 2020-2023 Sharpe'ı yüksek olan seçilir. Her yönde %0,15 maliyet; ayar aranmadı, yalnız üç sürüm denendi.

| Sürüm | Net | İki kat maliyet | Sharpe | En büyük düşüş | 2020-2023 Sharpe | Sonuç |
|---|---|---|---|---|---|---|
| Yalnız BTC | +%36,6 | +%26,1 | 0,546 | -%24,8 | 1,17 | geçti |
| **Yarı BTC, yarı ETH** | +%27,0 | +%19,7 | 0,4530 | -%28,2 | 1,44 | geçti, seçildi |
| İlk 20 coin | -%9,1 | -%15,1 | -0,02 | -%35,6 | 1,11 | kaldı |
| Kıyas: BTC alıp bekle | +%34,9 | | 0,4527 | -%53,0 | 1,00 | |

## Sınırlar
- **Kârlılık kanıtlanmadı.** Yıllık ortalama getirinin alt sınırı -%20 (blok bootstrap, %98,3). En iyi 10 gün çıkınca sonuç -%29.
- Seçilen sürüm Bitcoin'den az kazandı ve Sharpe farkı yok denecek kadar küçük; üstünlüğü düşüşün yarı yarıya az olması.
- Bir yıllık 47 pencerenin %53'ü kârlı; en kötüsü -%20. Yıllar: 2024 +%38, 2025 -%1, 2026 -%7.
- 2024-2026 dönemi başka kurallar için daha önce görülmüştü; bu kuralın ayarları ise dışarıdan geldi. En temiz kanıt canlı sonuçtur.
- Canlı kod (`tarayici/trend.py`) aynı veride araştırma koduyla aynı 492 işlemi üretir.
