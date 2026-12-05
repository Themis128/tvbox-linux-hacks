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
