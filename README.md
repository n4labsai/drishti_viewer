# Drishti

**See any file, instantly.** Drishti v0.11.2 is a fast, low-RAM, read-only universal viewer for text, source, Markdown, CSV/TSV, JSON, YAML, TOML, XML, INI, SQLite, Parquet, Arrow/Feather, Avro, WAV, MP3, FLAC, OGG/Opus, M4A, AAC, MP4, MOV, MKV, WebM, AVI, Excel, Word, PowerPoint, PDF, RTF, OpenDocument, EPUB, images, fonts, ELF, iCalendar, email, directories, zip archives, tar, gzip, zstd, 7z, RAR, xz, and bzip2.

One native binary powers a CLI, a lean terminal TUI, and a studio-dark desktop GUI for **Linux X11**, **macOS AppKit**, and **experimental Windows Win32**. Waves 1–13 cover the formats above. Drishti is written in [Anomaly's Blood](https://github.com/anomalyco/blood).

[MIT License](LICENSE) · [Benchmarks](BENCHMARKS.md) · [Roadmap](ROADMAP.md)
**Status and handoff:** see [STATUS.md](STATUS.md).

## Screenshots

Studio-dark native GUI with a 15% folder sidebar, format pills, and a live telemetry HUD.

| Excel | Source |
| --- | --- |
| ![Drishti viewing sample.xlsx](docs/screenshots/drishti-xlsx.png) | ![Drishti viewing sample.py](docs/screenshots/drishti-code.png) |

| Image | PDF |
| --- | --- |
| ![Drishti viewing sample_art.png](docs/screenshots/drishti-image.png) | ![Drishti viewing sample.pdf](docs/screenshots/drishti-pdf.png) |

![Drishti viewing sample.yaml](docs/screenshots/drishti-yaml.png)

## Benchmark comparison

| Workload | Drishti | Typical alternative |
| --- | --- | --- |
| `sample.xlsx` | 12.45 ms, 2.81 MiB | LibreOffice Calc GUI 5118 ms, 201 MiB |
| `sample.json` | 6.68 ms, 2.81 MiB | `jq` 11.24 ms, 2.18 MiB |
| `sample.docx` | 1.6 ms, 4.0 MiB | pandoc 13.0 ms, 30.7 MiB |
| `large.pdf` page 1 | 6.52 ms, 3.33 MiB | `pdftotext` 179 ms, 15.4 MiB |
| `large.yaml --all` | 7.17 ms | `yq` 300.98 ms |
| `large.toml --all` | 3.89 ms | `tomllib` 71.70 ms |
| `large.xml --all` | 8.52 ms | `xmllint --format` 10.73 ms |
| Native GUI `sample.xlsx` | ~17 ms startup, ~9.4 MiB RSS | LibreOffice Calc GUI 201 MiB |

Numbers above are medians from the Linux runs in [BENCHMARKS.md](BENCHMARKS.md). The desktop GUI keeps the same Blood parsers and adds a tiny native window. Full methodology covers LibreOffice, openpyxl, pandas, jq, bat, pandoc, Pillow, ImageMagick, Poppler/`pdftotext`, less, cat, and unzip.

## Prebuilt Executables (GitHub Releases)

Download ready-to-run desktop executables from the [GitHub Releases page](https://github.com/n4labsai/drishti_viewer/releases/latest):

| Platform | Archive | Contents |
| --- | --- | --- |
| **Linux x86-64** | `drishti-v0.11.2-linux-x86_64.tar.gz` | `drishti` binary + `packaging/install-desktop.sh` |
| **Linux arm64** | `drishti-v0.11.2-linux-arm64.tar.gz` | `drishti` binary + `packaging/install-desktop.sh` |
| **macOS Universal (arm64 + x86-64)** | `drishti-v0.11.2-macos-universal.zip` | `Drishti.app` + CLI `drishti` binary |
| **Windows x86-64** | `drishti-v0.11.2-windows-x86_64.zip` | `drishti.exe` + `packaging/windows/install-windows.ps1` |

Verify downloads against the `SHA256SUMS.txt` attached to each release.

## Quickstart (Build from Source)

Install Blood 0.0.25:

```sh
curl -fsSLO https://github.com/anomalyco/blood/raw/HEAD/tools/install/install.sh
sh install.sh --version 0.0.25
export PATH="$HOME/.blood/bin:$PATH"
blood --version
```

Clone this repository:

```sh
git clone https://github.com/n4labsai/drishti_viewer.git
cd drishti_viewer
```

| Platform | Needs |
| --- | --- |
| Linux x86-64 | Clang 16+, X11, Xft, a Haswell/Zen-class CPU |
| macOS | Xcode Command Line Tools, AppKit |
| Windows 10/11 x86-64 | Experimental Blood Windows target, Win32 |

### Linux

```sh
sudo apt-get install -y clang libx11-dev libxft-dev libxrender-dev libfontconfig1-dev libfreetype6-dev
blood pkg fetch
blood test
blood build -o ./drishti
./drishti fixtures/hello.txt
./drishti --gui fixtures/sample.xlsx
./drishti --interactive fixtures
sh packaging/install-desktop.sh
```

`packaging/install-desktop.sh` copies the binary to `~/.local/bin/drishti`, installs `packaging/drishti.desktop`, and registers MIME types so file managers can offer **Open With Drishti**.

### macOS

```sh
xcode-select --install
blood pkg fetch
blood test
blood build -o ./drishti
./drishti --gui fixtures/sample.pdf
sh packaging/macos/build-app.sh
open -a "$PWD/Drishti.app" fixtures/sample.pdf
```

`packaging/macos/build-app.sh` writes `Drishti.app`. Copy it to `/Applications` so Finder can offer **Open With Drishti**. See [packaging/macos/README.md](packaging/macos/README.md).

### Windows (experimental)

```powershell
blood pkg fetch
blood test
blood build -o .\drishti.exe
.\drishti.exe --gui fixtures\sample.xlsx
powershell -File packaging\windows\install-windows.ps1
```

`packaging/windows/install-windows.ps1` installs `drishti.exe` under `%LOCALAPPDATA%\Drishti` and registers Explorer **Open With Drishti**. `packaging/windows/drishti-open-with.reg` is the equivalent registry snippet.

After a successful build, these commands work on every platform:

```sh
./drishti fixtures/sample.yaml
./drishti fixtures/sample.toml
./drishti fixtures/sample.xml
./drishti fixtures/sample.ini
./drishti fixtures/sample.sqlite --table users -n 20
./drishti fixtures/sample.parquet --all
./drishti fixtures/sample.arrow --batch 1 -n 20
./drishti fixtures/sample.avro --all
./drishti fixtures/sample.wav
./drishti fixtures/sample.mp3
./drishti fixtures/sample.flac
./drishti fixtures/sample.ogg
./drishti fixtures/sample.opus
./drishti fixtures/sample.m4a
./drishti fixtures/sample.mp4
./drishti fixtures/sample.mov
./drishti fixtures/sample.mkv
./drishti fixtures/sample.webm
./drishti fixtures/sample.tar
./drishti fixtures/sample.tar.gz
./drishti fixtures/sample.txt.gz
./drishti fixtures/sample.tar.zst
./drishti fixtures/sample.7z
./drishti fixtures/sample.rar
./drishti fixtures/sample.txt.xz
./drishti fixtures/sample.tar.xz
./drishti fixtures/sample.txt.bz2
./drishti fixtures/sample.tar.bz2
./drishti fixtures/sample.svg
./drishti fixtures/sample.bmp
./drishti fixtures/sample.tif
./drishti fixtures/sample.ico
./drishti fixtures/sample.webp
./drishti fixtures/sample.avif
./drishti fixtures/sample.heic
./drishti fixtures/sample.ttf
./drishti fixtures/sample.elf
./drishti fixtures/sample.ics
./drishti fixtures/sample.eml
./drishti fixtures/sample.mbox
./drishti --entry 2 fixtures/sample.mbox
./drishti fixtures/sample.avi
./drishti fixtures/sample.aac
./drishti fixtures/sample.bin
./drishti --entry readme.txt fixtures/sample.tar
./drishti --gui fixtures/sample_art.png
```

## Feature matrix

| Surface | What you get |
| --- | --- |
| CLI `drishti FILE` | Fast stdout render, `--detect`, sheet/page/slide/chapter flags |
| TUI `drishti --interactive` | Keyboard browser, no sidebar, low RAM |
| GUI `drishti --gui` | 15% collapsible folder sidebar, 85% viewer, 5% live telemetry HUD |
| Formats | Text/source, Markdown, CSV/TSV, JSON, YAML, TOML, XML, INI, SQLite, Parquet, Arrow/Feather, Avro, WAV, MP3, FLAC, OGG/Opus, M4A, AAC, MP4, MOV, MKV, WebM, AVI, XLSX, ODS, PDF, DOCX, PPTX, ODT, ODP, RTF, EPUB, ZIP, tar, gzip, zstd, 7z, RAR, xz, bzip2, PNG/JPEG/GIF/WebP, SVG, BMP, TIFF, ICO/CUR, AVIF, HEIC, TTF/OTF/TTC/WOFF/WOFF2, ELF, ICS, EML, MBOX, hex dump |
| Desktop | Linux `.desktop` + MIME types, macOS `Drishti.app`, Windows Explorer Open With |

## Usage

```
drishti [OPTIONS] [PATH]
```

`PATH` defaults to the current directory.

| Flag | Meaning |
| --- | --- |
| `-n`, `--lines N` | Cap lines or table rows (default 200) |
| `--all` | Stream the whole file. Structured formats still load at most 64 MiB. |
| `--width N` | Markdown wrap and image preview width |
| `--plain` | Omit headers and decoration |
| `--no-color` | Disable ANSI styling |
| `--color` | Force ANSI styling when stdout is not a TTY. Works together with `--plain`. |
| `--sheet NAME` | Choose an Excel or OpenDocument sheet |
| `--entry PATH` | Inspect one file inside an archive, or a 1-based mbox message number |
| `--page N` | Show one PDF page |
| `--pages A-B` | Show a PDF page range such as `1-5` |
| `--slide N` | Show one PowerPoint or Impress slide |
| `--notes` | Include PowerPoint or Impress speaker notes |
| `--chapter N` | Show one EPUB chapter |
| `--depth N` | Collapse XML deeper than N levels |
| `--table NAME` | Preview one SQLite table |
| `--batch N` | Preview Arrow record batch N (1-based) |
| `--play` | Play WAV, MP3, FLAC, OGG, Opus, M4A, AAC, MP4, MOV, MKV, WebM, or AVI with a system player if present |
| `--detect` | Print the detected format and exit |
| `--interactive` | Open the terminal browser |
| `--gui` | Open the native desktop viewer |
| `--no-preview` | Skip image pixels, audio waveforms, and video storyboards |

## Native desktop GUI

Blood 0.0.25 ships a first-party `ui` package, but that stack needs Clang 19, Vulkan, and wgpu-native, and the official wgpu builds reserve large GPU blocks. Drishti keeps peak RAM tiny with a small native host:

- Linux: X11 + Xft (`native/gui_x11.c`)
- macOS: AppKit (`native/gui_macos.m`)
- Windows: Win32 GDI (`native/gui_win32.c`)

The Blood engine still detects formats, parses documents, highlights source, and decodes PNG/JPEG/GIF/WebP pixels.

```sh
blood build -o ./drishti
./drishti --gui fixtures/sample.xlsx
./drishti --gui fixtures/sample.py
./drishti --gui fixtures/sample.pdf
./drishti --gui fixtures/sample.yaml
./drishti --gui fixtures/sample_art.png
./drishti --depth 2 fixtures/sample_edge.xml
```

Launching with a file path loads that file immediately and fills the 15% sidebar with its parent folder, with the file highlighted. Arrow keys or a click select a sibling and open it on the right. Clicking a folder walks into it. `..` goes up.

The studio-dark chrome uses an obsidian viewer (`#0d1117`), elevated sidebar (`#161b22`), and Blood crimson (`#e11d48`) for the active file bar and sheet/page pills. The bottom HUD shows the last file's parse+render time next to live RSS and CPU, for example `1.4 ms · 5.6 MiB RSS · 0.0% CPU`.

| Key | Action |
| --- | --- |
| `Up` / `Down` | Select the previous or next sidebar entry and load files immediately |
| `Enter` | Open the selected file or enter the selected folder |
| `Backspace` / `h` | Go to the parent folder |
| `Tab` or `b` | Collapse or expand the sidebar (`b` still pages up in the TUI) |
| `j` / `k`, mouse wheel | Scroll the viewer vertically |
| `Left` / `Right` / `l`, Shift+wheel | Scroll horizontally |
| `[` / `]` or `p` / `n` | Previous or next sheet, PDF page, slide, or EPUB chapter |
| Click a sheet/page pill | Jump to that sheet, page, slide, or chapter |
| `Space` / Page Down, Page Up | Page the viewer |
| `g` / `G` | Jump to the top or bottom |
| `q` / Escape | Close the window |

`--interactive` still opens the lean terminal TUI with no sidebar. In a directory or zip listing, `j`/`k` move the highlight, `Enter` opens the selected file or subdirectory, and `Backspace`/`h` returns to the parent listing.

### Desktop integration

**Linux**

```sh
blood build -o ./drishti
sh packaging/install-desktop.sh
```

That installs `packaging/drishti.desktop` and registers MIME types for the formats Drishti already views.

**macOS**

```sh
blood build -o ./drishti
sh packaging/macos/build-app.sh
```

See [packaging/macos/README.md](packaging/macos/README.md).

**Windows (experimental)**

```powershell
blood build -o .\drishti.exe
powershell -File packaging\windows\install-windows.ps1
```

`packaging/windows/drishti-open-with.reg` is the equivalent registry snippet for Explorer **Open With Drishti**.

## Supported formats

| Format | Status | How it is viewed |
| --- | --- | --- |
| Plain text and source | v1 | Line numbers, syntax color for `.bl` `.py` `.js` `.ts` `.rs` `.go` `.c` `.h` `.sh` `.sql` `.html` `.css`, chunked reads |
| Markdown (`.md`) | v1 | Formatted view |
| CSV / TSV | v1 | Aligned table |
| JSON | v1 | Structured tree |
| Excel (`.xlsx`) | v1 | Sheet list and read-only table |
| PNG, JPEG, GIF | v1 | Dimensions, metadata, half-block or ASCII preview in the CLI/TUI; real pixels in `--gui` |
| WebP | Wave 12 | RIFF chunks, VP8/VP8L/VP8X, dimensions, alpha/animation/ICC/EXIF flags, native preview when the Blood image decoder succeeds |
| SVG (`.svg`) | Wave 12 | Dimensions/viewBox, element counts, title/desc, embedded raster refs, text listing, highlighted source; cheap shape raster; scripts are not executed and external refs are not fetched |
| BMP (`.bmp`) | Wave 12 | CORE/INFO/V4/V5 headers, 1/4/8/16/24/32-bit, RLE4/RLE8, bitfields, top-down; decoded in Blood |
| TIFF (`.tif`, `.tiff`) | Wave 12 | II/MM, BigTIFF, IFD walk with cycle guard, compression/photometric/EXIF/multi-page; uncompressed/PackBits/LZW/Deflate preview |
| ICO / CUR (`.ico`, `.cur`) | Wave 12 | Directory of every image (size, bpp, PNG vs BMP payload); preview of the largest |
| AVIF / HEIC (`.avif`, `.heic`, `.heif`) | Wave 12 | ISO BMFF brands, meta/iinf/iprp/ispe/pixi/colr, primary/grid/thumbnail/EXIF items; ffmpeg or heif-convert preview when installed |
| Fonts (`.ttf`, `.otf`, `.ttc`, `.woff`, `.woff2`) | Wave 13 | Table directory, name table, OS/2 metrics, glyph count, cmap coverage, variable axes; WOFF tables inflate in Blood; WOFF2 shows the header and a Brotli note |
| ELF | Wave 13 | 32/64-bit, endianness, type, machine, entry, program/section headers, interpreter, `DT_NEEDED`, symbol counts, build-id; never executed |
| Hex dump | Wave 13 | Offset/hex/ASCII fallback for unknown binary files, `-n` limited |
| iCalendar (`.ics`) | Wave 13 | Unfolded events and todos with summary, start, end, location, RRULE; times shown in UTC |
| Email (`.eml`) | Wave 13 | Headers, MIME tree, quoted-printable/base64 decode, text/plain body, HTML as text, attachment list; remote content is not fetched |
| mbox (`.mbox`) | Wave 13 | Message index with date/from/subject, `-n`/`--all` budget, `--entry N` opens one message |
| AVI (`.avi`) | Wave 13 | RIFF header, vids/auds streams, FourCC, dimensions, fps, sample rate, duration, idx1/OpenDML notes; optional ffmpeg storyboard and `--play` |
| AAC (`.aac`) | Wave 13 | ADTS profile, sample rate, channels, bitrate, duration estimate, ID3 skip; optional ffmpeg waveform |
| Arrow ZSTD bodies | Wave 13 | ZSTD-compressed Arrow record batch bodies decode with the existing zstd path and preview rows |
| Directory | v1 | Entry listing with kind and size |
| Zip archive | v1 | Entry listing; `--entry` inspects a member |
| tar (`.tar`) | Wave 10 | ustar/GNU/PAX entry table; GNU long names and PAX path/size overrides; `--entry`, `-n`, `--all` |
| gzip (`.gz`, `.tar.gz`, `.tgz`) | Wave 10 | Header fields, multi-member streams, ISIZE; tar payloads list as tar; otherwise a decompressed text/hex preview |
| zstd (`.zst`, `.tar.zst`, `.tzst`) | Wave 10 | Frame window, content size, dict id, checksum flag, skippable frames; tar payloads list as tar |
| 7z (`.7z`) | Wave 11 | Signature and next-header CRC, encoded LZMA/LZMA2 headers, names, sizes, mtimes, attributes, solid/encrypted flags; `--entry` for stored/copy members |
| RAR (`.rar`) | Wave 11 | RAR4 and RAR5 headers, names, sizes, mtimes, host OS, method, solid/encrypted/multivolume flags; listing only |
| xz (`.xz`, `.txz`, `.tar.xz`) | Wave 11 | Stream/block headers, check type, LZMA2 decode; tar payloads list as tar; plain text previews like gzip |
| bzip2 (`.bz2`, `.tbz2`, `.tar.bz2`) | Wave 11 | Block-size header and BWT/Huffman decode; tar payloads list as tar; plain text previews like gzip |
| PDF (`.pdf`) | Wave 2 | Metadata plus page-by-page text; default shows page 1 |
| Word (`.docx`) | Wave 2 | Headings, paragraphs, lists, tables, metadata |
| PowerPoint (`.pptx`) | Wave 2 | Slide list, titles, bullets, tables, optional notes |
| RTF (`.rtf`) | Wave 3 | Plain text, paragraphs, tables, title/author metadata |
| OpenDocument text (`.odt`) | Wave 3 | Headings, paragraphs, lists, tables, metadata |
| OpenDocument sheet (`.ods`) | Wave 3 | Sheet list and read-only table |
| OpenDocument presentation (`.odp`) | Wave 3 | Slide list, `--slide`, `--notes`, `--all` |
| EPUB (`.epub`) | Wave 3 | Metadata, chapter list, `--chapter`, `--all` |
| YAML (`.yaml`, `.yml`) | Wave 4 | Structured tree; parse errors fall back to highlighted text |
| TOML (`.toml`) | Wave 4 | Table-grouped view; parse errors fall back to highlighted text |
| XML (`.xml`, `.xsd`, `.xsl`, `.plist`, `.csproj`) | Wave 4 | Pretty-printed tree, `--depth N`; parse errors fall back to highlighted text |
| INI (`.ini`, `.cfg`, `.conf`, `.desktop`, `.editorconfig`, `.gitconfig`) | Wave 5 | Section-grouped keys; parse errors fall back to highlighted text |
| SQLite (`.db`, `.sqlite`, `.sqlite3`) | Wave 5 | Header, schema SQL, cheap row counts, `--table`, `-n`, `--all` |
| Parquet (`.parquet`) | Wave 5 | Footer metadata, schema, column stats, row preview for Snappy/GZIP/ZSTD/uncompressed |
| Arrow / Feather (`.arrow`, `.feather`, `.arrows`) | Wave 6 / 13 | IPC schema tree, batch row counts, first-batch preview; ZSTD bodies decode and preview rows; LZ4 bodies keep metadata and a note |
| Avro (`.avro`) | Wave 6 | Header metadata, pretty schema, codec, sync marker, block/record counts, row preview for null/deflate/snappy |
| WAV (`.wav`, RF64) | Wave 6 | Format, channels, sample rate, bit depth, duration, LIST/INFO tags, cue/smpl notes, waveform preview |
| MP3 (`.mp3`) | Wave 7 | ID3v2.2/2.3/2.4 and ID3v1 tags, APIC cover art, MPEG header, Xing/Info/VBRI or CBR duration, optional ffmpeg waveform |
| FLAC (`.flac`) | Wave 7 | STREAMINFO, Vorbis comments, picture, seektable, cuesheet, duration, pure-Blood prefix waveform |
| OGG / Opus (`.ogg`, `.oga`, `.opus`) | Wave 7 | Page CRC, Vorbis/Opus headers and comments, granule duration from the file tail, logical streams, optional ffmpeg waveform |
| M4A (`.m4a`, `.m4b`) | Wave 8 | ISO BMFF boxes, AAC/ALAC sample entry, iTunes ilst tags, cover art, chapters, duration, optional ffmpeg waveform |
| MP4 / MOV (`.mp4`, `.m4v`, `.mov`) | Wave 8 | Per-track table, codecs, dimensions, frame rate, tags, fragmented and moov-at-end files, optional ffmpeg storyboard |
| MKV (`.mkv`, `.mka`, `.mk3d`) | Wave 9 | EBML/Matroska metadata, per-track table, tags, chapters, attachments, cues, optional ffmpeg storyboard or waveform |
| WebM (`.webm`, `.weba`) | Wave 9 | VP8/VP9/AV1 and Opus/Vorbis tracks, live files without Duration, optional ffmpeg storyboard or waveform |
Unknown binary files get a hex dump with offset, hex bytes, and ASCII. The default view is capped by `-n`; `--all` dumps the loaded file.

PDF text extraction covers uncompressed, FlateDecode, ASCII85Decode, and ASCIIHexDecode streams, including filter arrays, the common `Tj` / `TJ` operators, `/Tf` font selection, and `/ToUnicode` CMaps (`bfchar` / `bfrange`). If a page uses a filter or encoding this viewer cannot decode yet, Drishti still prints metadata and a note instead of crashing. Truncated PDFs that lack a trailer, xref, or `%%EOF` exit with an error. Truncated RTF whose groups are still open at EOF also exits with an error.

## Architecture

Detection runs first: magic bytes, then extension, then a text/binary sniff. RTF is recognized by the `{\rtf` header. SQLite is recognized by the `SQLite format 3` header, Parquet by `PAR1`, Arrow by `ARROW1` or the IPC stream continuation marker, Avro by `Obj\x01`, WAV by `RIFF`/`RF64` plus `WAVE`, MKV/WebM by EBML magic `1A 45 DF A3` plus DocType, gzip by `1F 8B`, zstd by `28 B5 2F FD`, 7z by `7z BC AF 27 1C`, RAR by `Rar! 1A 07 00` or `Rar! 1A 07 01 00`, xz by `FD 37 7A 58 5A 00`, bzip2 by `BZh`, BMP by `BM`, TIFF by `II`/`MM`, ICO/CUR by the icon directory header, SVG by `<svg` or an XML prefix that contains `<svg`, AVIF/HEIC by ISO BMFF `ftyp` brands, fonts by `OTTO`/`ttcf`/`wOFF`/`wOF2`/TrueType sfnt magic, ELF by `\x7fELF`, iCalendar by `BEGIN:VCALENDAR`, mbox by a `From ` separator, ADTS AAC by the 12-bit sync word, AVI by `RIFF`/`AVI `, and tar by `ustar` at offset 257. Zip packages that carry an ODF or EPUB `mimetype` entry are classified from that content; `.xlsx`, `.docx`, `.pptx`, `.odt`, `.ods`, `.odp`, and `.epub` still fall back to extension. Files without a known extension that start with `<?xml` or a YAML `---` document marker are classified as XML or YAML. `.cfg` and `.conf` become INI only when the prefix sniffs as INI. `.json`, `.md`, and `.txt` keep their existing kinds.

A single `Kind` enum is the registry key. `render_path` dispatches directories, streamed text, XML, INI, SQLite, Parquet, Arrow, Avro, WAV, MP3, FLAC, OGG, Opus, M4A, MP4, MOV, MKV, WebM, tar, gzip, zstd, 7z, RAR, xz, bzip2, AVI, and AAC immediately; every other implemented format loads through `render_bytes`, the adapter entry used by zip members and tests. Wave 13 adds Font, Elf, Ics, Eml, Mbox, Avi, and Aac kinds, and unknown binary files render as a hex dump.

```
path ─► stat + 512-byte prefix ─► detect()
                                      │
                 ┌────────────────────┼────────────────────┐
                 ▼                    ▼                    ▼
           directory listing    chunked text         render_bytes()
                                                      ├─ markdown
                                                      ├─ csv/tsv
                                                      ├─ json / yaml / toml
                                                      ├─ xml pretty tree
                                                      ├─ ini / sqlite / parquet / arrow / avro / wav
                                                      ├─ xlsx / docx / pptx / odt / ods / odp / epub (zip + xml)
                                                      ├─ rtf control-word parse
                                                      ├─ pdf text extract
                                                      ├─ image decode/preview (PNG/JPEG/GIF plus Wave 12 SVG/BMP/TIFF/ICO/WebP/AVIF/HEIC)
                                                      ├─ zip listing / --entry
                                                      └─ tar / gzip / zstd / 7z / RAR / xz / bzip2 listing / --entry
```

Text files are read in 64 KiB chunks. The default line cap keeps huge logs from filling RAM; `--all` streams to stdout and flushes about every 64 KiB so peak RAM stays flat. Structured formats (JSON, YAML, TOML, XML, CSV, Office, PDF, images, zip) load at most 64 MiB. INI preview reads only enough lines for the default cap. SQLite, Parquet, Arrow, Avro, WAV, MP3, FLAC, OGG, Opus, M4A, MP4, MOV, MKV, WebM, tar, gzip, zstd, 7z, RAR, xz, and bzip2 seek to headers, tags, and a bounded preview instead of loading the whole file. Tar listing skips member payloads by size. Gzip and zstd inflate through the Blood streaming decoders and stop at the entry cap or decompressed-bytes budget. xz and bzip2 decode in Blood under the same 32 MiB preview budget. Preview mode stops parsers early for CSV, XLSX, JSON, YAML, TOML, XML, INI, SQLite, Parquet, Arrow, Avro, WAV, MP3, FLAC, OGG, Opus, M4A, MP4, MOV, MKV, WebM, tar, gzip, zstd, 7z, RAR, xz, bzip2, and Markdown. MP3/Vorbis/Opus/M4A/MKA/WEBA waveform peaks use ffmpeg when it is installed; FLAC can decode a bounded prefix in Blood. MP4/MOV/MKV/WebM storyboards ask ffmpeg for a few scaled RGB thumbnails and never copy Cluster or `mdat` payloads into Drishti. PDF defaults to page 1, PPTX and ODP default to slide 1, EPUB defaults to chapter 1, and DOCX, RTF, and ODT use the same line cap as other documents. ODS reuses the Excel sheet picker and row cap.

Blood packages used: `csv`, `md`, `zip`, `xml`, `image`, `syntax`, `tui`. PDF FlateDecode uses `std.compress.deflate`.

## Measured performance

Full methodology and comparison tables are in [BENCHMARKS.md](BENCHMARKS.md). Numbers below are medians from that cgroup run: page cache dropped before each measured sample, stdout discarded.

| Artifact | Value |
| --- | --- |
| Detect `hello.txt` | 10.93 ms, cgroup peak 2.56 MiB |
| Render sample text/csv/json/xlsx/png/zip/dir | 6.7–16.9 ms, cgroup peak ~2.3–3.1 MiB |
| 13.4 MB / 200,000-line text, default cap | 11.19 ms, cgroup peak 2.74 MiB |
| Same file, `--all` | 58.41 ms, cgroup peak 30.07 MiB |
| 8,000-row `.xlsx` | 85.81 ms, cgroup peak 10.55 MiB |
| LibreOffice Calc GUI, same workbook | 5118.18 ms, cgroup peak 201.34 MiB |
| Wave 2 `large.pdf` `--all` (50 pages, `/ToUnicode`) | 53.71 ms, cgroup peak 3.36 MiB |
| `pdftotext large.pdf` | 179.19 ms, cgroup peak 15.38 MiB |
| Wave 4 `large.yaml --all` | 7.17 ms (`yq` 300.98 ms) |
| Wave 4 `large.toml --all` | 3.89 ms (`tomllib` 71.70 ms) |
| Wave 4 `large.xml --all` | 8.52 ms (`xmllint --format` 10.73 ms) |
| Wave 5 `large.ini` default cap | 3.52 ms, 5.93 MiB RSS |
| Wave 5 `large.sqlite` default preview | 4.35 ms, 5.98 MiB RSS |
| Wave 5 `large.parquet` default preview | 29.81 ms, 16.93 MiB RSS |
| Wave 6 `large.arrow` default preview | 8.39 ms, 7.00 MiB RSS |
| Wave 6 `large.avro` default preview | 13.84 ms, 5.86 MiB RSS |
| Wave 6 `large.wav` default preview | 30.36 ms, 6.10 MiB RSS |
| Wave 7 `large.mp3 --no-preview` | 2.91 ms, 6.05 MiB RSS |
| Wave 7 `large.flac` default preview | 8.49 ms, 6.64 MiB RSS |
| Wave 8 `large.m4a --no-preview` | 2.55 ms, 6.10 MiB RSS |
| Wave 8 `large.mp4 --no-preview` | 2.72 ms, 6.06 MiB RSS |
| Wave 8 `large.mov --no-preview` | 2.49 ms, 6.09 MiB RSS |
| Wave 9 `large.mkv --no-preview` | 2.59 ms, 6.35 MiB RSS |
| Wave 9 `large.webm --no-preview` | 2.73 ms, 6.25 MiB RSS |
| Wave 10 `large.tar` default cap | 13.05 ms, 6.80 MiB RSS |
| Wave 10 `large.tar.gz` default cap | 2.75 ms, 7.20 MiB RSS |
| Wave 10 `large.tar.zst` default cap | 3.19 ms, 7.59 MiB RSS |
| Wave 11 `large.7z` default cap | 2.15 ms, 6.64 MiB RSS |
| Wave 11 `large.rar` default cap | 2.09 ms, 6.33 MiB RSS |
| Wave 11 `large.tar.xz` default cap | 16.84 ms, 8.96 MiB RSS |
| Wave 11 `large.tar.bz2` default cap | 90.37 ms, 15.47 MiB RSS |
| Wave 12 `large.svg --no-preview` | 1.97 ms, 6.57 MiB RSS |
| Wave 12 `large.bmp --no-preview` | 2.42 ms, 7.75 MiB RSS |
| Wave 12 `large.tif --no-preview` | 2.42 ms, 7.75 MiB RSS |
| Wave 12 `large.heic --no-preview` | 1.51 ms, 6.63 MiB RSS |
| Wave 13 `large.ttf --no-preview` | 6.30 ms, 7.21 MiB RSS |
| Wave 13 `large.elf --no-preview` | 1.65 ms, 6.49 MiB RSS |
| Wave 13 `large.ics --no-preview` | 2.43 ms, 6.74 MiB RSS |
| Wave 13 `large.mbox --no-preview` | 2.50 ms, 6.38 MiB RSS |
| Wave 13 `large.arrow` ZSTD preview | 4.29 ms, 8.45 MiB RSS |

The binary includes image decoding, zip/xlsx/docx/pptx, PDF text extraction, syntax highlighting, the TUI runtime, and the native GUI host. Startup stays in the low milliseconds because detection only reads a short prefix and text viewing never loads the whole file unless `--all` is set.

## Tests

```sh
blood pkg fetch
blood test
blood lint
python3 bench/test_rss_method.py
blood build -o ./drishti
```

`detect_tests.blood`, `parse_tests.blood`, `view_tests.blood`, `nav_tests.blood`, `highlight_tests.blood`, `office_tests.blood`, `wave3_tests.blood`, `wave4_tests.blood`, `wave5_tests.blood`, `wave6_tests.blood`, `wave7_tests.blood`, `wave8_tests.blood`, `wave9_tests.blood`, `wave10_tests.blood`, `wave11_tests.blood`, `wave12_tests.blood`, `wave13_tests.blood`, and `gui_tests.blood` cover magic/extension detection, parsers, viewers, interactive listing navigation, source highlighting, Wave 2 PDF/DOCX/PPTX viewing, Wave 3 RTF/ODT/ODS/ODP/EPUB viewing, Wave 4 YAML/TOML/XML viewing, Wave 5 INI/SQLite/Parquet viewing, Wave 6 Arrow/Avro/WAV viewing, Wave 7 MP3/FLAC/OGG/Opus viewing, Wave 8 M4A/MP4/MOV viewing, Wave 9 MKV/WebM viewing, Wave 10 tar/gzip/zstd viewing, Wave 11 7z/RAR/xz/bzip2 viewing, Wave 12 SVG/BMP/TIFF/ICO/WebP/AVIF/HEIC viewing, Wave 13 font/ELF/ICS/EML/MBOX/AVI/AAC/hex viewing, and the native GUI layout, launch highlighting, image decode, render timing, and `/proc` telemetry. Sample files live in `fixtures/`. Wave 5 binaries are generated by `fixtures/generate_wave5.py`. Wave 6 binaries are generated by `fixtures/generate_wave6.py`. Wave 7 binaries are generated by `fixtures/generate_wave7.py`. Wave 8 binaries are generated by `fixtures/generate_wave8.py`. Wave 9 binaries are generated by `fixtures/generate_wave9.py`. Wave 10 binaries are generated by `fixtures/generate_wave10.py`. Wave 11 binaries are generated by `fixtures/generate_wave11.py`. Wave 12 binaries are generated by `fixtures/generate_wave12.py`. Wave 13 binaries are generated by `fixtures/generate_wave13.py`.

## License

Drishti is released under the [MIT License](LICENSE). Blood itself is early pre-alpha; see the [Blood repository](https://github.com/anomalyco/blood) for toolchain terms.
