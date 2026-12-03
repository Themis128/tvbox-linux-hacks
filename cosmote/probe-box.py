#!/usr/bin/env python3
"""Probe the Cosmote TV box (Skyworth HY4415 / S905X4) on the LAN.

- scans 192.168.1.0/24 for port 6466 (Android TV Remote) to find its IP
- reports open ports of interest and OS fingerprint (TTL)
"""
import socket, concurrent.futures, sys, subprocess, re, struct

PORTS = [22, 5555, 5554, 6466, 6467, 8008, 8009, 8080, 43005]
SUBNET = sys.argv[1] if len(sys.argv) > 1 else "192.168.1"

def probe(ip):
    s = socket.socket(); s.settimeout(0.4)
    try:
        s.connect((ip, 6466)); s.close(); return ip
    except OSError:
        return None

def portscan(ip):
    open_ports = []
    for p in PORTS:
        s = socket.socket(); s.settimeout(0.4)
        try:
            s.connect((ip, p)); open_ports.append(p)
        except OSError:
            pass
        s.close()
    return open_ports

if __name__ == "__main__":
    with concurrent.futures.ThreadPoolExecutor(60) as ex:
        hits = [r for r in ex.map(probe, [f"{SUBNET}.{i}" for i in range(2, 255)]) if r]
    if not hits:
        print("no Android-TV device (port 6466) found on subnet")
        sys.exit(1)
    for ip in hits:
        ports = portscan(ip)
        print(f"{ip}: 6466 open (Android TV Remote). other open ports: {ports}")
        out = subprocess.run(["ping", "-n", "1", "-w", "1500", ip], capture_output=True, text=True).stdout
        ttl = re.search(r"TTL=(\d+)", out)
        print(f"  ping TTL={ttl.group(1) if ttl else '?'} (64=android/linux, 128=windows)")
