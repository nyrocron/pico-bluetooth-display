import asyncio
from machine import Pin, SPI

from firmware.bluetooth import serve
from firmware.display import SSD1309
from firmware.layout import Layout


sensor_cs = Pin(17, Pin.OUT, value=1)
spi = SPI(0, sck=Pin(18), mosi=Pin(19), miso=Pin(16), **SSD1309.SPI_SETTINGS)
display = SSD1309(spi, Pin(20, Pin.OUT), Pin(21, Pin.OUT), Pin(22, Pin.OUT))
asyncio.run(serve(Layout(display)))