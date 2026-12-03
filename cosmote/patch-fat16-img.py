#!/usr/bin/env python3
"""Read or patch files inside the FAT16 boot partition of a disk image
(e.g. devmfc debian-on-amlogic .img) without mounting.

Layout for devmfc images: MBR, FAT16 partition at sector 32768 (16 MiB).

Usage:
  python patch-fat16-img.py <image> list                    - list root dir entries
  python patch-fat16-img.py <image> get <name> <out>        - extract file
  python patch-fat16-img.py <image> put <name> <file>       - replace file content
        (file must already exist and fit in its current cluster chain)
"""
import struct, sys

PART_SECTOR = 32768

def load(image):
    f = open(image, "rb")
    f.seek(PART_SECTOR * 512)
    return f.read()

def parse(part):
    bps   = struct.unpack("<H", part[11:13])[0]
    spc   = part[13]
    resvd = struct.unpack("<H", part[14:16])[0]
    nfats = part[16]
    rootn = struct.unpack("<H", part[17:19])[0]
    fatsz = struct.unpack("<H", part[22:24])[0]
    root_off = (resvd + nfats * fatsz) * bps
    data_off = root_off + rootn * 32
    ents = []
    lfn = ""
    for i in range(rootn):
        e = part[root_off + i * 32: root_off + i * 32 + 32]
        if e[0] == 0:
            break
        if e[0] == 0xE5:
            lfn = ""
            continue
        if e[11] == 0x0F:
            lfn = (e[1:11] + e[14:26] + e[28:32]).decode("utf-16-le", "replace").rstrip("\x00\uffff") + lfn
            continue
        nm = (e[:8].decode("ascii", "replace").strip() + "." + e[8:11].decode("ascii", "replace").strip()).rstrip(".")
        name = lfn if lfn else nm
        lfn = ""
        ents.append({
            "idx": i,
            "name": name,
            "attr": e[11],
            "size": struct.unpack("<I", e[28:32])[0],
            "cl": struct.unpack("<H", e[26:28])[0],
        })
    return dict(bps=bps, spc=spc, root_off=root_off, data_off=data_off, ents=ents)

def cloff(meta, cl):
    return meta["data_off"] + (cl - 2) * meta["spc"] * meta["bps"]

def chain(part, meta, cl):
    # FAT16 table sits at resvd*bps
    resvd = struct.unpack("<H", part[14:16])[0]
    fat_off = resvd * meta["bps"]
    out = []
    while 2 <= cl < 0xFFF8:
        out.append(cl)
        cl = struct.unpack("<H", part[fat_off + cl * 2: fat_off + cl * 2 + 2])[0]
    return out

def main():
    img, cmd = sys.argv[1], sys.argv[2]
    part = bytearray(load(img))
    meta = parse(part)
    if cmd == "list":
        for e in meta["ents"]:
            print(f'{e["idx"]:3} {e["name"]:40} attr={e["attr"]:02x} size={e["size"]:8} cl={e["cl"]} chain={chain(part, meta, e["cl"])}')
        return
    name = sys.argv[3]
    ent = next((e for e in meta["ents"] if e["name"].lower() == name.lower()), None)
    if not ent:
        sys.exit(f"not found: {name}")
    clusters = chain(part, meta, ent["cl"])
    if cmd == "get":
        data = b"".join(bytes(part[cloff(meta, c): cloff(meta, c) + meta["spc"] * meta["bps"]]) for c in clusters)
        open(sys.argv[4], "wb").write(data[: ent["size"]])
        print(f'wrote {sys.argv[4]} ({ent["size"]} bytes)')
    elif cmd == "put":
        new = open(sys.argv[4], "rb").read()
        cap = len(clusters) * meta["spc"] * meta["bps"]
        if len(new) > cap:
            sys.exit(f"file too big: {len(new)} > {cap} (allocated clusters)")
        for i, c in enumerate(clusters):
            chunk = new[i * meta["spc"] * meta["bps"]: (i + 1) * meta["spc"] * meta["bps"]]
            off = cloff(meta, c)
            part[off:off + meta["spc"] * meta["bps"]] = chunk.ljust(meta["spc"] * meta["bps"], b"\0")
        # fix dir entry size
        roff = meta["root_off"] + ent["idx"] * 32 + 28
        part[roff:roff + 4] = struct.pack("<I", len(new))
        imgdata = bytearray(open(img, "rb").read())
        imgdata[PART_SECTOR * 512: PART_SECTOR * 512 + len(part)] = part
        open(img, "wb").write(imgdata)
        print(f'patched {name} -> {len(new)} bytes')

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    main()
