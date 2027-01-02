# Öğrenen model araştırması (2 Ocak 2027)

Soru: taranan bilgi (fiyat, hacim, trend, göstergeler, alıcı baskısı) ile coin seçen bir bot, maliyetten sonra Bitcoin alıp beklemeyi geçer mi?
**Geçen sürüm yok.** İkinci sıradaki (BTC ve ETH almayan) yine de kullanıcının isteğiyle 2 Ocak 2027'de "Seçici bot" adıyla, sanal parayla canlı yarışa kondu. Ölçütler her denemeden önce yazıldı (`arastirma/OLCUTLER.md`).

Evren: her gün, o güne kadarki hacme göre ilk 50 coin, kaldırılanlar dahil. Her yönde %0,15 maliyet. Model 3 ayda bir yalnız geçmişle yeniden eğitildi.
Ayarlar 2021-2023'te seçildi, sınav 2024-01 - 2026-11.

| Bot | 2021-2023 | Sınav | En büyük düşüş | Rastgele seçimin ortancası | Sonuç |
|---|---|---|---|---|---|
| Coin sıralayan (BTC ve ETH seçilebilir) | +%508 | +%34 | -%31 | -%72 | kaldı (BTC'yi geçemedi) |
| Coin sıralayan (BTC ve ETH hariç, her gün karar) | +%774 | +%3 | -%42 | -%57 | kaldı |
| 4 saatlik kırılımları seçen | +%43* | -%29 | -%52 | -%78 | kaldı |
| Kıyas: BTC alıp bekle | +%44 | +%35 | -%53 | | |
| Kıyas: trend botu (canlıda) | | +%27 | -%28 | | |

\* 2021-07'den itibaren.

- Modeller rastgele seçimden belirgin iyi: bilgi işe yarıyor. Öğrendikleri asıl şey, çok oynak ve yeni parlamış coinlerden uzak durmak.
- İlk 50 coinin eşit ağırlıklı sepeti bu dönemde çok değer yitirdi; yalnız yükselişten kazanan (spot) bir seçici bunu telafi edemedi.
- 2021-2023 sonuçlarının sınavda çökmesi, geçmişe uydurulmuş sonuçlara neden güvenilmeyeceğini gösterir.
- Sınav dönemi artık dört kez görüldü. Aynı dönemde yeni deneme geçerli kanıt sayılmaz; sıradaki temiz kanıt canlı sonuçtur.
- Önceki 4 saatlik veride 164 coinde 3 günden uzun boşluk vardı. Eksiksiz veriyle ham kırılım -0,101 R; önceki -0,096 R değeri pratikte değişmedi.

## Canlıdaki Seçici bot

- Kod `tarayici/secici.py`, model `tarayici/secici_model.json`. Model aynı ayarlarla, 23 Kasım 2026'ya kadarki bütün veriyle bir kez eğitildi (`arastirma/son.py`) ve sabitlendi; yarış sürerken değiştirilmez.
- Eşlik denetimi: 24 ayrı günde canlı kod ile araştırma kodu aynı ilk 5 coini ve aynı Bitcoin trend oranını verdi.
- Yarış üç çizgidir: seçici bot, trend botu, Bitcoin alıp bekleme. Üçü de seçicinin başladığı andan ölçülür.
