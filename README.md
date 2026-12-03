# tvbox-linux-hacks

Unlocking and running Debian Linux on two locked Android TV boxes — a
WonderMedia `wmid` box (Android 4.2.1) and a Cosmote TV Box V2 (Skyworth
HY4415, Amlogic S905X4, Android TV 10).

Goal: repurpose them as low-power always-on Linux helpers (offload
featherweight services from a Pi 5).

## Status

| Box | SoC | Root | Debian | Path |
|-----|-----|------|--------|------|
| WonderMedia `wmid` | dual Cortex-A9, 1 GB | `suw` backdoor (debug.su.force) | built, flashed to mtd6 — boot loop pending UART fix | root + full flash dump done |
| Cosmote HY4415 | Amlogic S905X4, 2 GB | none (production build) | image ready on stick | needs UART or male-male USB cable |

## wmbox/ — WonderMedia → Debian armhf

Complete walkthrough of a near-working Debian port:

- **Root**: built-in `suw` backdoor — `setprop debug.su.force 1` then `suw`
  (survives as `su: su successfully`, re-arm after reboot).
- **Full MTD dump** via `dd` over root adb — u-boot env is *plaintext*.
- **u-boot env decoded**: `nandrw boot` loads a standard `ANDROID!` bootimg
  from mtd5/mtd6, `bootm` — **no signature checks anywhere**.
- **Debian armhf rootfs** via `debootstrap` (bullseye + sysvinit — kernel is
  3.4.5, no systemd) + busybox-static initramfs that mounts a USB-stick ext4
  partition and `switch_root`s into Debian.
- Flash to mtd6 (recovery partition) keeps Android on mtd5 intact —
  in theory. Currently the box loops into mtd6 because
  `boot-method=boot-nand-ota-recovery` persisted in env — needs a UART
  console to fix (see BACKLOG below).

Files: `initramfs-init` (the rescue/rootfs init), `dump.sh`,
`flash-mtd6.sh`, `uboot-env-mtd1.txt` (decoded env).

## cosmote/ — Cosmote HY4415 unlock research

Everything learned fighting Skyworth's locked bootloader, all
wireless-only paths **verified dead** — documented so nobody retries them:

- Recovery trusts only Cosmote `releasekey` — testkey-signed zips rejected.
- `check_udisk.cfg` `boot_mode=` values: only `general`, `zip update`,
  `boot flash recovery`, `pc burning` are valid (AUTOSCRIPT/autoscript
  fall through to general boot).
- `--usb_burning` param → "no command" — unsupported.
- `aml_autoscript` (valid mkimage script) → never executes, hooks stripped.
- Delivery channel works though: `factory_update_param.aml` +
  `--update_package=/sdcard/x.zip` auto-installs from internal storage —
  files pushable wirelessly via adb.
- **Remaining unlock paths (hardware required)**:
  1. USB-TTL adapter → UART pads → u-boot console + recovery root shell
     (uid=0 verified on same platform family: kernel 4.9.180, u-boot 2015.01)
  2. Male-male USB-A cable → `boot_mode="pc burning"` → Amlogic Burning Tool

Files: `mkubootscript.py` (pure-Python mkimage `-T script`),
`patch-fat16-img.py` (raw FAT16 partition editor — Windows can't mount it),
`probe-box.py` (LAN scanner for the box's :6466 remote port).

## ESP32 as USB-TTL adapter

No dedicated adapter needed — an ESP32 dev board works:

1. Jumper `EN` → `GND` (holds the ESP32 in reset).
2. Board's USB-serial chip (CH340/CP2102) now talks straight to the
   `TX0`/`RX0` header pins.
3. Wire **straight** (labels are from ESP32's view): `TX0`→box `TX`,
   `RX0`→box `RX`, shared `GND`. Never VCC.
4. Serial at 115200 8N1.

Reference: <https://esphome.io/guides/devboard_as_flasher/>

## Backlog / next steps

- UART console on WonderMedia box → `setenv boot-method boot-nand-ota-normal`
  → Android → adb → reflash instrumented initramfs (writes DEBUG.txt to the
  stick so boot failures are visible) → Debian.
- Same adapter → Cosmote u-boot/recovery console → env edit → permanent
  USB boot of the devmfc Debian image.
