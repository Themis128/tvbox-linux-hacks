# tvbox-linux-hacks

Unlocking and running Debian Linux on two locked Android TV boxes.

```
        ┌─────────────────┐            ┌──────────────────┐
        │  WonderMedia    │            │   Cosmote TV     │
        │  "TV_BOX" wmid  │            │   Box V2 HY4415  │
        │  Android 4.2.1  │            │   Android TV 10  │
        └───────┬─────────┘            └────────┬─────────┘
                │ rooted (suw backdoor)         │ locked (no root)
                │ full NAND dump                │ wireless paths DEAD
                ▼                               ▼
        ┌─────────────────┐            ┌──────────────────┐
        │  Debian bullseye│            │  Debian image    │
        │  armhf on USB   │            │  ready on stick  │
        └─────────────────┘            └──────────────────┘
                │                               │
                └──────── UART console ─────────┘
                        (shared unlock path)
```

Goal: repurpose the boxes as low-power, always-on Linux helpers to
offload featherweight services (DNS/cron/bot endpoints/health checks)
from a Pi 5.

---

## 1. The hardware

```
┌──────────────────────────┬──────────────────────────┬──────────────────────────┐
│                          │  WonderMedia "TV_BOX"    │  Cosmote TV Box V2       │
├──────────────────────────┼──────────────────────────┼──────────────────────────┤
│ Board                    │  wmid (Eken_TV)          │  Skyworth HY4415-DT-G    │
│ SoC                      │  WonderMedia WMT         │  Amlogic S905X4 (SC2)    │
│ CPU                      │  2× Cortex-A9 ~1.5GHz    │  4× Cortex-A55 @2GHz     │
│ Arch                     │  armv7l (32-bit)         │  aarch64 (64-bit)        │
│ RAM                      │  1 GB (886M visible)     │  2 GB                    │
│ Flash                    │  ~4-8GB SPI-NAND (MTD)   │  16 GB eMMC              │
│ OS                       │  Android 4.2.1 test-keys │  Android TV 10 release   │
│ Kernel                   │  3.4.5 (Dec 2013)        │  4.9.180                 │
│ Net                      │  Ethernet (cdc_ether)    │  Ethernet + WiFi         │
│ adb                      │  open :5555, no auth     │  "Wireless debugging"    │
│                          │                          │  toggle → :5555 + RSA    │
│ Root                     │  suw backdoor            │  none                    │
│ Signature checks         │  NONE                    │  releasekey everywhere   │
│ SD slot                  │  yes (SD0 enabled)       │  none                    │
└──────────────────────────┴──────────────────────────┴──────────────────────────┘
```

---

## 2. WonderMedia box — the Debian port

### 2.1 Root access — built-in backdoor

The box ships with WonderMedia's property-gated `su` (`/system/xbin/suw`,
setuid root):

```
adb shell
setprop debug.su.force 1        # flips the gate
suw -c /path/to/script.sh       # runs as uid=0
# "su: su successfully" = root granted
```

Not persistent across reboot (props are wiped) — re-arm each boot.
`/sdcard` is a noexec fuse mount: copy scripts to `/data/local/tmp` and
`chmod +x` before `suw -c`.

### 2.2 Flash layout (MTD)

```
 MTD part   size    content                      dumped?
 ─────────────────────────────────────────────────────────
 mtd0       320K    u-boot-SF (primary loader)    yes
 mtd1       64K     u-boot env (PLAINTEXT)        yes
 mtd2       64K     u-boot env (backup copy)      yes
 mtd3       64K     w-load                        yes
 mtd4       16M     logo                          —
 mtd5       16M     boot      (ANDROID! bootimg)  yes
 mtd6       16M     recovery  (ANDROID! bootimg)  yes ← we flash here
 mtd7       16M     misc      (BCB flags)         yes
 mtd8       64M     keydata                       —
 mtd9       768M    system                        on box
 mtd10      512M    cache                         on box
 mtd11      2.7G    data                          too big, skipped
```

Block nodes: `/dev/block/mtdblockN` (not `/dev/mtdblockN`).

### 2.3 The boot chain — decoded from plaintext env

```
 power on
     │
     ▼
 BootROM (ROM) ──► u-boot-SF (mtd0)
                        │
                        │ reads env (mtd1/mtd2) + misc BCB (mtd7)
                        │
              bootcmd = run ${boot-method}; run boot-kernel
                        │
        ┌───────────────┴────────────────┐
        ▼                                ▼
 boot-method=                boot-method=
 boot-nand-ota-normal         boot-nand-ota-recovery
        │                                │
        ▼                                ▼
 nandrw boot ${boot-NAND_ofs}   nandrw boot ${recov-NAND_ofs}
 (mtd5 → kernel@0x01000000,     (mtd6 → same addresses)
        ramdisk@0x02000000)
        │                                │
        └───────────────┬────────────────┘
                        ▼
              bootm ${load-addr-kernel}
              bootargs: root=/dev/ram0 rw
                        initrd=0x02000000,0x<size>
                        console=ttyS0,115200n8 init=/init
                        │
                        ▼
              kernel 3.4.5 → initramfs → /init
```

**Key discovery:** `boot-method` is a *persisted* env variable. After
`adb reboot recovery`, the env copy in mtd1 shows
`boot-method=boot-nand-ota-recovery` — every subsequent power-on boots
mtd6 until something sets it back. **No signature checks anywhere in the
chain.**

### 2.4 The Debian build

```
  WSL Ubuntu-24.04                    USB stick (16GB)
 ┌────────────────────┐         ┌────────────────────────┐
 │ debootstrap        │         │ sdg1: 256MB FAT32      │
 │  --arch=armhf      │──copy──►│      WMTBOOT           │
 │  --foreign bullseye│         │ sdg2: 15.5GB ext4      │
 │  + qemu-arm-static │         │      rootfs (332MB)    │
 │    second-stage    │         └────────────────────────┘
 │ + ifupdown openssh │
 │   busybox-static   │         Debian: sysvinit (no
 │   sysvinit-core    │         systemd — kernel 3.4),
 │ + box's .ko mods   │         sshd, dhcp on eth0,
 │   → /lib/modules   │         root / tvbox
 └────────────────────┘

 initramfs (newc cpio.gz, ~845KB):
   /init            — rescue script (this repo: wmbox/initramfs-init)
   /bin/busybox     — static ARM from busybox-static pkg
   mounts /dev/sda2 → switch_root → /sbin/init (sysvinit)

 bootimg repack:
   stock kernel.bin (uImage from mtd5) + our ramdisk
   → ANDROID! header (same addrs as stock:
     kernel 0x10008000, ramdisk 0x11000000, page 0x800)
   → dd to /dev/block/mtdblock6 via suw
```

### 2.5 Where it stands

The box loops into mtd6 on every power-on (persisted
`boot-method=boot-nand-ota-recovery`). Screen stays on u-boot's red
framebuffer text — kernel console is `ttyS0` only, so a running kernel
is invisible. Untestable state without serial → **UART unlock needed**:

```
  u-boot console at 115200:
    => setenv boot-method boot-nand-ota-normal
    => saveenv
    => reset
  → Android boots → adb → reflash instrumented initramfs
    (init writes DEBUG.txt + dmesg to stick's FAT partition,
     making boot failures visible without serial)
```

Wireless paths tried and **confirmed dead**: `wmt_scriptcmd` on USB FAT,
`wmt_scriptcmd` on SD FAT (root), `FirmwareInstall/` folder structure
with `autorun.1.wmt`/`autorun.2.wmt`, mmc 0/1/2 device variants.
This u-boot build appears to lack the removable-media script hook.

---

## 3. Cosmote HY4415 — unlock research (all wireless paths DEAD)

Verified against recovery, u-boot env tricks, and a real
`aml_image_v2_packer`-built update.img — do not retry:

```
  path                                  result
  ─────────────────────────────────────────────────────────────
  zip update + signed zip               releasekey-only recovery
  zip update + burn ini/update.img      ignored → zip verify
  --usb_burning recovery param          "no command" (unsupported)
  aml_autoscript (valid mkimage img)    never executes — hooks gone
  boot_mode="autoscript"/"AUTOSCRIPT"   invalid → general boot
  SD card boot                          NO SD slot on HY4415
                                        (mmc hosts: emmc + sdio=WiFi)
```

Valid `check_udisk.cfg` `boot_mode` values (only 4):
`general` · `zip update` · `boot flash recovery` · `pc burning`

**Useful discovery that works:** wireless payload delivery —
`factory_update_param.aml` → `--update_package=/sdcard/...` makes
recovery auto-install a zip from *internal storage*, pushable via adb
with no USB stick. Signature still gates execution.

### Remaining hardware paths

```
  A) USB-TTL serial (~€3, or ESP32 bridge — see §4)
     UART pads → u-boot console + recovery root shell
     (uid=0 confirmed on same platform family: kernel 4.9.180,
      u-boot 2015.01) → dd env → permanent USB boot
     
  B) male-male USB-A cable (~€2)
     boot_mode="pc burning" → box appears as WorldCup Device
     → Amlogic USB Burning Tool → full flash control
     (zero disassembly)
```

---

## 4. ESP32 as USB-TTL adapter

No dedicated adapter needed — an ESP32 dev board is a USB-UART bridge:

```
        PC (WS)                        target box PCB
   ┌──────────────┐                    ┌──────────────┐
   │   USB port   │                    │              │
   └──────┬───────┘                    │   UART pads: │
          │ USB                       │              │
   ┌──────▼───────┐                   │   ○ TX ──────┼──┐
   │  ESP32 dev   │                   │   ○ RX ──────┼──┼──┐
   │  board       │                   │   ○ GND ─────┼──┼──┼──┐
   │              │                   │   ○ 3V3 (skip)    │  │  │
   │  EN ●────────┼── jumper ──┐      └──────────────┘  │  │  │
   │  GND ●───────┼──◄─────────┘  (holds ESP32 in       │  │  │
   │              │              reset → passthrough)   │  │  │
   │  TX0 ●───────┼─────────────────────────────────────┘  │  │
   │  RX0 ●───────┼────────────────────────────────────────┘  │
   │  GND ●───────┼───────────────────────────────────────────┘
   └──────────────┘      (GND may share the EN wire's net)
```

- `EN`→`GND` holds the ESP32 chip in reset; the onboard USB-serial
  chip (CH340/CP2102) passes straight through to TX0/RX0.
- **Straight wiring, NOT crossed** — `TX0`→`TX`, `RX0`→`RX`
  (labels are from the ESP32's perspective).
- **Never connect VCC** — box is self-powered.
- Serial: **115200 8N1**.

Reference: <https://esphome.io/guides/devboard_as_flasher/>

---

## 5. Repo contents

```
wmbox/
  initramfs-init        rescue init: debug dump → find rootfs → switch_root
  dump.sh               full-MTD dd over root adb
  flash-mtd6.sh         dd bootimg → /dev/block/mtdblock6
  uboot-env-mtd1.txt    decoded plaintext u-boot environment
  images/
    uart_wiring_pro.jpg   full wiring diagram: UCC33 pads ↔ ESP32-S3 pins + key
    tvbox_uart_marked.jpg TV03M board photo, UART header marked
    esp32_pins_marked.jpg ESP32-S3-DevKitC-1 pins marked (TX/RX/G/RST)
```

Note: board PCB is `TV03M V2 2014.3.19`; UART console = unpopulated
4-pin header **UCC33** (right edge, beside NAND), TX/RX silkscreened,
115200 8N1 @ 3.3V. ESP32 used: ESP32-S3-DevKitC-1 v1.0 — use the
"UART" USB-C port (native "USB" port does NOT bridge TX/RX).
cosmote/
  mkubootscript.py      pure-Python mkimage -T script (u-boot script imgs)
  patch-fat16-img.py    raw FAT16 partition editor (Windows can't mount it)
  probe-box.py          LAN scanner for the box's :6466 remote port
```

## Next steps (backlog)

1. UART on WonderMedia → `boot-method=normal` → adb → instrumented
   initramfs → Debian live on the box.
2. UART on Cosmote → env edit → permanent USB boot of Debian arm64.
3. Wire both as low-power satellite services hosts.
