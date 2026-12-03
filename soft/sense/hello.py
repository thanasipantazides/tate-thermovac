import time

import spidev

chip0_cs = "GPIO18"
chip1_cs = "GPIO17"

RSENSE_CH = 2
RSENSE = 12000

sense_ch = [4, 6, 8, 10, 12, 14, 16, 18, 20]

def assign_ch(ch: int, data: int):
    width = 4
    addr = 0x200 + 4*(ch - 1)

if __name__ == "__main__":

    spi60 = spidev.SpiDev()
    #spi0.open_path('/dev/spidev0.1')
    # open SPI1, CS0---this is the first LTC2983, U1.
    spi60.open(6,0)
    print(spi60)

    speed_limit = 200_000

    spi60.max_speed_hz = speed_limit
    spi60.mode = 0
    spi60.bits_per_word = 8
    spi60.threewire = False
    spi60.no_cs = False

    while True:
        # read the status register
        status = spi60.xfer2([0x03, 0x00, 0x00, 0x00])
        print(f"status: {status[3]:x}")

        time.sleep(3)

        # assign RSENSE channel
        print("assigning RSENSE:")
        spi60.xfer2([0x02, 0x02, 0x04, 0xe8, 0xbb, 0x80, 0x00])
        time.sleep(0.5)

        # assign the thermistor channels
        print("assigning thermistor channels:")
        for k in sense_ch:
            ch_offset = 0x200 + 4*(k - 1)
            spi60.xfer2([0x02, 0x02, ch_offset, 0xa0, 0x93, 0x80, 0x00])
            time.sleep(0.1)

        time.sleep(0.5)

        # set multichannel conversion mask
        # spi60.xfer2([0x02, 0xf5, 0x00, 0x0a, 0xaa, 0xa8])

        # start conversion
        # spi60.xfer2([0x02, 0x00, 0x00, 0x80])
            # on all channels in mask
        # spi60.xfer2([0x02, 0x00, 0x00, 0x84])
            # convert only ch 4
        # v = spi60.xfer2([0x03, 0x00, 0x00, 0x00])

        # check status
        # # print(f"converting... {v}")
        # time.sleep(5)

        # check status
        # v = spi60.xfer2([0x03, 0x00, 0x00, 0x00])
        # print(f"converted:    {v}")

        for k in sense_ch:
            # start conversion
            spi60.xfer2([0x02, 0x00, 0x00, 0x80 + k])
            time.sleep(3)

            status = spi60.xfer2([0x03, 0x00, 0x00, 0x00])
            print(f"status after convert: {bin(status[3])}")

            ch_offset = 0x10 + 4*(k - 1)
            msg_arr = [0x03, 0x00, ch_offset, 0x00, 0x00, 0x00, 0x00]
            v = spi60.xfer2(msg_arr)

            heat = int.from_bytes(v[4:], byteorder="big", signed=False) / 1024
            print(f"> ch{k} got flags: ", bin(v[3]), f"value: {heat}")


    spi0.close()

