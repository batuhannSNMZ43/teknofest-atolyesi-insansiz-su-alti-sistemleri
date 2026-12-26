"""STM32 programı gerçek derleyiciyle derlenir, Renode emülatöründe çalışır."""
from derle import derle
from renode import calistir

GPIOD_ODR = 0x40020C14


def test_uart_merhaba():
    sonuc = calistir(derle("merhaba"), sure="0.1")
    assert "Merhaba, STM32" in sonuc.uart


def test_led_yandi():
    sonuc = calistir(derle("merhaba"), sure="0.1", oku=[GPIOD_ODR])
    assert sonuc.yazmac[GPIOD_ODR] & (1 << 12)
