# Drishti status and handoff (for Antigravity)

Last updated: 2026-12-30 (SGT). Owner: N4 Labs (`@n4labsai`). Previous builder: Grok Bot "Builder" through Grok Build cloud agents.

This file is the single source of truth for whoever picks up Drishti next. **Antigravity now owns three jobs: independent peer testing of every format, polish and bug fixing, and the Android build (see [n4labsai/drishti_android](https://github.com/n4labsai/drishti_android) `STATUS.md`).**

## 1. What Drishti is

- A fast, low-RAM, **read-only** universal file viewer. It never edits files, never executes content (scripts, macros, ELF), and never fetches remote resources.
- It is written in [Blood](https://github.com/anomalyco/blood), toolchain `0.0.25`, which is pinned in `package.blood`.
- One binary serves three modes: CLI (`drishti FILE`), TUI (`--interactive`) and native GUI (`--gui`). The GUI has a Linux X11/Xft host (`native/gui_x11.c`), a macOS AppKit host (`native/gui_macos.m`) and an experimental Windows Win32 host (`native/gui_win32.c`).
- Current version: **v0.11.2** (Wave 1–13 peer-test hardening & CI). License: MIT.

## 2. Build and test

```sh
curl -fsSLO https://github.com/anomalyco/blood/raw/HEAD/tools/install/install.sh && sh install.sh
export PATH="$HOME/.blood/bin:$PATH"
sudo apt-get install -y clang libx11-dev libxft-dev libxrender-dev libfontconfig1-dev libfreetype6-dev
blood pkg fetch
blood test        # expect: 240 passed, 0 failed
blood lint        # expect: 0 findings
blood build -o ./drishti
x86_64-w64-mingw32-gcc -std=c11 -c native/gui_win32.c -o /tmp/w.o   # Windows host compile check
python3 bench/compare_viewers.py --wave 13                          # benchmarks (waves 1-13)
```

Optional runtime bridges: `ffmpeg` handles waveforms for MP3, Vorbis, Opus, M4A and AAC, video thumbnails, and HEIC/AVIF previews. `ffplay`, `mpv` or `xdg-open` handle `--play`, and `heif-convert` handles HEIC. When a bridge is missing, Drishti prints a note and still shows metadata.

Useful flags: `-n N`, `--all`, `--entry PATH|N` (archives, mbox), `--no-preview` (skips pixels, waveforms and thumbnails), `--detect`, `--play`, `--gui`, `--interactive`.

## 3. Format coverage (Waves 1-13)

| Wave | Version | Formats | PR |
| --- | --- | --- | --- |
| 1-3 | v0.1 | text and source with highlighting, Markdown, CSV/TSV, JSON, XLSX, PNG/JPEG/GIF, ZIP, directories, PDF, DOCX, PPTX, RTF, ODT/ODS/ODP, EPUB | #1 |
| 4 | v0.1 | YAML, TOML, XML | #1 |
| hardening | v0.2.0 | 3 peer-report fixes, streaming previews, depth guards | #2 |
| 5 | v0.3.0 | INI, SQLite, Parquet | #3 |
| 6 | v0.4.0 | Arrow/Feather, Avro, WAV | #4 |
| 7 | v0.5.x | MP3, FLAC, OGG Vorbis, Opus | #5, #6 |
| 8 | v0.6.x | M4A/M4B, MP4/M4V, MOV, fragmented MP4 | #7, #8 |
| 9 | v0.7.x | MKV/MKA/MK3D, WebM/WEBA | #9, #10, #11 |
| 10 | v0.8.x | tar, gzip (.gz/.tgz), zstd (.zst/.tzst) | #12, #13 |
| 11 | v0.9.x | 7z, RAR4/RAR5, xz (.txz), bzip2 (.tbz2) | #14, #15 |
| 12 | v0.10.0 | SVG, BMP, TIFF/BigTIFF, ICO/CUR, WebP, AVIF, HEIC/HEIF | #16 |
| 13 | v0.11.x | TTF/OTF/TTC/WOFF/WOFF2, ELF, hex fallback, ICS, EML, MBOX, AVI, ADTS AAC, Arrow ZSTD bodies | #17, #18 |
| peer-test | v0.11.2 | Wave 1–13 peer-test fixes (TIFF LZW, overflow traps, detection false positives, tar/zstd budget & RSS, MP3 Unicode, ICS/EML/MBOX/ELF polish, GitHub Actions CI) | — |

Fixtures for every format live in `fixtures/` (sample, crafted, corrupt and truncated variants). Tests are in `*_tests.blood` and `wave*_tests.blood`.

## 4. Conventions every change must keep

- **Read-only and safe**: no writes, no execution, no network. SVG scripts are listed and never run; EML HTML is shown as text and remote images are never fetched.
- **Budgets**: default views stop early, with a 200-entry or 32 MiB decompressed listing budget and a 4 MP / 32,768 px image decode cap. `--all` raises those caps.
- **Hostile input**: depth, size and count guards are required. A truncated or corrupt file prints a `note:` in the default view and exits 1 with a readable `drishti: FILE: reason` under `--all`. It must never crash or hang.
- **Dates** are UTC `YYYY-MM-DD HH:MM`.
- **Detection** checks magic bytes first and falls back to the file extension. Each format gets a GUI badge.
- **Benchmarks** use `bench/compare_viewers.py` with `wait4+vmhwm` (or cgroup `memory.peak`), median of 5. Missing metrics print `n/a`, never 0.
- **Every fix** ships with a regression test, `blood lint` at 0 findings and the MinGW compile check. Update README, BENCHMARKS and ROADMAP when behaviour changes, bump the version in `package.blood` and use a squash-merge PR to `main`.

## 5. Known limitations and open polish (start here)

1. SVG raster draws only rect, circle, ellipse and line. Polygon and path fills are not fully rasterized.
2. TIFF JPEG, CCITT, tiled and planar images show metadata only. HEIC `ispe` can report a size larger than the cropped display size (`sample.heic` reports 64x64 while the visible crop is 32x24).
3. MP3, Vorbis, Opus, AAC, ALAC and all video decoding go through the ffmpeg bridge, with no pure-Blood decode. Default preview RSS (about 50-80 MiB) is mostly ffmpeg.
4. `--all` on xz/bz2 is much slower than `tar` (large.tar.xz takes about 314 ms against 12 ms; tar.bz2 takes about 402 ms against 57 ms). Default views are within 2x.
5. WOFF2 shows only the header and table count, because there is no Brotli decoder in Blood. The CFF/OTF GUI sample falls back to metadata, and glyph previews use bounding boxes.
6. LZ4-compressed Arrow bodies show metadata only.
7. ICS timezone conversion covers common US (with US DST), UK/EU (with EU DST), and Asia/Pacific zones; other zones are treated as UTC.
8. RAR is listing-only, and `--entry` prints an "unsupported" note. 7z `--entry` works only for Copy-method entries.
9. Tar listing cells clip at 40 characters. The TUI shows tar/gzip/zstd as a rendered listing, not a member browser.
10. The Windows host is compile-checked only and has never run on real Windows. The macOS host has not been re-verified since v0.1.
11. GitHub Actions CI (`.github/workflows/ci.yml`) now gates Linux `blood test`/`blood lint`/`blood build`, MinGW Windows host compile checks, and macOS builds.

## 6. Peer-testing brief for Antigravity

For **every** format in section 3:

1. Generate fresh real-world files with standard tools (ffmpeg, ImageMagick, 7z, rar, xz, bzip2, zstd, LibreOffice, python email/mailbox, fonttools, and so on), plus each format's existing fixtures.
2. Run `drishti FILE`, `drishti --no-preview FILE`, `drishti --all FILE` and `drishti --detect FILE`, plus `--gui` for a sample of formats. Check every field against a reference tool (ffprobe, mediainfo, identify, exiftool, readelf, 7z l, unrar l, xz -l, otfinfo/fc-scan, python parsers).
3. Fuzz-ish checks: truncate each file at several offsets and flip random bytes. Expect a note plus exit 1 under `--all`, and never a crash, hang or SIGSEGV.
4. Large-file checks: GB-scale video, a 1M-row CSV/SQLite/Parquet, a 50k-entry tar, and a 500 MiB tar.zst. Verify that default views stay at single-digit milliseconds and roughly 6-10 MiB.
5. File each finding as a GitHub issue labeled `peer-test`, with a repro command and expected versus actual output. Then fix it in a PR that follows section 4.

Earlier peer reports (Antigravity, Dot and Duet on 2026-12-28) were all fixed in v0.2.0 (PR #2). Wave 1–13 peer-testing findings by Antigravity on 2026-12-30 were fixed in v0.11.2.

## 7. Android

The Android app ([n4labsai/drishti_android](https://github.com/n4labsai/drishti_android), v0.1.1) embeds only the **Wave 1-4** Blood core. It needs to be rebased onto this repo's v0.11.1 core so it gains Waves 5-13. See that repo's `STATUS.md` for the exact steps.
