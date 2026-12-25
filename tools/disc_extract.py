#!/usr/bin/env python3
"""Extract the files the build needs from a raw (2352-byte sector) disc image into dumps/disc/.

    python3 tools/disc_extract.py IMAGE.bin

Only the exe and the stage overlays (the sources configs/USA/include_bin*.txt name) are written.
It stands in for dumpsxiso, which has no macOS release."""
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    f = open(sys.argv[1], "rb")

    def read(lba, size):
        out = bytearray()
        while len(out) < size:
            f.seek(lba * 2352)
            sector = f.read(2352)
            if len(sector) != 2352 or sector[:12] != b"\0" + b"\xff" * 10 + b"\0":
                sys.exit("not a raw 2352-byte sector image (sector %d)" % lba)
            out += sector[24:24 + 2048]
            lba += 1
        return bytes(out[:size])

    def files(lba):
        """The files of one directory (its size is in its own "." record)."""
        size = struct.unpack_from("<I", read(lba, 2048), 10)[0]
        data = read(lba, size)
        for base in range(0, size, 2048):
            pos = base
            while pos < base + 2048 and data[pos]:
                rec = data[pos:pos + data[pos]]
                pos += data[pos]
                if not rec[25] & 2:
                    name = rec[33:33 + rec[32]].decode("ascii").split(";")[0]
                    yield name, struct.unpack_from("<I", rec, 2)[0], struct.unpack_from("<I", rec, 10)[0]

    def walk(table):
        """Every file, by the path table: the disc's root directory does not list AAA."""
        dirs, pos = [], 0
        while pos < len(table) and table[pos]:
            n = table[pos]
            lba, parent = struct.unpack_from("<IH", table, pos + 2)
            name = table[pos + 8:pos + 8 + n].decode("ascii").strip("\0")
            dirs.append(dirs[parent - 1] + name + "/" if name else "")
            pos += 8 + n + (n & 1)
            for fname, flba, size in files(lba):
                yield dirs[-1] + fname, flba, size

    pvd = read(16, 2048)
    if pvd[1:6] != b"CD001":
        sys.exit("no ISO9660 volume descriptor")
    table = read(struct.unpack_from("<I", pvd, 140)[0], struct.unpack_from("<I", pvd, 132)[0])
    for path, lba, size in walk(table):
        if path != "SLUS_011.93" and not path.startswith("AAA/3.PRO/"):
            continue
        dst = os.path.join(ROOT, "dumps", "disc", path)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, "wb") as out:
            out.write(read(lba, size))
        print("%8d %s" % (size, path))


if __name__ == "__main__":
    main()
