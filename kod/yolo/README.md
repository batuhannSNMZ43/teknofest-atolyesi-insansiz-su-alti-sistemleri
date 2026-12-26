# Nesne tespiti: kendi modelini koy

## Elinde model varsa (en hızlı yol)

1. `.onnx` ya da `.pt` dosyanı `modeller/` klasörüne koy.
2. `tespit_et.py` dosyasının başındaki kutuyu değiştir:

```python
MODEL = KLASOR / "modeller" / "benim_modelim.onnx"
GUVEN = 0.5
SINIFLAR = None          # ya da ["gemi"]
```

3. Dene:

```
python tespit_et.py --kaynak resim.jpg --kaydet      sonuç: sonuc/resim.jpg
python tespit_et.py --kaynak video.mp4 --kaydet
python tespit_et.py --kaynak 0                       bilgisayarın kamerası, çıkış: Q
```

YOLOv8 ve YOLO11 biçimi, ayrıca çerçeveleri kendisi ayıklayan yeni modeller çalışır. Sınıf adları modelin içinden okunur.

Klasördeki `obje.onnx`, derslerdeki simülasyon görüntüleriyle eğitildi. **Gerçek kamera görüntüsünde işe yaramasını bekleme**; aracında kendi eğittiğin modeli kullan.

Kendi programından kullanmak için:

```python
from tespit_et import Tespit
t = Tespit("modeller/benim_modelim.onnx")
for ad, guven, (x, y, en, boy) in t.bul(kare): print(ad, guven)
```

## Kendi modelini eğit

1. Aradığın nesnenin resimlerini çek. Farklı uzaklık, açı ve ışıkta en az birkaç yüz resim iyi bir başlangıçtır. Nesnenin **olmadığı** resimler de koy; yanlış alarmı bunlar azaltır.
2. Etiketle: her resimde nesnenin çevresine çerçeve çiz. [CVAT](https://www.cvat.ai) ya da [Label Studio](https://labelstud.io) gibi bir araçta "YOLO" biçiminde dışa aktar. Her resim için aynı adlı bir `.txt` çıkar, satırları şöyledir: `0 0.52 0.61 0.10 0.08` (sınıf, orta x, orta y, en, boy; hepsi 0 ile 1 arasında).
3. Dosyaları yerleştir; resimlerin beşte birini doğrulamaya ayır:

```
veri/egitim/images/      veri/egitim/labels/
veri/dogrulama/images/   veri/dogrulama/labels/
```

4. `veri.yaml` içindeki `names` bölümüne kendi sınıf adlarını yaz.
5. Çalıştır:

```
pip install ultralytics
python egit.py --ad benim_modelim
```

Program önce etiketleri denetler, hata varsa hangi dosyanın hangi satırında olduğunu söyler. Bitince model `modeller/benim_modelim.onnx` olur.

### Ne kadar sürer?

Derslerdeki model 800 resim, 60 tur ve 416 piksel ile GTX 1650 ekran kartında 11 dakikada eğitildi. Resim sayısı, tur ya da `--boy` büyüdükçe süre uzar. Ekran kartın yoksa eğitimi ücretsiz bir bulut defterinde (örneğin Google Colab) yapıp `.onnx` dosyasını buraya indirebilirsin. Bellek yetmezse `--yigin 8` yaz.
