import framebuf
from time import sleep_ms


class Display(framebuf.FrameBuffer):
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.buffer = bytearray(width * ((height + 7) // 8))
        super().__init__(self.buffer, width, height, framebuf.MONO_VLSB)

    def show(self):
        raise NotImplementedError


class SSD1309(Display):
    SPI_SETTINGS = dict(baudrate=8_000_000, polarity=0, phase=0, bits=8)

    def __init__(self, spi, cs, dc, reset):
        super().__init__(128, 64)
        self.spi = spi
        self.cs = cs
        self.dc = dc
        cs.high()
        reset.high()
        sleep_ms(1)
        reset.low()
        sleep_ms(10)
        reset.high()
        sleep_ms(100)

        self._write(b'\xfd\x12\xae'          # Unlock commands, display off
                    b'\xd5\xa0\xa8\x3f'     # Clock and 64-row multiplex
                    b'\xd3\x00\x40'         # Zero offset and start line
                    b'\xa1\xc8\xda\x12'     # Segment and COM mapping
                    b'\x81\x7f\xd9\x22\xdb\x34'  # Contrast, precharge, VCOMH
                    b'\x20\x00\xa4\xa6')    # Horizontal addressing, normal RAM display
        self.show()
        self._write(b'\xaf')

    def _write(self, payload, data=False):
        self.spi.init(**self.SPI_SETTINGS)
        self.dc.value(data)
        self.cs.low()
        try:
            self.spi.write(payload)
        finally:
            self.cs.high()

    def show(self):
        self._write(b'\x21\x00\x7f\x22\x00\x07')
        self._write(self.buffer, data=True)