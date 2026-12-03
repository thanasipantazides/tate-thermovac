import time

import spidev
from gpiozero import DigitalOutputDevice


if __name__ == "__main__":

    spi0 = spidev.SpiDev()
    #spi0.open_path('/dev/spidev0.1')
    # open SPI1, CS0---this is the first LTC2983, U1.
    spi0.open(6,0)

    # 2_000_000
    spi0.max_speed_hz = 200000
    spi0.mode = 3
    spi0.bits_per_word = 8
    spi0.threewire = False
    spi0.no_cs = True # because we are bit-banging SPI6 with GPIO CS now, don't want to use CS0 each time.
    
    cs2 = DigitalOutputDevice(16, active_high=False, initial_value=False)
    
    # configure
    cs2.on()
    spi0.xfer2([0xff,0xff])
    cs2.off()
    time.sleep(0.1)
    cs2.on()    
    spi0.xfer2([0xff,0xff])
    cs2.off()
    
    while True:
        time.sleep(3)
        wrval = 0x831 << 4
        cs2.on()
        v = spi0.xfer2([0x83, 0x10])
        cs2.off()
        vi = int.from_bytes(v, byteorder="big", signed=False)
        vf = (vi & 0xfff) / 0xfff * 5.0
        vch = vi >> 12
        print(f"got {vf} from ch{vch}")
