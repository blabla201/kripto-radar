# Spot fırsat tarayıcısı: tasarım

## Kullanıcının istedikleri
- Yalnızca spot; birden fazla borsadan herkese açık veri; USDT paritelerinin tamamı.
- 1, 5, 15 dk, 1 sa, 4 sa ve günlük analiz; scalp, gün içi, swing ayrı.
- Alım, stop ve hedef seviyeleri hesaplanır ve gösterilir.
- Otomatik emir yok. iPhone'dan kullanılan web paneli.

## Kararlar (geliştirici; değiştirilebilir)
- Emir gönderen kod ve API anahtarı hiç yok.
- Aynı coin en yüksek hacimli borsasında analiz edilir. Fiyatı %3'ten fazla ayrışan
  aynı adlı coin ayrı coin sayılır.
- 15 dk mumu 5 dk'dan, 4 sa mumu 1 sa'ten birleştirilir (istek sayısını azaltır).
- Scalp: 1/5 dk sinyal, 15 dk trend. Gün içi: 15 dk/1 sa, 4 sa trend. Swing: 4 sa/günlük, günlük trend.
- Yalnızca yükseliş yönü (spot). Stop son dibin altı, 1-3 ATR arası. Hedefler 2R ve 3R.
- Komisyon ve kayma sonrası kazanç/risk oranı 1,2'nin altındaysa gösterilmez.
- Kaldıraçlı token'lar ve sabit coin'ler taranmaz.

## Yaklaşımlar
1. Sunucuda sürekli tarama + web paneli (seçilen): telefon kapalıyken de tarar.
2. Yalnızca telefonda çalışan sayfa: sunucu istemez, ama iOS arka planda durdurur.
3. Hazır tarayıcı servisleri: kurulumsuz, ama kurallar denetlenemez.
