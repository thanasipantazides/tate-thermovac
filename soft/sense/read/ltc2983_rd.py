import time, math

import datetime

import sqlite3

import spidev
from gpiozero import DigitalOutputDevice

f_MAX = 1_000_000 # MHz
measure_period = 5 # s
dbwr_period = 10 # s

sense_ch = [4, 6, 8, 10, 12, 14, 16, 18, 20]

datefmt = "%d %b %Y %H:%M:%S.%f"

dbpath = "/home/spacephysics/thermovac/data/tvac.db"

lookup_wire = {
    0: {
        20: 16,
        18: 17,
        16: 18,
        14: 19,
        12: 20,
        10: 21,
        8: 22,
        6: 23,
        4: 24,
    },
    1: {
        20: 7,
        18: 8,
        16: 9,
        14: 10,
        12: 11,
        10: 12,
        8: 13,
        6: 14, # <- maybe not working
        4: 15
    }
}

def wormth(k, w):
    s = 'o'*(w - 1)
    out = s[:k] + 'O' + s[k:]
    return out


class TemperatureResult:
    def __init__(self, chip: int, channel: int, raw: bytes):
        self.chip = chip
        self.channel = channel
        dt = datetime.datetime.now(tz=datetime.timezone.utc)
        self.time = dt.strftime(datefmt)
        self.raw = raw
        self.wire = lookup_wire[chip][channel]
        self.parse()

    def parse(self):
        self.flag = self.raw[0]
        if self.flag != 1:
            self.temperature = None
        else:
            # todo: make sure this will work for 2's complement.
            self.temperature = int.from_bytes(self.raw[1::], byteorder="big", signed=True) / 1024

    def __str__(self):
        return f"""TemperatureResult with
            .time        = {self.time}
            .chip        = {self.chip}
            .channel     = {self.channel}
            .wire        = {self.wire}
            .flag        = {self.flag}
            .temperature = {self.temperature} ºC
        """

def init_ad7490(spi, cs:DigitalOutputDevice):
    # from AD7490 spreadsheet, write the value 0xffff twice to initalize and clear bad memory from command buffer.
    cs.on()
    spi.xfer2([0xff,0xff])
    cs.off()
    time.sleep(0.1)
    cs.on()
    spi.xfer2([0xff,0xff])
    cs.off()

def init_ltc2983(spi):
    # set RSENSE value on CH2 to 12000.
    spi.xfer2([0x02, 0x02, 0x04, 0xe8, 0xbb, 0x80, 0x00])

    # assign the thermistor channels
    for k in sense_ch:
        ch_offset = 0x200 + 4*(k - 1)
        spi.xfer2([0x02, 0x02, ch_offset, 0xa0, 0x93, 0x80, 0x00])
        time.sleep(0.01)

def setup():
    """Set up the LTC2983 chips for temperature measurement.

    This first configures the AD7490 (CS on GPIO16) to guarantee its MISO line is
    high-Z, to avoid contamination of the SPI bus.

    Then the appropriate RSENSE value is applied and the thermistor channel mapping is
    set.
    """

    print("setting up adc...")
    spi_adc = spidev.SpiDev()
    # open the first CS, but will use with no_cs flag set
    spi_adc.open(6,0)

    spi_adc.max_speed_hz = f_MAX
    spi_adc.mode = 3
    spi_adc.bits_per_word = 8
    spi_adc.threewire = False
    spi_adc.no_cs = True # bit-bang CS on GPIO16!

    cs2 = DigitalOutputDevice(16, active_high=False, initial_value=False)

    # close it, now we want to use SPI6.0 for LTC.
    spi_adc.close()

    print("setting up spi0...")
    spi0 = spidev.SpiDev()
    spi0.open(6,0)

    print("setting up spi1...")
    spi1 = spidev.SpiDev()
    spi1.open(6,1)

    spi0.max_speed_hz = f_MAX
    spi0.mode = 0
    spi0.bits_per_word = 8
    spi0.threewire = False
    spi0.no_cs = False

    spi1.max_speed_hz = f_MAX
    spi1.mode = 0
    spi1.bits_per_word = 8
    spi1.threewire = False
    spi1.no_cs = False

    time.sleep(0.1)

    # assign the input channels to each LTC chip:
    init_ltc2983(spi0)
    init_ltc2983(spi1)

    return spi0, spi1, cs2

def poll(spi, channel):
    """Do a conversion on this channel and the LTC2983 chip on this SPI bus.

    Note: this will loop forever if the LTC2983 status/command register never reports
    a complete conversion.

    Returns
    -------
    v: bytes
        The raw bytes from the ADC conversion. The first byte is quality flags, and the remaining three bytes are 2's complement measurement with 1/1024 resolution.
    """

    # start conversion
    spi.xfer2([0x02, 0x00, 0x00, 0x80 + channel])
    done = False
    while not done:
        time.sleep(0.01)
        # read the command/status register
        stat = spi.xfer2([0x03, 0x00, 0x00, 0x00])
        done = 1 == (stat[3] >> 6)
        # print(f"value of done: {stat[3]:08b}")

    # now conversion should be ready, read it back:
    ch_offset = 0x10 + 4*(channel - 1)
    msg_arr = [0x03, 0x00, ch_offset, 0x00, 0x00, 0x00, 0x00]
    v = spi.xfer2(msg_arr)
    return v[3:]

def db_open():
    db = sqlite3.connect(dbpath, timeout=10)
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA synchronous=NORMAL")
    db.executescript("""
                          CREATE TABLE IF NOT EXISTS thermistors (
                              unixtime_ms INTEGER PRIMARY KEY,
                              measure7 REAL,
                              measure8 REAL,
                              measure9 REAL,
                              measure10 REAL,
                              measure11 REAL,
                              measure12 REAL,
                              measure13 REAL,
                              measure14 REAL,
                              measure15 REAL,
                              measure16 REAL,
                              measure17 REAL,
                              measure18 REAL,
                              measure19 REAL,
                              measure20 REAL,
                              measure21 REAL,
                              measure22 REAL,
                              measure23 REAL,
                              measure24 REAL,
                              flag7 INTEGER,
                              flag8 INTEGER,
                              flag9 INTEGER,
                              flag10 INTEGER,
                              flag11 INTEGER,
                              flag12 INTEGER,
                              flag13 INTEGER,
                              flag14 INTEGER,
                              flag15 INTEGER,
                              flag16 INTEGER,
                              flag17 INTEGER,
                              flag18 INTEGER,
                              flag19 INTEGER,
                              flag20 INTEGER,
                              flag21 INTEGER,
                              flag22 INTEGER,
                              flag23 INTEGER,
                              flag24 INTEGER
                          ) WITHOUT ROWID;
                      """)
    db.commit()
    return db

def push(db, time_ms, measurements: list[float], flags: list[int]):
    buffer = [time_ms, *measurements, *flags]
    db.execute("INSERT OR REPLACE INTO thermistors VALUES (" + "?, "*36 + "?)", buffer)
    # db.commit()


if __name__ == "__main__":
    db = db_open()
    spi0, spi1, adc_cs = setup()

    t_sample = time.time()
    t_flush = 0

    print("reading...")
    k = 0
    while True:
        t_sample = time.time()
        t_sample_ms = math.floor(1000*t_sample)

        results = []
        for s, spi in enumerate([spi0, spi1]):
            for k in sense_ch:
                # start conversion
                value = poll(spi, k)
                # print(f"got: {value}")
                results.append(TemperatureResult(s, k, value))
                # print(results)
                time.sleep(0.1)
                k += 1
                # print(wormth(k % 7, 7), end='\r')

        results.sort(key=lambda x: x.wire)
        meas = [r.temperature for r in results]
        flag = [r.flag for r in results]

        push(db, t_sample_ms, meas, flag)

        t_done = time.time()
        if t_done - t_flush > dbwr_period:
            db.commit()
            t_flush = t_done

        time.sleep(max(0.0, t_done - time.time()))
