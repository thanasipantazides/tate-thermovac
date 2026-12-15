# Thermovac Sensation design notes

## Part selection

### HDMI port
Would be nice to have this, to look at a terminal or display a feed.

Consider [`DLK 54119B01121`](https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/6349/54119B01121_prod.pdf), which is on Digikey as [`5622-54119B01121TR-ND`](https://www.digikey.com/en/products/detail/dlk-electronics/54119B01121/24374899).

### General purpose ADC
Just use the AD7490 again (from FOXSI power board). Nice SPI interface.

Have some general-use current sensing and voltage sensing ports, with swapable resistors.

Especially want this if we are doing active control of the bench power supply to simulate sun pointing.

## Pinout
### DB-37

NTC thermistors are pinned out on both sides, there is no common grounding in the DB-37.

The NTC thermistor numbering in the chamber starts at `7`.

| **Thermistor label** | **Topside DB pin** | **Bottom DB pin** |
|----------------------|--------------------|-------------------|
| `7`                  | `1`                | `20`              |
| `8`                  | `2`                | `21`              |
| `...`                | `...`              | `...`             |
| `24`                 | `18`               | `37`              |

Kate's notes had thermistors 14 and 15 suspicious. Number 15 seems to work fine. Number 14 reads out as OPEN. Route it anyway, we may be able to repair eventually.

## To dos:

- [x] Break out the SPI1 bus into a 0.1 inch header.
- [x] Break out some GPIOs into a 0.1 inch header.
- [x] Hook up AD7490. Break out the inputs.
- [x] Hook up the LTC2983 `nRESET` and `INTERRUPT` pins to some GPIOs.
- [x] Add logic off `nRPIBOOT` to enable USB boot _and_ powering devices on USB VBUS.
- [x] Add current limiter (900 mA) for device running off VBUS (5 V)
- [x] Route everything
- [x] Breakout CM4 headers into separate footprints for pick n place. Connector is Hirose DF40HC(3.0)-100DS-0.4V(58). Digikey has it at H124602CT-ND.
- [x] BOM for PCBWay. Compare JLCPCB.

## Impedance + fab:

### JLCPCB:

JLC04161H-3313A stackup is recommended by their stackup tool for 90 and 100 Zdiff traces.

Note this has outer copper 1 oz and inner 0.5 oz.

| **Layer** | **Mat'l** | **Thickness** |
|:---------:|:----------|:-------------:|
| Top Cu    | Cu        | 0.035 mm      |
| prepreg   | 3313 RC57 | 0.1070 mm     |
| prepreg   | 3313 RC57 | 0.0994 mm     |
| L2 Cu     | Cu        | 0.0152 mm     |
| Core      | core w/ Cu| 1.065 mm      |
| L3 Cu     | Cu        | 0.0152 mm     |
| prepreg   | 3313 RC57 | 0.0994 mm     |
| prepreg   | 3313 RC57 | 0.1070 mm     |
| Bottom Cu | Cu        | 0.035 mm      |

Using JLC's calculater, this yields:
- 90 Z traces W/S = 0.2863/0.2 mm
- 100 Z traces W/S = 0.2210/0.2 mm

for a non-coplanar differential pair.

If coupling to the coplanar GND as well, we have:
- 90 Z traces W/S = 0.2675/0.2 mm, with 0.2 mm gap to coplanar GND
- 100 Z traces W/S = 0.2042/0.2 mm, with 0.2 mm gap to coplanar GND

## Bringup

### 4 Nov 2026

With luck, bringing up power on board.

- [x] Remove `R18` jumper bridge for 5V to board power.
- [x] Beep out regulator and board, check for rail-to-`GND` shorts.
  - `+5V-GND`: open.
  - `+3V3-GND`: open.
  - `VIN-GND`: open.
  - `FB-GND`: open.
  - `USB.VBUS-GND`: open.
  - `USB.VBUS-+5V`: open.
  - Note: also checked several of the rails to each other, also all open.
- [x] Add `C60`.
  - Using a 50 V rather than 100 V part for this, but should be fine. Samsung CL10B104KB8NNNC.
- [x] Jump `SW1.P1-SW1.P2` (bypass switch) to let 12V into regulator. 
- [x] Add jumpers for 12V input.
- [x] Smoketest.
  - No smoke. Then closed `R18` jumper. Still no smoke.
  - Next, try adding RPi so we have a 3.3V reg doing something.
  - But first, try loading 5V bus with ~4 A load.

### 5 Nov 2026

Try static load of ~1.1 Ohms. Should be 4.54 A current out.

Get 4.66 V across load, 4.95 V at board. Power supply reports 23 W output. Output is dead quiet, ~20 mV peak-peak.

### 6 Nov 2026

Plans:
- Populate switches and boot Pi.

#### To boot (eMMC flash):
- [ ] Connect compute module to board.
- [ ] Close `SW2` to ground `nRPI_BOOT`. This should force the Pi to boot from USB, _and_ disable `U9` from feeding 5V to the USB port.
- [ ] Connect the USB to the laptop.
- [ ] Power on the board.
- [ ] [Configure Raspberry Pi Imager](https://www.raspberrypi.com/documentation/computers/compute-module.html#set-rpiboot-imager) on the laptop.
- [ ] Flash the image using Raspberry Pi Imager.
- [ ] Power off the board.
- [ ] Open `SW2` to release `nRPI_BOOT`.

#### Doing the boot:

- [x] Connect compute module to board.
- [x] Close `SW2` to ground `nRPI_BOOT`. This should force the Pi to boot from USB, _and_ disable `U9` from feeding 5V to the USB port.
  - Confirmed this by probing `TP8` (`VBUS`) with no CM4 connected but the board powered.
- [x] Connect the USB to the laptop.
  - Red light `D2` on on board, even with no board power.
- [x] Power on the board.
  - 51 mA consumption from bench supply. No D1 light.
  - No device shows up in RPi Imager app.
- ... Figured out I need to close `JP1` to set GPIO VREF in order to boot. Did this, then the board is immediately recognized on plugging into laptop.
- [x] [Configure Raspberry Pi Imager](https://www.raspberrypi.com/documentation/computers/compute-module.html#set-rpiboot-imager) on the laptop.
  - Using GUI desktop for now, since we have no Ethernet port. Can see signs of life through HDMI.
  - Set hostname: `thermovac`
  - Set username: `spacephysics`
  - Set password: `s3ns0r`
  - It is loading the image.
- [x] Flash the image using Raspberry Pi Imager.
- [x] Unplug the board.
- [x] Open `SW2` to release `nRPI_BOOT`.
- [x] Connect to 12 V power and a display, and power on.
  - I see the desktop show up on monitor. Good. I have no USB port and the Ethernet jack didn't ship correctly, so this where we stop.

### 23 Nov 2026

- Reflashing the OS, going headless.

- Running proxy through the laptop to route apt traffic that way (for installs):

```console
$ ssh -N -D 1080 thanasi@AthanasiosPantazides.local
```

And put the following in `/etc/apt/apt.conf.d/99proxy`:
```
Acquire::http::Proxy "socks5h://localhost:1080"
Acquire::https::Proxy "socks5h://localhost:1080"
```

The above worked, I am `apt updgrade`ing.

Going to install the following packges:
- `ghostty` for SSH and terminal swap convenience.
- `fasfetch` for convenience
- `onefetch` for convenience


> [!NOTE]
> I was getting a ton of connection loss/kicks while SSH'd into the Pi. I think I fixed this by setting IPv4 to Manual config in `nmtui` and disabling IPv6. I had a static IP address before, but I still was in "Automatic" mode. 


### 24 Nov 2026
- The SPI output buffer was implemented wrong, `nOE` was tied to `3V3` instead of `GND` which disabled the chip. I cut a trace on the bottom and added a bodge wire to ground `nOE`. It works now.

### 1 Dec 2026
- Yesterday, bodged wires over the SPI buffer to allow bidirectional communication straight to the header. Then plugged an Arduino in and ran Kate's script. Still nothing.
- Today, I am probing the `INTERRUPT` lines of each LTC2983 after power on. Both remain low forever, indicating the chips never start up fully. Interesting.
- `VREFOUT`/`VREFP` do not have 2.5 V on them as they should. Closer to 0.1 V. The capacitor on these pins *is* indeed 1 uF. Maybe shorts? Or upstream problems? Both beep out ~460 k to GND.
- `LDO` is ~0.3 V (instead of 2.5 V) on both chips.
- Touched up the solder joints and now both chips seem healthier. They raise their `INTERRUPT` lines successfully after startup. Now the MISO line is being driven, but it only is able to fall down to ~2.ish volts. I will check for shorts between MISO and other lines. 
  - Found no obvious `MISO` shorts.
- Installed the 12 V jack finally and checked out the power supply/switcher with no Pi onboard. Seems reasonably quiet.
- **Tomorrow**: clean the board ultrasonically, install Pi.
  - See if initializing the AD7490 to guarantee a Hi-Z `MISO` pin makes any difference.
  - If it's not that, look at traces, layout, and shorts. Look at the minimum voltage achieved on `MISO` for clues about who it might be jumped to.


### 2 Dec 2026
- After running the AD8490 init script on the Pi I can read back the zero register (value of 0x40!) correctly, *I think* from both LTC chips.
- Bit-banging the CS pins on SPI6 is nonuniform, I get errors from trying to control GPIO18 which I believe is owned by SPI6. I will try changing the device tree to use `spi6-0cs`.
- Put the giant D-37 connector on, cleaned the board, and added standoffs/spacers.

> [!NOTE]
> For reference:
> Hostname: `thermovac`
> Username: `spacephysics`
> Password: `s3ns0r`

- Scoped the `MISO` line and it is now swinging all the way between `GND` and `3V3`. Good. 
- Helix editor on Pi was not doing any syntax highlighting in any language.
  - Checked ``hx --health`` and no servers were installed.
  - Ran `hx --grammar fetch` to pull these. Command is hanging. Probably network issue.
  - To get around this hanging I need `git` to use the same SOCKS proxy. I do this by running:

```console
$ git config --global http.proxy socks5h://localhost:1080
```

Remember to undo this later.
- [x] Undid it.

- Now trying an HTTP proxy on Mac plus reverse tunnel.
- On Mac:
  1. `brew install tinyproxy`
  2. `/opt/homebrew/opt/tinyproxy/bin/tinyproxy -d`
  3. `ssh -N -R 8888:localhost:8888 spacephysics@thermovac.local`
- On Pi:
  1. `/etc/apt/apt.conf.d/99proxy` should contain the line `Acquire::http::Proxy "http://localhost:8888"`
  2. `git config --global http.proxy http://localhost:8888`
- Nice, this works. Now I can run `hx --grammar fetch` to install the grammars for language servers to work.
- Later, set `dtoverlay=spi6-2cs,cs0_pin=18,cs1_pin=17` in the device tree. This gives me SPI6 with two chip selects enabled. I can successfully use this configuration to read the `0x00` register off both chips.
  - For future: if want to talk to the AD7490, will need to reinitialize the SPI device in Python with `.no_cs = True` and use `gpiozero` to control the CS line (`GPIO16`).
- Reworked `hello.py` script to cycle through each channel. It works! This is reading off just `CS0`:

```
status: 54
assigning RSENSE:
assigning thermistor channels:
status after convert: 0b1000100
> ch4 got flags:  0b1 value: 21.8095703125
status after convert: 0b1000110
> ch6 got flags:  0b1 value: 22.08984375
status after convert: 0b1001000
> ch8 got flags:  0b1 value: 21.8271484375
status after convert: 0b1001010
> ch10 got flags:  0b1 value: 21.8515625
status after convert: 0b1001100
> ch12 got flags:  0b1 value: 21.865234375
status after convert: 0b1001110
> ch14 got flags:  0b1 value: 21.9013671875
status after convert: 0b1010000
> ch16 got flags:  0b1 value: 29.443359375
status after convert: 0b1010010
> ch18 got flags:  0b1 value: 21.84765625
status after convert: 0b1010100
> ch20 got flags:  0b1 value: 18.8779296875
```

(I was holding onto CH16 here).

### 7 Dec 2026
- Changed static IP to **`128.101.218.96`** and connected board to space-physics network.
  - I can reach it from laptop on eduroam.
- Installed:
  - `uv`
  - `juliaup`
  - `tree`
  - `eza`
  - `sqlite3`
  - `atop`

- Planning architecture of the display software. There will be a reader Python process that puts data into SQLite. There will be (TBR) a Bonito/WGLMakie process that reads from SQLite and makes a LAN webpage.
- Have a healthy, working reader script in `soft/sense/read/ltc2983_rd.py`.
- Later, found that I can `netcat` between arbitrary ports on two machines on space physics network. Can't get in from the outside, but should be able to host WGLMakie stuff within the network. Good.

### 10 Dec 2026
- Cleared out a bunch of unused locales data from /usr/share/locale. Now have 1.5 GB free. Most of the eMMC usage is in the Julia folder (1.9 GB), the rest is tied up in /usr installs and in /var/swap.

### 15 Dec 2026
- Have working services (`systemd`) for writing database and displaying on server (on space physics network `128.101.218.96:3030`).
