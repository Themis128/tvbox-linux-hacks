#!/usr/bin/env python3
"""Build a u-boot legacy script container (mkimage IH_TYPE_SCRIPT format).

Usage:
  python mkubootscript.py <script.txt> <output>        - wrap script file
  python mkubootscript.py --stdin <output>             - read script from stdin

The output is a valid u-boot image that `source`/`autoscr` will execute.
Equivalent to: mkimage -C none -A arm64 -T script -d <script> <output>
"""
import sys, struct, zlib, time

def mkscript(text: bytes, name: bytes = b"script") -> bytes:
    script = struct.pack(">II", len(text), 0) + text
    while len(script) % 4:
        script += b"\0"
    hdr = struct.pack(
        ">7I4B32s",
        0x27051956,                    # magic
        0,                             # header crc placeholder
        int(time.time()),              # timestamp
        len(script),                   # data size
        0, 0,                          # load addr, entry point
        zlib.crc32(script) & 0xFFFFFFFF,  # data crc
        5,                             # os: linux
        22,                            # arch: aarch64
        6,                             # type: script
        0,                             # compression: none
        name.ljust(32, b"\0"),
    )
    hcrc = zlib.crc32(hdr) & 0xFFFFFFFF
    return hdr[:4] + struct.pack(">I", hcrc) + hdr[8:] + script

if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--stdin":
        text = sys.stdin.buffer.read()
        out = sys.argv[2]
    elif len(sys.argv) == 3:
        text = open(sys.argv[1], "rb").read()
        out = sys.argv[2]
    else:
        print(__doc__)
        sys.exit(1)
    name = out.rsplit("\\", 1)[-1].rsplit("/", 1)[-1].encode()[:31]
    container = mkscript(text, name)
    open(out, "wb").write(container)
    print(f"wrote {out}: {len(container)} bytes")
