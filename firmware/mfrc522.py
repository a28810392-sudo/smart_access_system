from machine import Pin, SPI
import time


class MFRC522:

    OK = 0
    NOTAGERR = 1
    ERR = 2

    REQIDL = 0x26
    REQALL = 0x52

    def __init__(self, sck, mosi, miso, rst, cs):

        self.sck = Pin(sck)
        self.mosi = Pin(mosi)
        self.miso = Pin(miso)

        self.rst = Pin(rst, Pin.OUT)
        self.cs = Pin(cs, Pin.OUT)

        self.cs.value(1)

        self.spi = SPI(
            2,
            baudrate=1000000,
            polarity=0,
            phase=0,
            sck=self.sck,
            mosi=self.mosi,
            miso=self.miso
        )

        self.rst.value(0)
        time.sleep_ms(50)
        self.rst.value(1)
        time.sleep_ms(50)

        self.init()

    def _wreg(self, reg, val):

        self.cs.value(0)

        self.spi.write(
            bytes([(reg << 1) & 0x7E, val])
        )

        self.cs.value(1)

    def _rreg(self, reg):

        self.cs.value(0)

        self.spi.write(
            bytes([((reg << 1) & 0x7E) | 0x80])
        )

        val = self.spi.read(1)

        self.cs.value(1)

        return val[0]

    def _sflags(self, reg, mask):

        self._wreg(
            reg, self._rreg(reg) | mask
        )

    def _cflags(self, reg, mask):

        self._wreg(
            reg, self._rreg(reg) & (~mask)
        )

    def _tocard(self, cmd, send):

        recv = []
        bits = 0
        stat = self.ERR

        irq_en = 0x00
        wait_irq = 0x00

        if cmd == 0x0E:
            irq_en = 0x12
            wait_irq = 0x10

        elif cmd == 0x0C:
            irq_en = 0x77
            wait_irq = 0x30

        self._wreg(0x02, irq_en | 0x80)
        self._cflags(0x04, 0x80)
        self._sflags(0x0A, 0x80)
        self._wreg(0x01, 0x00)

        for c in send:
            self._wreg(0x09, c)

        self._wreg(0x01, cmd)

        if cmd == 0x0C:
            self._sflags(0x0D, 0x80)

        i = 2000

        while i > 0:

            n = self._rreg(0x04)

            i -= 1

            if n & 0x01 or n & wait_irq:
                break

        self._cflags(0x0D, 0x80)

        if i > 0:

            if (self._rreg(0x06) & 0x1B) == 0:

                stat = self.OK

                if n & irq_en & 0x01:
                    stat = self.NOTAGERR

                if cmd == 0x0C:

                    n = self._rreg(0x0A)
                    last_bits = self._rreg(0x0C) & 0x07

                    if last_bits != 0:
                        bits = (n - 1) * 8 + last_bits

                    else:
                        bits = n * 8

                    if n == 0:
                        n = 1

                    elif n > 16:
                        n = 16

                    for _ in range(n):
                        recv.append(self._rreg(0x09))

        return stat, recv, bits

    def init(self):

        self.reset()

        self._wreg(0x2A, 0x8D)
        self._wreg(0x2B, 0x3E)
        self._wreg(0x2D, 30)
        self._wreg(0x2C, 0)

        self._wreg(0x15, 0x40)
        self._wreg(0x11, 0x3D)

        self.antenna_on()

    def reset(self):

        self._wreg(0x01, 0x0F)
        time.sleep_ms(50)

    def antenna_on(self):

        if not (self._rreg(0x14) & 0x03):
            self._sflags(0x14, 0x03)

    def antenna_off(self):

        self._cflags(0x14, 0x03)

    def request(self, mode):

        self._wreg(0x0D, 0x07)

        stat, recv, bits = self._tocard(
            0x0C, [mode]
        )

        if stat != self.OK or bits != 0x10:
            stat = self.ERR

        return stat, bits

    def anticoll(self):

        self._wreg(0x0D, 0x00)

        stat, recv, bits = self._tocard(
            0x0C, [0x93, 0x20]
        )

        if stat == self.OK:

            if len(recv) == 5:

                checksum = 0

                for i in range(4):
                    checksum ^= recv[i]

                if checksum != recv[4]:
                    stat = self.ERR

            else:
                stat = self.ERR

        return stat, recv
