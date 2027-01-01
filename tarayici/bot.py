"""İlk sanal bot: 31 Aralık 2026 - 1 Ocak 2027 arasında kırılım sinyallerini aldı ve durduruldu.

Yeni alım yapmaz. Açık kalan işlemi stop ya da Hedef 1'de kapanır; sonucu silinmeden gösterilir. Yerine trend botu geçti (trend.py).
"""
NO = "bot"  # telefon cüzdanları sha256 özetiyle durur; bu ada hiçbir kodla ulaşılamaz


class Bot:
    def __init__(self, cuzdan):
        self.c = cuzdan

    def rapor(self, fiyat_al):
        """Hiç çalışmadıysa None."""
        return self.c.durum(NO, fiyat_al) if self.c.db.execute("SELECT 1 FROM cuzdan WHERE id=?", [NO]).fetchone() else None
