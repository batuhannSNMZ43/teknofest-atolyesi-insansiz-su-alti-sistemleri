"""Derste gösterilen üç hata: (düzgün hali, hatalı hali). Kayıtlarda bu sürümler gerçekten çalıştırılır."""
DONUK = ("""        soket.setblocking(False)

    def oku(self):
        gelen = []
        while True:
            try:
                paket = coz(self.soket.recv(256))
            except BlockingIOError:
                return gelen
            if paket:
                gelen.append(paket)
""", """
    def oku(self):
        paket = coz(self.soket.recv(256))
        return [paket] if paket else []
""")
TEKRAR = ("""            uzak = max(abs(x - kx), abs(y - ky))
            if uzak <= 2 and self.icinde != no:
                self.icinde = no
                return f"{no}. kareye girdi"
            if uzak > 2.5 and self.icinde == no:
                self.icinde = None
""", """            uzak = max(abs(x - kx), abs(y - ky))
            if uzak <= 2:
                return f"{no}. kareye girdi"
""")
GECIK = ("""        self.kare = None

    def geldi(self, kare):
        self.kare = kare

    def al(self):
        kare, self.kare = self.kare, None
        return kare
""", """        self.kuyruk = []

    def geldi(self, kare):
        self.kuyruk.append(kare)

    def al(self):
        if self.kuyruk:
            return self.kuyruk.pop(0)
""")
