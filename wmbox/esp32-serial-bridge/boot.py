# ESP32-S3 boot.py - WiFi serial bridge (threaded - REPL stays available)
# UART1 (rx=GPIO1, tx=GPIO2) <-> TCP port 8023
# Fix 2026-12-05: close sockets properly - leaked srv caused EADDRINUSE loop
import _thread
import socket
import time

import network
from machine import UART

# WiFi creds live in bridge_secrets.py on the DEVICE (gitignored — never commit).
# Copy bridge_secrets.example.py -> bridge_secrets.py, fill in, then:
#   mpremote cp bridge_secrets.py :
try:
    from bridge_secrets import SSID, PASS
except ImportError:
    SSID = ""
    PASS = ""
PORT = 8023


def wifi_connect(timeout_s=15):
    w = network.WLAN(network.STA_IF)
    w.active(True)
    if not w.isconnected():
        w.connect(SSID, PASS)
        t = time.ticks_ms()
        while not w.isconnected():
            if time.ticks_diff(time.ticks_ms(), t) > timeout_s * 1000:
                return None
            time.sleep_ms(250)
    return w.ifconfig()[0]


def client_loop(cl, u):
    # keepalive so a dead peer is eventually detected even when the UART
    # is idle and no write ever fails
    try:
        cl.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
    except Exception:
        # MicroPython builds without SO_KEEPALIVE raise AttributeError, not
        # OSError - and an uncaught error here kills the whole bridge per client
        pass
    cl.settimeout(0.05)
    try:
        while True:
            try:
                d = cl.recv(256)
                if not d:
                    return
                u.write(d)
            except OSError as e:
                # only swallow read-timeout (EAGAIN/ETIMEDOUT); a real
                # error (ECONNRESET etc.) means the client is gone
                if e.errno not in (11, 110):
                    return
            r = u.read()
            if r:
                try:
                    cl.write(r)
                except OSError:
                    return
            time.sleep_ms(5)
    finally:
        try:
            cl.close()
        except Exception:
            pass


def serve_once(u):
    srv = socket.socket()
    try:
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind(("0.0.0.0", PORT))
        srv.listen(1)
        srv.settimeout(2)
        w = network.WLAN(network.STA_IF)
        while True:
            if not w.isconnected():
                return  # let bridge_thread re-associate and rebind
            try:
                cl, addr = srv.accept()
            except OSError:
                # accept timeout or transient error - keep serving
                continue
            print("serial client connected")
            client_loop(cl, u)
            print("serial client disconnected")
    finally:
        try:
            srv.close()
        except Exception:
            pass


def bridge_thread():
    u = UART(1, 115200, rx=1, tx=2)
    u.init(115200, bits=8, parity=None, stop=1, rx=1, tx=2, timeout=0)
    fails = 0
    while True:
        try:
            w = network.WLAN(network.STA_IF)
            if not w.isconnected():
                ip = wifi_connect()
                if not ip:
                    time.sleep(5)
                    continue
            serve_once(u)
        except Exception as e:
            fails += 1
            print("bridge restart:", e)
            time.sleep(2 * fails if fails < 5 else 10)


ip = wifi_connect()
print("serial-bridge ip:", ip, "port:", PORT)
if ip:
    _thread.start_new_thread(bridge_thread, ())
print("boot done - REPL available")
