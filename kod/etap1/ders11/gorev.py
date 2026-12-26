class Gorev:
    """Kıyıdaki görev düğmeleri. Durumu biz değil, aracın cevabı değiştirir."""
    def __init__(self, gonder):
        self.gonder, self.durum = gonder, "HAZIR"

    def baslat(self, rota):
        if len(rota) < 3:
            raise ValueError("En az 3 nokta gerekli")
        self.gonder({"tur": "BAŞLAT", "rota": rota})
        self.durum = "CEVAP BEKLENİYOR"

    def iptal(self):
        self.gonder({"tur": "İPTAL"})
        self.durum = "İPTAL İSTENDİ"

    def cevap(self, mesaj):
        self.durum = mesaj["durum"]
