# STM32 programları ve kablolama

Kart: **STM32F407 Discovery**. Araca yüklenecek program `arac/main.c`. Öbür klasörler derslerdeki küçük programlardır.

## Kablolama

Önce gücü kes, sonra bağla. Bütün parçaların GND ucu ortak olmalı.

<sub>Bu sayfadaki şemalar Claude ile oluşturuldu.</sub>

![Bütün sinyal bağlantıları](semalar/1_sinyaller.png)

![Güç bağlantıları](semalar/2_guc.png)

![Motorların yeri](semalar/3_motorlar.png)

Parça parça: [Jetson](semalar/4_jetson.png) · [GPS](semalar/5_gps.png) · [pusula ve derinlik](semalar/6_pusula_derinlik.png) · [sonar, su algılayıcısı ve pil](semalar/7_sonar_su_pil.png) · [bütün bacakların tablosu](semalar/baglanti_tablosu.md)

Bacak numaraları ST'nin UM1472 belgesinden alındı. Algılayıcı modüllerinin besleme gerilimi üreticiye göre değişir: bağlamadan önce kendi modülünün belgesine bak.

## Karta atma

**En kolayı:** kartı ST-LINK tarafındaki USB ile bilgisayara tak. Bir USB bellek gibi görünür. `hazir/arac_kart.bin` dosyasını o sürücüye kopyala, kart kendisi yazar ve başlar. Sürücü görünmüyorsa [STM32CubeProgrammer](https://www.st.com/en/development-tools/stm32cubeprog.html) ile aynı dosyayı `0x08000000` adresine yaz.

**Kendi değişikliğinle:** `main.c` dosyasını düzenle, sonra

```
python derle.py arac --kart          sonuç: arac/arac_kart.bin
```

Program çalışınca: yeşil ışık (PD12) motorlar komut alıyor, kırmızı ışık (PD14) su alarmı.

## Hangi program nerede çalışır?

| Program | Gerçek kart | Not |
|---|---|---|
| `arac` | evet | bütün algılayıcılar ve altı motor |
| `merhaba` | evet | ışık yakar, seri hattan selam yollar |
| `pusula`, `irtifa`, `gps`, `bekci` | evet, tek başına | `irtifa`, `gps` ve `bekci` aynı bacağı (PD9) farklı iş için kullanır. `bekci` su algılayıcısını PC0'dan okur; bu bacak Discovery'de USB beslemesine de bağlıdır, araçta `arac` programındaki PC1'i kullan |
| `telemetri`, `kerteriz`, `iticiler` | **hayır** | ölçümleri bellekten okur, o belleği emülatör doldurur. Gerçek kartta motorlar anlamsız değerlerle dönebilir |

## Konuşma biçimi

Jetson'dan karta: `$K,ileri,yan,donus,derinlik*HH` ve satır sonu (`\r`). İlk üçü yüzde (-100 ile 100), derinlik santimetre. `HH`, `$` ile `*` arasındaki harflerin XOR'u. Derinlik 0 ise dikey motorlar durur.

Karttan Jetson'a: 28 baytlık paket, saniyede 16 kez. Çözen kod: `ders02/telemetri.py`.

Sonar: `R2013\r` (milimetre). Seninki başka biçim yolluyorsa `main.c` içindeki `sonar_coz` fonksiyonunu değiştir.

## Emülatörde dene

```
python -m pytest test_arac_fw.py                  birleşik programın testleri
cd ../ders14 && python tam_gorev_kart.py          bütün görev, motorları emülatördeki kart sürer
```

Pil ölçümü (ADC) emülatörde yoktur; onu kartta kendin denemelisin.
