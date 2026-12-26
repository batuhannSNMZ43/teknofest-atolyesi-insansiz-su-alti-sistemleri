![Kendi dalan, arayan, bulan araç](gorsel/kapak.png)

<sub>Görsel Claude ile oluşturuldu.</sub>

# TEKNOFEST Atölyesi: İnsansız Su Altı Sistemleri

Kendi başına dalan, bir nesneyi kamerayla arayıp bulan, yerini kaydeden ve başladığı yere dönen bir su altı aracının bütün yazılımı. YouTube derslerinde adım adım yazdık; burada hepsi bir arada, denenmiş halde duruyor.

- 🐍 **Python:** simülasyon, karar veren kod, komuta ekranı
- 🔌 **STM32 (C):** algılayıcılar, altı motor, güvenlik
- 👁️ **YOLO:** nesne bulma; kendi modelini eğit ya da hazırını koy
- 🧵 **Kablolama:** hangi kablo hangi bacağa, şemalarla

[Hemen dene](#hemen-dene) · [Dersler](#dersler) · [Nasıl çalışıyor?](#nasıl-çalışıyor) · [Kablolama](kod/etap1/firmware/README.md) · [Kendi modelini koy](kod/yolo/README.md) · [Gerçek araçta](#gerçek-araçta)

![Araç dalıyor, objeyi arıyor, buluyor ve dönüyor](gorsel/gorev.webp)

<sub>Görsel Claude ile oluşturuldu.</sub>

*Görevin tamamı, hızlandırılmış. Sağ altta aracın kendi kamerası var; yeşil çerçeveyi yapay zekâ çiziyor.*

> **Bilmen gerekenler:** Kod simülasyonda, STM32 programı da emülatördeki kartta denendi. Gerçek bir araçta ve suda **denenmedi**. Bu depo TEKNOFEST'in resmî yayını değildir; kurallar için yarışmanın kendi belgelerini oku.

## Hemen dene

Python 3.10 ya da daha yenisi ve Google Chrome gerekir (aracın kamera görüntüsünü Chrome çizer).

**1. İndir.** Sayfanın üstündeki yeşil **Code** düğmesi, sonra **Download ZIP**. Ya da:

```
git clone https://github.com/batuhannSNMZ43/teknofest-atolyesi-insansiz-su-alti-sistemleri.git
```

**2. Klasöre gir, paketleri kur.**

```
cd teknofest-atolyesi-insansiz-su-alti-sistemleri
pip install -r requirements.txt
```

**3. Aracı suya bırak.** Bir dakika kadar sürer, sonra görev adım adım yazılır.

```
cd kod/etap1/ders14
python tam_gorev.py
```

```
[0:36] Objeyi gördüm, yaklaşıyorum
[0:56] Objenin yeri belli, GPS için yüzeye çıkıyorum
...
[2:06] Görev tamam
```

**4. Objeyi başka yere koy, yine bulacak mı?** `python tam_gorev.py --obje 28 16`

**5. Sürüşünü izle.** Yukarıdaki hareketli resmin aynısını kendi sürüşünden çıkar:

```
cd ../../sim
python izle.py ../../build/ders14/sim_tam.jsonl
```

## Klasörler

| Klasör | İçinde ne var |
|---|---|
| `kod/etap1/ders01` ... `ders13` | Her dersin kodu ve testleri |
| `kod/etap1/ders14` | Bütün derslerin birleştiği son hal: `kaptan.py` (karar veren kod), `jetson.py` (gerçek araçtaki ana program) |
| `kod/etap1/firmware` | STM32 programları ve [kablolama şemaları](kod/etap1/firmware/README.md) |
| `kod/yolo` | [Nesne tespiti: kendi modelini eğit ya da koy](kod/yolo/README.md) |
| `kod/sim` | Su altı aracının simülasyonu ve sürüşü resme çeviren `izle.py` |
| `hazir/arac_kart.bin` | Derleyici kurmadan karta atabileceğin hazır program |

## Dersler

| Ders | Konu | Çalıştır (dersin klasöründe) | Video |
|---|---|---|---|
| 1 | Görev bütçesi ve ilk dalış | `python ilk_dalis.py` | [izle](https://youtu.be/etSeWOAXOso) |
| 2 | Kart ile bilgisayar arasındaki veri hattı | `python canli.py` * | [izle](https://youtu.be/0vHh2YbaOaA) |
| 3 | Pusula ve kalibrasyon | `python deneme.py once` | [izle](https://youtu.be/g3xWPaKmFzE) |
| 4 | Yönü tutmak: PID | `python donus.py pd` | [izle](https://youtu.be/PE7XUPXfFy0) |
| 5 | Dipten sabit yükseklik: sonar ve filtre | `python ucus.py` | [izle](https://youtu.be/TsRtt6Hr8vE) |
| 6 | Dört motorla yana kayma | `python kayma.py` | [izle](https://youtu.be/NQYEksBQx8k) |
| 7 | Güvenlik: donan bilgisayar, su alarmı | `python baglanti.py bekcili` | [izle](https://youtu.be/7Bw8ZXdV-9I) |
| 8 | GPS'siz konum hesabı | `python kaybol.py` | [izle](https://youtu.be/_4FgwScBOgU) |
| 9 | Görev yöneticisi | `python gorev_sur.py tam` | [izle](https://youtu.be/Nq9Udk3Yp_w) |
| 10 | Kamera ve yapay zekâ ile nesne bulma | `python ara.py kararli` | yakında |
| 11 | Haritalı komuta ekranı | `python komuta.py` | yakında |
| 12 | Canlı veri ekranı | `python ekran.py` | yakında |
| 13 | Kabiliyet videosu provası | `python prova.py son` | yakında |
| 14 | Hepsi bir arada | `python tam_gorev.py` ya da kartla: `python tam_gorev_kart.py` * | yakında |

\* STM32'yi emülatörde çalıştırır; ARM derleyicisi ve Renode gerekir.

## Kurulum

1. **Python paketleri:** `pip install -r requirements.txt`
2. **STM32 programını kendin derlemek için:** [Arm GNU Toolchain](https://developer.arm.com/downloads/-/arm-gnu-toolchain-downloads) (`arm-none-eabi`)
3. **Kartı bilgisayarda taklit etmek için:** [Renode](https://renode.io)
4. **Kendi YOLO modelini eğitmek için:** `pip install ultralytics`

2 ve 3 numaralı programlar PATH'te değilse yerlerini `ARM_GCC` ve `RENODE` ortam değişkenlerine yaz. Örnek (PowerShell): `$env:RENODE = "C:\renode\renode.exe"`

Testler: `python testler.py --hizli` ya da emülatör ve kamera dahil hepsi için `python testler.py` (yaklaşık 10 dakika)

## Nasıl çalışıyor?

![Kamera Jetson'daki YOLO'ya, ölçümler STM32 üzerinden kaptan.py'ye gider; komut STM32'ye, oradan altı motora iner](gorsel/nasil_calisiyor.png)

<sub>Görsel Claude ile oluşturuldu.</sub>

İşi iki bilgisayar paylaşır. **Jetson** düşünür: kamerada obje var mı, nereye gidelim? **STM32** hızlı ve şaşmaz işleri yapar: derinliği tutar, motorları sürer, tehlikede durdurur. Jetson yarım saniye susarsa ya da tüpe su girerse STM32 motorları kendisi keser.

Görev yedi aşamadır; her biri `kod/etap1/ders14/kaptan.py` içinde kısa bir fonksiyondur:

| Aşama | Araç ne yapar | Neden |
|---|---|---|
| GPS | Yüzeyde yerini öğrenir | GPS suyun altında çalışmaz |
| AKINTI | Motorlar kapalı bekler, ne kadar sürüklendiğine bakar | Akıntıyı bilmeden düz gidemez |
| ARA | Dalar, bölgeyi şerit şerit tarar | Hiçbir yeri atlamamak için |
| YAKLAŞ | Objeye döner, iki metreye kadar gider, defalarca bakar | Tek bakışa güvenilmez |
| ÇIK | Yüzeye çıkıp GPS alır | Yol boyunca biriken hatayı düzeltir |
| DÖN | Başladığı yere gider ve yüzeye çıkar | |
| BİTTİ | Motorları kapatır | |

### Yapay zekâ objeyi nasıl buluyor?

<img src="gorsel/tespit.jpg" width="480" alt="Modelin bulduğu obje">

<sub>Görsel Claude ile oluşturuldu.</sub>

Model 800 resimle eğitildi ve kareye bakıp nesnenin çevresine çerçeve çiziyor. Kendi nesneni aratmak için dosyanı `kod/yolo/modeller/` klasörüne koyup bir satırı değiştirmen yeter: [nasıl yapılır?](kod/yolo/README.md)

### Komuta ekranı

<img src="gorsel/komuta_ekrani.png" width="560" alt="Harita, kamera, göstergeler ve bildirimler">

<sub>Görsel Claude ile oluşturuldu.</sub>

Kıyıdaki ekran: aracın haritadaki izi, canlı kamera, göstergeler ve bulunan objenin yeri. Ders 11, 12 ve 13'te adım adım kuruluyor.

## Gerçek araçta

[![Kablolama şeması](kod/etap1/firmware/semalar/1_sinyaller.png)](kod/etap1/firmware/README.md)

<sub>Görsel Claude ile oluşturuldu.</sub>

Bütün şemalar, bacak tablosu ve programı karta atma: [kablolama sayfası](kod/etap1/firmware/README.md)

### Kendi aracına göre değiştireceğin yerler

| Dosya | Satır | Ne |
|---|---|---|
| `kod/yolo/tespit_et.py` | `SINIFLAR`, `GUVEN` | hangi nesneyi arıyorsun, ne kadar emin olunca sayılsın |
| `kod/etap1/ders10/tespit.py` | `KAMERA_ACISI`, `KAMERA_EGIM` | kameranın dikey görüş açısı ve aşağı eğimi |
| `kod/etap1/ders14/jetson.py` | `TAM_HIZ`, `HIZLANMA` | havuzda ölçtüğün hız |
| `kod/etap1/firmware/arac/main.c` | "KENDİ ARACINA GÖRE AYARLA" | pusula kalibrasyonu, su yoğunluğu, derinlik ayarları, pil |

### İlk çalıştırma

1. **Pervaneleri sök.** Kabloları [şemaya göre](kod/etap1/firmware/README.md) bağla, programı karta at.
2. Jetson'da yalnızca dinle: `python jetson.py --port /dev/ttyTHS1 --dinle`. Aracı elinle çevir: yön, derinlik ve irtifa mantıklı değişiyor mu? "veri yok" yazan algılayıcı var mı?
3. Pervaneler hâlâ sökükken motorların doğru yöne döndüğüne bak. Ters dönen motorun üç kablosundan ikisinin yerini değiştir.
4. Pervaneleri tak, ipe bağlı halde havuzda dene. Biri acil durdurma düğmesinin başında dursun.
5. Tam görev: `python jetson.py --port /dev/ttyTHS1 --kamera 0 --merkez 10 0`. Sayılar, aranacak bölgenin aracı bıraktığın yere göre kuzey ve doğu uzaklığıdır (metre).

Aracı su yüzeyinde aç: program açılıştaki basıncı "sıfır derinlik" sayar.

## Takıldın mı?

| Ne oldu | Ne yapmalı |
|---|---|
| `Tarayıcı açılamadı` | Google Chrome kur ya da `playwright install chromium` yaz |
| `ModuleNotFoundError` | `pip install -r requirements.txt` komutunu programı çalıştırdığın Python ile çalıştır |
| `ARM derleyicisi` ya da `Renode` için "bulunamadı. Kur ve PATH'e ekle" yazıyor | Yalnız emülatörlü derslerde gerekir; [Kurulum](#kurulum) bölümüne bak |
| `Model bulunamadı` | Dosyanı `kod/yolo/modeller/` içine koy, adını `tespit_et.py` içindeki `MODEL` satırına yaz |
| STM32'den Jetson'a veri gelmiyor | TX ve RX çapraz mı, GND'ler ortak mı? Sonra `ls /dev/ttyTHS*` ile port adına bak |

Çözemezsen bu sayfadaki **Issues** bölümüne yaz: ne çalıştırdın, ekranda ne çıktı?

## Lisans

Bu sayfadaki ve kablolama sayfasındaki görseller Claude ile oluşturuldu.

Kod MIT lisanslıdır: kullanabilir, değiştirebilir, takımında paylaşabilirsin. İki istisna: `kod/yolo/modeller/obje.onnx` Ultralytics YOLOv8 ile eğitildi ve AGPL-3.0 lisanslıdır; `kod/sim/kamera/three.min.js` three.js'tir (MIT).
