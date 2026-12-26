"""Derste gösterilen hata: (düzgün hali, hatalı hali). Kayıtta bu sürüm gerçekten çalıştırılır."""
IKI_SURUCU = ('''        self.mod, self.hedef = "KAPALI", 0

    def sec(self, mod, hedef):
        self.mod, self.hedef = mod, hedef

    def komut(self, d, dip):
        if self.mod == "KAPALI":
            return 0
        if self.mod == "DERİNLİK":
            return derinlik_tut(self.hedef, d)
        return derinlik_tut(dip - self.hedef, d)
''', '''        self.acik = {}

    def sec(self, mod, hedef):
        self.acik[mod] = hedef

    def komut(self, d, dip):
        toplam = 0
        if "DERİNLİK" in self.acik:
            toplam += derinlik_tut(self.acik["DERİNLİK"], d)
        if "İRTİFA" in self.acik:
            toplam += derinlik_tut(dip - self.acik["İRTİFA"], d)
        return toplam
''')
