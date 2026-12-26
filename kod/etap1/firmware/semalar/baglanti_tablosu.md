# Bağlantı tablosu

Kart: STM32F407 Discovery (MB997). "P1-13", P1 başlığının 13. bacağı demektir; numaralar ST'nin UM1472 belgesindeki Tablo 7'dendir.

| STM32 bacağı | Karttaki yeri | İşlev | Nereye | Karşı uç |
|---|---|---|---|---|
| **PA3** | P1-13 | USART2 RX | Jetson | pin 8 · TXD |
| **PA2** | P1-14 | USART2 TX | Jetson | pin 10 · RXD |
| **PD9** | P1-41 | USART3 RX | GPS alıcısı | TX |
| **PC11** | P2-38 | UART4 RX | Sonar altimetre | TX |
| **PC1** | P1-7 | dijital giriş | Su algılayıcısı | ÇIKIŞ |
| **PC4** | P1-20 | ADC1 kanal 14 | Pil gerilim bölücü | orta uç |
| **PB6** | P2-23 | I2C1 SCL | Pusula ve derinlik | SCL |
| **PB7** | P2-24 | I2C1 SDA | Pusula ve derinlik | SDA |
| **PE9** | P1-27 | TIM1 CH1 | ESC ön sol | SİNYAL |
| **PE11** | P1-29 | TIM1 CH2 | ESC ön sağ | SİNYAL |
| **PE13** | P1-31 | TIM1 CH3 | ESC arka sol | SİNYAL |
| **PE14** | P1-32 | TIM1 CH4 | ESC arka sağ | SİNYAL |
| **PB0** | P1-22 | TIM3 CH3 | ESC dikey 1 | SİNYAL |
| **PB1** | P1-21 | TIM3 CH4 | ESC dikey 2 | SİNYAL |

Ortak uçlar: bütün parçaların GND ucu kartın GND ucuna; pusula ve derinlik algılayıcısının beslemesi kartın 3V ucuna.
