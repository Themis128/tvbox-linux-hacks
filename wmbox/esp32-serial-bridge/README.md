# ESP32-S3 serial bridge tooling (MicroPython)

The CP2102N passthrough cannot decode the WM UART levels — use the
ESP32's own UART instead. Flash MicroPython, then:

- `wb.py` — persistent bridge module: `import wb; print(wb.cmd('ls'))`
  background RX thread + ring buffer, copy to device once:
  `mpremote connect COM3 cp wb.py :wb.py`
- `watch_boot.py` — waits for DC power-cycle, captures full boot log
  to `cap.txt` on the device
- `probe_uart.py` — first clean decode of the console (proof of wiring)
- `probe_hist.py` — bit-timing histogram: confirms exact baud from the
  pulse-width ladder (9/17/26/34/43/52 us = 115200)

Usage: `mpremote connect COM3 run watch_boot.py` then power-cycle box.
UART1: rx=GPIO1 (box TX/pad2), tx=GPIO2 (box RX/pad3), GND=pad1.

## boot.py — WiFi serial bridge appliance (fine-tuned)

Copy to device as `boot.py` — on every reset it joins the WiFi and
exposes UART1 as a raw TCP serial port:

```
  telnet/nc <esp32-ip> 8023   = bidirectional UART1 console
  UART1: rx=GPIO1 tx=GPIO2 (box TX/RX), edit SSID/PASS in boot.py
```

Architecture notes (learned the hard way):
- bridge runs in a `_thread` — main thread MUST return to REPL or you
  lose USB management (ctrl+c hammering over pyserial can recover it,
  but don't rely on that)
- recovery from a blocking boot.py: pyserial write `\x03` x6 then
  paste-mode write the fixed file (mpremote's raw-repl entry timing
  can't crack a running loop)
