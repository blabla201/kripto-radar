# Fikir defteri

Denenen her fikir burada durur ki aynı kötü fikir ikinci kez denenmesin. Yeni bir fikir önce buraya bakılarak seçilir, ölçütü sonuç görülmeden yazılır.
Ortak koşullar: spot, kaldıraç yok, her yönde %0,15 maliyet, borsadan kaldırılan coinler dahil. Kıyas: Bitcoin alıp bekleme 2021-2023 +%44, 2024-01 - 2026-11 +%35 (en büyük düşüş %53).

| No | Fikir | 2021-2023 | 2024 - 2026-11 | Durum |
|---|---|---|---|---|
| F-01 | 15 dk / 1 saat kırılımı, 2R hedef | | canlıda yaklaşık 2.500 sinyal, ort. -0,15 R | öldü |
| F-02 | Kırılım ve düşüşte alım kuralları (28 kural, `kural-arastirmasi.md`) | | hiçbiri geçmedi | öldü |
| F-03 | BTC + ETH, 9 trend ölçüsü (`trend-arastirmasi.md`) | | +%27, düşüş %28 | canlı yarışta |
| F-04 | Aynı trend kuralı, ilk 20 coin | | -%9 | öldü |
| F-05 | Öğrenen model, 50 coinden 5'i (`ogrenen-model-arastirmasi.md`) | +%508 | +%34 | kaldı, BTC'yi geçemedi |
| F-06 | F-05, BTC ve ETH yasak | +%774 | +%3 | kaldı, istek üzerine canlı yarışta |
| F-07 | 4 saatlik kırılımları modelle süzmek | +%43 (2021-07'den) | -%29 | öldü |
| F-08 | Videodaki kural (EMA50 + RSI 30 + MACD), yalnız BTC | +%2, 3 işlem | %0, 3 işlem | öldü, neredeyse hiç işlem yapmıyor |
| F-09 | F-08, 50 coin | -%15 | -%8, 94 işlem | öldü |
| F-10 | SMA200 üstü al, SMA20 altı sat, 2,5 ATR stop, yalnız BTC | %0 | +%3, 39 işlem | öldü |
| F-11 | F-10, 50 coin | +%233 | -%51 | öldü |
| F-12 | En güçlü 3 coin, haftalık | -%84 | -%100'e yakın | öldü |
| F-13 | 55 gün zirvesi, 3 ATR izleyen stop | +%108 | -%3 | öldü |
| F-14 | Sıkışma sonrası hacimli kırılım, 3 ATR izleyen stop | +%45 | +%21, 218 işlem, düşüş %44 | 7 elemenin 6'sı; BTC'yi geçemedi. BTC ve ETH'siz sürümü istek üzerine canlı yarışta |
| F-15 | Tasfiye fitilinden alım, 4 saat | -%5 | +%1, 171 işlem | öldü, kazanç maliyete ancak yetiyor |
| F-16 | Fonlaması en düşük 5 coin, haftalık | +%67 | -%83 | öldü |
| F-17 | Trend botuna "%10 düşünce 30 gün dur" sınırı | | 2021-2026 toplamı +%213'ten +%63'e indi, düşüş azalmadı | eklenmedi |
| F-18 | En çok kazanan 50 hesabın aldığı coinleri almak (Hyperliquid) | veri yok | 2025-01 - 2026-11: -%0,1, 91 işlem, düşüş %28 | öldü, 7 elemenin 2'si; rastgele hesapları taklit etmekten farksız |

Denenmedi: açık pozisyon farkı, borsalar arası fiyat farkı, takvim olayları.

Notlar:
- F-08 - F-16 kullanıcının gönderdiği video ve görsellerden; her biri kaynaktaki kuralla bir kez denendi, ayar aranmadı. Ölçütler: `arastirma/OLCUTLER.md`, kod: `arastirma/fikir*.py`.
- F-14'ün kazancı birkaç büyük işlemden geliyor: işlemlerin ortancası -%6,7; en iyi 10 işlem çıkarılınca ortalama -%3,2. 2021, 2022 ve 2025 zararda.
- Canlıdaki Sıkışma botu (`tarayici/sikisma.py`) F-14'ün BTC ve ETH almayan hâlidir. Canlı kod 2024-01 - 2026-11 üzerinde gün gün yeniden oynatıldı: 218 alım, +%15, düşüş %45, çift maliyetle +%11.
  Araştırma testi aynı sürüme +%19 demişti; fark, testin nakit yetmediği için alınmamış işlemleri de açık sayıp 6 yeni sinyali atlamasından geliyor. Geçerli rakam +%15'tir.
  Aynı gün gelen sinyallerin sırası sonucu +%11 ile +%26 arasında oynatıyor (araştırma testiyle).
- Aynı 2024-2026 dönemine çok kez bakıldı. Bu dönemde iyi çıkan yeni bir fikir tek başına kanıt sayılmaz; kanıt canlı sonuçtur.
- F-18 (Liquid uygulamasındaki "kazananları kopyala" fikri; uygulamanın altyapısı olan Hyperliquid'in açık verisiyle). Hacmi 10 milyon doları geçen 49.170 hesaptan rastgele 1.100'ü; batanlar dahil.
  - Süreklilik: son 90 günde en çok kazanan 50 hesabın %48'i sonraki ay kârda; bütün hesaplarda %46, en çok kaybeden 50'de %46. Geçmiş kârla sonraki ayın kârı arasında ilişki yok (sıra korelasyonu -0,04).
  - Taklit: -%0,1; çift maliyetle -%2,7 (2025 -%8, 2026 +%9). Aynı dönemde Bitcoin -%36, 50 coinlik sepet -%89. Bu ikisinden iyi görünmesi paranın %89'unun nakitte durmasından; seçimden değil.
  - Rastgele hesapları taklit eden denemelerin ancak yarısından iyi (%48; aynı hesap iki kez sayılmadan ve daha geniş havuzla %50).
  - Yeni açılan alımlardan 1 / 3 / 7 gün sonra, evren ortalamasına göre: en çok kazananlar +%0,0 / +%0,7 / +%1,1; rastgele hesaplar +%0,3 / +%0,7 / +%1,7. Kazananlarınki daha iyi değil, farklar şans sınırında.
  - Elemeler: BTC'yi ve sepeti geçti; net kâr, rastgeleyi geçme, çift maliyet, komşular (6'nın 2'si artıda) ve 200 işlem şartlarını geçemedi.
  - Ayara aşırı duyarlı: "en az 3 hesap" yerine 2 denince +%21, 1 denince -%71. Sonuç görüldükten sonra bakıldı, kanıt sayılmaz.
  - Zaaflar: 50 hesabın ortalama 21'i izlenebildi (kalanı çok hızlı işlem yapıyor, kopyalanamaz); 100 hesaplı komşuda kayıtlar eksik; kontrol grubu 150 yazılmıştı, 250 indirildi; 10 milyon dolar hacme ulaşmadan batanlar listede yok.
