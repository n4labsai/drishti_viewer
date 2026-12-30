#!/usr/bin/env python3
"""Generate Wave 12 image fixtures: SVG, BMP, TIFF, ICO/CUR, WebP, AVIF, HEIC."""

from __future__ import annotations

import struct
import subprocess
from io import BytesIO
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent


def write(path: Path, data: bytes) -> None:
    path.write_bytes(data)


def rgb_image(w: int, h: int, color=(220, 40, 60)) -> Image.Image:
    img = Image.new("RGB", (w, h), color)
    px = img.load()
    for y in range(h):
        for x in range(w):
            px[x, y] = ((x * 7 + color[0]) % 256, (y * 11 + color[1]) % 256, (x + y + color[2]) % 256)
    return img


def bmp_file(dib: bytes, pixels: bytes, palette: bytes = b"", off_extra: int = 0) -> bytes:
    off = 14 + len(dib) + len(palette) + off_extra
    size = off + len(pixels)
    return b"BM" + struct.pack("<IHHI", size, 0, 0, off) + dib + palette + pixels


def info_dib(w: int, h: int, bits: int, compression: int = 0, size_image: int = 0, clr_used: int = 0, extra: bytes = b"") -> bytes:
    header_size = 40 + len(extra)
    return struct.pack(
        "<IiiHHIIiiII",
        header_size,
        w,
        h,
        1,
        bits,
        compression,
        size_image,
        2835,
        2835,
        clr_used,
        0,
    ) + extra


def row_stride(w: int, bits: int) -> int:
    return ((w * bits + 31) // 32) * 4


def pack_rgb24(img: Image.Image, top_down: bool = False) -> bytes:
    w, h = img.size
    stride = row_stride(w, 24)
    rows = []
    px = img.load()
    ys = range(h) if top_down else range(h - 1, -1, -1)
    for y in ys:
        row = bytearray()
        for x in range(w):
            r, g, b = px[x, y]
            row += bytes((b, g, r))
        row += b"\x00" * (stride - len(row))
        rows.append(bytes(row))
    return b"".join(rows)


def write_svg() -> None:
    svg = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="64" height="48" viewBox="0 0 64 48">
  <title>Drishti Wave 12 SVG</title>
  <desc>Read-only SVG fixture with shapes, text, and an embedded PNG.</desc>
  <rect x="2" y="2" width="28" height="20" fill="#e11d48"/>
  <circle cx="48" cy="14" r="10" fill="#2563eb"/>
  <ellipse cx="20" cy="36" rx="12" ry="8" fill="#059669"/>
  <line x1="36" y1="28" x2="60" y2="44" stroke="#ca8a04" stroke-width="2"/>
  <polygon points="40,32 52,32 46,44" fill="#7c3aed"/>
  <path d="M4 44 L12 30 L20 44 Z" fill="#0f766e"/>
  <text x="4" y="16">Hello SVG</text>
  <image href="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==" x="56" y="2" width="6" height="6"/>
  <script>alert('no')</script>
</svg>
"""
    write(ROOT / "sample.svg", svg.encode("utf-8"))
    write(ROOT / "truncated.svg", b"<svg width='10' height='10'><rect")
    write(ROOT / "corrupt.svg", b"<svg><not-closed")


def write_bmps() -> None:
    img = rgb_image(32, 24)
    img.save(ROOT / "sample.bmp", format="BMP")

    pixels = pack_rgb24(img, top_down=False)
    write(ROOT / "sample_info.bmp", bmp_file(info_dib(32, 24, 24, size_image=len(pixels)), pixels))

    top = pack_rgb24(img, top_down=True)
    write(ROOT / "sample_topdown.bmp", bmp_file(info_dib(32, -24, 24, size_image=len(top)), top))

    # 8-bit paletted
    pal_img = img.convert("P", palette=Image.ADAPTIVE, colors=16)
    pal_img.save(ROOT / "sample_p8.bmp", format="BMP")

    # 1-bit
    bw = img.convert("1")
    bw.save(ROOT / "sample_p1.bmp", format="BMP")

    # 4-bit
    p4 = img.convert("P", palette=Image.ADAPTIVE, colors=16)
    p4.save(ROOT / "sample_p4.bmp", format="BMP", bits=4)

    # 32-bit
    rgba = img.convert("RGBA")
    rgba.save(ROOT / "sample_p32.bmp", format="BMP")

    # CORE header 12-byte DIB, 24-bit
    core = struct.pack("<IHHHH", 12, 8, 8, 1, 24)
    core_img = rgb_image(8, 8, (10, 200, 40))
    core_px = pack_rgb24(core_img)
    write(ROOT / "sample_core.bmp", bmp_file(core, core_px))

    # V4 header (108 bytes) with sRGB
    v4_extra = struct.pack("<III", 0x00FF0000, 0x0000FF00, 0x000000FF)  # BI_BITFIELDS masks placeholder overwritten
    # Use BI_RGB V4: 40-byte INFO plus 68 extra = 108
    v4 = info_dib(16, 12, 24, extra=b"\x00" * 68)
    v4 = struct.pack("<I", 108) + v4[4:]
    v4_img = rgb_image(16, 12, (80, 20, 180))
    v4_px = pack_rgb24(v4_img)
    write(ROOT / "sample_v4.bmp", bmp_file(v4, v4_px))

    # V5 header (124 bytes)
    v5 = info_dib(16, 12, 24, extra=b"\x00" * 84)
    v5 = struct.pack("<I", 124) + v5[4:]
    write(ROOT / "sample_v5.bmp", bmp_file(v5, v4_px))

    # 16-bit 555
    w, h = 16, 12
    stride = row_stride(w, 16)
    rows = []
    px = img.resize((w, h)).load()
    for y in range(h - 1, -1, -1):
        row = bytearray()
        for x in range(w):
            r, g, b = px[x, y]
            val = ((r >> 3) << 10) | ((g >> 3) << 5) | (b >> 3)
            row += struct.pack("<H", val)
        row += b"\x00" * (stride - len(row))
        rows.append(bytes(row))
    px16 = b"".join(rows)
    write(ROOT / "sample_p16.bmp", bmp_file(info_dib(w, h, 16, size_image=len(px16)), px16))

    # 16-bit 565 bitfields
    masks = struct.pack("<III", 0xF800, 0x07E0, 0x001F)
    rows = []
    for y in range(h - 1, -1, -1):
        row = bytearray()
        for x in range(w):
            r, g, b = px[x, y]
            val = ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)
            row += struct.pack("<H", val)
        row += b"\x00" * (stride - len(row))
        rows.append(bytes(row))
    px565 = b"".join(rows)
    dib565 = info_dib(w, h, 16, compression=3, size_image=len(px565), extra=masks)
    write(ROOT / "sample_bitfields.bmp", bmp_file(dib565, px565))

    # RLE8: 8x4 image, each row encoded as 8 pixels of one color then EOL
    rle = bytearray()
    palette = b""
    for i in range(4):
        palette += bytes((i * 40, 80, 200 - i * 20, 0))
    for y in range(4):
        rle += bytes((8, y % 4, 0, 0))  # 8 pixels of index, EOL
    rle += bytes((0, 1))
    dib_rle = info_dib(8, 4, 8, compression=1, size_image=len(rle), clr_used=4)
    write(ROOT / "sample_rle8.bmp", bmp_file(dib_rle, bytes(rle), palette))

    # RLE4: 8x2, pairs of pixels
    rle4 = bytearray()
    pal4 = b""
    for i in range(4):
        pal4 += bytes((i * 30, 40 + i * 20, 90, 0))
    for _ in range(2):
        rle4 += bytes((8, 0x12, 0, 0))  # 8 pixels alternating 1 and 2, EOL
    rle4 += bytes((0, 1))
    dib_rle4 = info_dib(8, 2, 4, compression=2, size_image=len(rle4), clr_used=4)
    write(ROOT / "sample_rle4.bmp", bmp_file(dib_rle4, bytes(rle4), pal4))

    write(ROOT / "truncated.bmp", b"BM\x36\x00\x00\x00")
    write(ROOT / "corrupt.bmp", b"BM" + b"\x00" * 20 + b"\xff\xff\xff\xff")


def write_tiffs() -> None:
    img = rgb_image(24, 16, (30, 90, 180))
    img.save(ROOT / "sample.tif", format="TIFF", compression="raw")
    img.save(ROOT / "sample_mm.tif", format="TIFF", compression="raw", tiffinfo={})
    # Force big-endian via Pillow is limited; craft MM from II by rewriting if needed.
    raw = (ROOT / "sample.tif").read_bytes()
    if raw[:2] == b"II":
        # keep sample.tif little-endian; write a crafted MM header file below
        pass
    img.save(ROOT / "sample_packbits.tif", format="TIFF", compression="packbits")
    img.save(ROOT / "sample_lzw.tif", format="TIFF", compression="tiff_lzw")
    img.save(ROOT / "sample_deflate.tif", format="TIFF", compression="tiff_adobe_deflate")
    img.save(ROOT / "sample_jpeg.tif", format="TIFF", compression="jpeg")

    page2 = rgb_image(12, 8, (200, 20, 20))
    img.save(ROOT / "sample_multi.tif", format="TIFF", compression="raw", save_all=True, append_images=[page2])

    write(ROOT / "sample_bigtiff.tif", craft_bigtiff())

    # Craft a minimal MM classic TIFF 4x2 RGB uncompressed
    write(ROOT / "sample_mm.tif", craft_mm_tiff())
    write(ROOT / "truncated.tif", b"II*\x00\x08\x00\x00\x00")
    write(ROOT / "corrupt.tif", b"II*\x00\xff\xff\xff\xff")
    write(ROOT / "corrupt_cycle.tif", craft_cycle_tiff())


def craft_mm_tiff() -> bytes:
    w, h = 4, 2
    pixels = bytes([
        255, 0, 0, 0, 255, 0, 0, 0, 255, 255, 255, 0,
        0, 255, 255, 255, 0, 255, 128, 128, 128, 10, 20, 30,
    ])
    # IFD at offset 8
    # tags: 256,257,258,259,262,273,277,278,279,284
    bits = struct.pack(">HHH", 8, 8, 8)
    tags = []

    def tag(code, typ, count, value_or_off):
        return struct.pack(">HHII", code, typ, count, value_or_off)

    # layout: header 8, IFD, then bits array, then pixels
    ifd_count = 10
    ifd_size = 2 + ifd_count * 12 + 4
    bits_off = 8 + ifd_size
    pix_off = bits_off + len(bits)
    entries = b"".join([
        tag(256, 3, 1, w << 16),
        tag(257, 3, 1, h << 16),
        tag(258, 3, 3, bits_off),
        tag(259, 3, 1, 1 << 16),
        tag(262, 3, 1, 2 << 16),
        tag(273, 4, 1, pix_off),
        tag(277, 3, 1, 3 << 16),
        tag(278, 3, 1, h << 16),
        tag(279, 4, 1, len(pixels)),
        tag(284, 3, 1, 1 << 16),
    ])
    ifd = struct.pack(">H", ifd_count) + entries + struct.pack(">I", 0)
    return b"MM\x00*" + struct.pack(">I", 8) + ifd + bits + pixels


def craft_cycle_tiff() -> bytes:
    # IFD points to itself
    entries = struct.pack(">HHII", 256, 3, 1, 4 << 16)
    entries += struct.pack(">HHII", 257, 3, 1, 4 << 16)
    ifd = struct.pack(">H", 2) + entries + struct.pack(">I", 8)
    return b"II*\x00" + struct.pack("<I", 8) + ifd


def write_icos() -> None:
    img16 = rgb_image(16, 16, (10, 10, 200)).convert("RGBA")
    img32 = rgb_image(32, 32, (200, 10, 10)).convert("RGBA")
    write(ROOT / "sample.ico", craft_multi_ico(img16, img32))
    write(ROOT / "sample_bmp.ico", craft_bmp_ico(img16))
    # CUR: same as ICO but type 2
    ico = (ROOT / "sample_bmp.ico").read_bytes()
    cur = bytearray(ico)
    cur[2] = 2
    write(ROOT / "sample.cur", bytes(cur))
    write(ROOT / "truncated.ico", b"\x00\x00\x01\x00\x02\x00")
    write(ROOT / "corrupt.ico", b"\x00\x00\x01\x00\xff\xff")


def craft_multi_ico(small: Image.Image, large: Image.Image) -> bytes:
    bmp = craft_bmp_ico(small)
    bmp_payload = bmp[6 + 16 :]
    png_buf = BytesIO()
    large.save(png_buf, format="PNG")
    png_payload = png_buf.getvalue()
    count = 2
    offset = 6 + 16 * count
    e1 = struct.pack("<BBBBHHII", small.size[0], small.size[1], 0, 0, 1, 32, len(bmp_payload), offset)
    offset2 = offset + len(bmp_payload)
    e2 = struct.pack("<BBBBHHII", large.size[0], large.size[1], 0, 0, 1, 32, len(png_payload), offset2)
    return struct.pack("<HHH", 0, 1, count) + e1 + e2 + bmp_payload + png_payload


def craft_bigtiff() -> bytes:
    w, h = 8, 4
    pixels = bytes([((x * 20 + y * 10) % 256) for y in range(h) for x in range(w) for _ in range(3)])
    # BigTIFF: II, 43, offset size 8, reserved 0, first IFD at 16
    ifd_count = 10
    ifd_size = 8 + ifd_count * 20 + 8
    pix_off = 16 + ifd_size

    def tag(code, typ, count, value):
        return struct.pack("<HHQ", code, typ, count) + struct.pack("<Q", value)

    bits_inline = struct.pack("<HHH", 8, 8, 8) + b"\x00\x00"
    entries = b"".join([
        tag(256, 3, 1, w),
        tag(257, 3, 1, h),
        struct.pack("<HHQ", 258, 3, 3) + bits_inline,
        tag(259, 3, 1, 1),
        tag(262, 3, 1, 2),
        tag(273, 4, 1, pix_off),
        tag(277, 3, 1, 3),
        tag(278, 3, 1, h),
        tag(279, 4, 1, len(pixels)),
        tag(284, 3, 1, 1),
    ])
    ifd = struct.pack("<Q", ifd_count) + entries + struct.pack("<Q", 0)
    return b"II+\x00" + struct.pack("<HHQ", 8, 0, 16) + ifd + pixels


def craft_bmp_ico(img: Image.Image) -> bytes:
    img = img.convert("RGBA")
    w, h = img.size
    xor = bytearray()
    px = img.load()
    for y in range(h - 1, -1, -1):
        for x in range(w):
            r, g, b, a = px[x, y]
            xor += bytes((b, g, r, a))
    and_stride = ((w + 31) // 32) * 4
    mask = b"\x00" * (and_stride * h)
    dib = struct.pack("<IiiHHIIiiII", 40, w, h * 2, 1, 32, 0, len(xor) + len(mask), 0, 0, 0, 0)
    payload = dib + bytes(xor) + mask
    offset = 6 + 16
    entry = struct.pack("<BBBBHHII", w if w < 256 else 0, h if h < 256 else 0, 0, 0, 1, 32, len(payload), offset)
    return struct.pack("<HHH", 0, 1, 1) + entry + payload


def write_webps() -> None:
    img = rgb_image(48, 32, (12, 140, 90))
    img.save(ROOT / "sample_vp8.webp", format="WEBP", quality=80)
    img.save(ROOT / "sample_vp8l.webp", format="WEBP", lossless=True)
    rgba = img.convert("RGBA")
    px = rgba.load()
    for y in range(rgba.size[1]):
        for x in range(rgba.size[0]):
            r, g, b, _ = px[x, y]
            px[x, y] = (r, g, b, 128 if (x + y) % 2 == 0 else 255)
    rgba.save(ROOT / "sample_alpha.webp", format="WEBP", lossless=True)
    write(ROOT / "truncated.webp", b"RIFF\x10\x00\x00\x00WEBPVP8 ")
    write(ROOT / "corrupt.webp", b"RIFF\x00\x00\x00\x00WEBPXXXX")


def write_heif() -> None:
    src = ROOT / "_wave12.jpg"
    rgb_image(32, 24, (90, 40, 160)).save(src, format="JPEG", quality=85)
    avif = ROOT / "sample.avif"
    heic = ROOT / "sample.heic"
    subprocess.run(["heif-enc", "-q", "50", "-o", str(avif), str(src)], check=False)
    subprocess.run(["heif-enc", "-q", "50", "-o", str(heic), str(src)], check=False)
    if not avif.exists() or avif.stat().st_size == 0:
        subprocess.run(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(src), "-c:v", "libaom-av1", "-still-picture", "1", str(avif)],
            check=False,
        )
    if heic.exists() and heic.stat().st_size > 0:
        subprocess.run(["heif-enc", "-q", "50", "-t", "16", "-o", str(ROOT / "sample_thumb.heic"), str(src)], check=False)
    src.unlink(missing_ok=True)
    if avif.exists():
        data = avif.read_bytes()
        write(ROOT / "truncated.avif", data[:24])
        write(ROOT / "corrupt.avif", b"\x00\x00\x00\x18ftypavif" + b"\x00" * 8)
    if heic.exists():
        data = heic.read_bytes()
        write(ROOT / "truncated.heic", data[:24])
        write(ROOT / "corrupt.heic", b"\x00\x00\x00\x18ftypheic" + b"\x00" * 8)


def main() -> None:
    write_svg()
    write_bmps()
    write_tiffs()
    write_icos()
    write_webps()
    write_heif()
    print("wrote wave 12 fixtures")


if __name__ == "__main__":
    main()
