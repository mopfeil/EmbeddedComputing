"""Build one .uf2 file: MicroPython firmware + a file system containing main.py.

The Wokwi simulator in VS Code loads a firmware file, but has no way to copy
main.py onto the Pico. This script does what Wokwi in the browser does: it
creates the LittleFS file system of MicroPython with main.py inside and
appends it to the firmware. The Pico then runs main.py after reset.

    python make_uf2.py                 # downloads MicroPython once, writes build/main.uf2

Needs only Python 3 (no packages): the LittleFS image is written by lfs_image()
below, so no C compiler is needed (littlefs-python has no wheels for MSYS2).
"""
import pathlib
import struct
import sys
import urllib.request
import zlib

FIRMWARE_URL = "https://micropython.org/resources/firmware/RPI_PICO-20260824-v1.29.0.uf2"
FS_START = 0x10000000 + (2048 - 1408) * 1024   # RPI_PICO: last 1408 KB of the 2 MB flash
BLOCK = 4096
FAMILY_RP2040 = 0xE48BFF56

BLOCK_COUNT = 1408 * 1024 // BLOCK
PROG = 256                                       # prog_size as rp2 _boot.py


def lfs_image(files):
    """LittleFS v2.1 image: root directory (blocks 0/1) holding the given files.

    Written as one compacted commit, as littlefs itself would leave it. The
    file contents are CTZ skip lists in blocks 2, 3, ... (format: littlefs SPEC.md).
    """
    img = bytearray(b"\xff" * (BLOCK * BLOCK_COUNT))
    entries = [(0x0FF, b"littlefs",                                  # superblock: id 0
                0x201, struct.pack("<6I", 0x00020001, BLOCK, BLOCK_COUNT, 255, 0x7FFFFFFF, 1022))]
    nxt = 2                                                          # next free block
    for f in sorted(files, key=lambda f: f.name.encode()):            # ids sorted by name
        data = f.read_bytes()
        if not data:
            entries.append((0x001, f.name.encode(), 0x201, b""))     # empty inline file
            continue
        blocks, pos, n = [], 0, 0
        while pos < len(data):                                       # block n of the file:
            ptrs = 0 if n == 0 else (n & -n).bit_length()            # ctz(n)+1 back pointers
            head = b"".join(struct.pack("<I", blocks[n - (1 << i)]) for i in range(ptrs))
            chunk = data[pos:pos + BLOCK - len(head)]
            img[nxt * BLOCK:nxt * BLOCK + len(head) + len(chunk)] = head + chunk
            blocks.append(nxt)
            nxt, pos, n = nxt + 1, pos + len(chunk), n + 1
        entries.append((0x001, f.name.encode(), 0x202, struct.pack("<II", blocks[-1], len(data))))
    if nxt > BLOCK_COUNT:
        sys.exit("files too big for the file system")

    meta, ptag = bytearray(struct.pack("<I", 1)), 0xFFFFFFFF         # revision 1

    def tag(typ, id_, payload, length=None):
        nonlocal ptag
        t = (typ << 20) | (id_ << 10) | (len(payload) if length is None else length)
        meta.extend(struct.pack(">I", t ^ ptag) + payload)          # tags are XOR-chained
        ptag = t

    for id_, (ntype, name, stype, sdata) in enumerate(entries):
        tag(ntype, id_, name)
        tag(stype, id_, sdata)
    end = -(-(len(meta) + 8) // PROG) * PROG                          # commit ends on a prog unit
    tag(0x500, 0x3FF, b"", end - len(meta) - 4)                       # CRC tag, padding included
    meta += struct.pack("<I", zlib.crc32(meta) ^ 0xFFFFFFFF)          # littlefs: no final XOR
    img[:len(meta)] = meta                                            # block 1 stays erased
    return bytes(img)


here = pathlib.Path(__file__).parent
build = here / "build"
build.mkdir(exist_ok=True)
firmware = build / pathlib.Path(FIRMWARE_URL).name
if not firmware.exists():
    print("downloading", FIRMWARE_URL)
    urllib.request.urlretrieve(FIRMWARE_URL, firmware)

# 1. LittleFS image with main.py (and any further .py files given on the command line)
image = lfs_image([here / "main.py"] + [pathlib.Path(p) for p in sys.argv[1:]])
image = image.rstrip(b"\xff")
image += b"\xff" * (-len(image) % 256)

# 2. convert the image to UF2 blocks (256 data bytes each) and append them
old = firmware.read_bytes()
old_blocks = [old[i:i + 512] for i in range(0, len(old), 512)]
data = [image[i:i + 256] for i in range(0, len(image), 256)]
total = len(old_blocks) + len(data)
blocks = []
for n, blk in enumerate(old_blocks):                      # renumber firmware blocks
    blocks.append(blk[:20] + struct.pack("<II", n, total) + blk[28:])
for n, chunk in enumerate(data, start=len(old_blocks)):
    header = struct.pack("<IIIIIIII", 0x0A324655, 0x9E5D5157, 0x2000,
                         FS_START + (n - len(old_blocks)) * 256, 256, n, total, FAMILY_RP2040)
    blocks.append(header + chunk + b"\x00" * (476 - 256) + struct.pack("<I", 0x0AB16F30))

out = build / "main.uf2"
out.write_bytes(b"".join(blocks))
print(f"{out}: firmware + {len(image) // 1024} KB file system with main.py")
