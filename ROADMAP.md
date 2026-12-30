# Drishti format roadmap

Drishti is a read-only viewer. Each wave adds formats without turning the tool into an editor.

## Implemented

### v1

| Format | Status |
| --- | --- |
| Plain text and source | implemented |
| Markdown (`.md`) | implemented |
| CSV / TSV | implemented |
| JSON | implemented |
| Excel (`.xlsx`) | implemented |
| PNG, JPEG, GIF, WebP | implemented |
| Directory listing | implemented |
| Zip archive | implemented |

### Wave 2

| Format | Status |
| --- | --- |
| PDF (`.pdf`) | implemented: metadata, page text, `--page`, `--pages`, `--all` |
| Word (`.docx`) | implemented: headings, paragraphs, lists, tables, metadata |
| PowerPoint (`.pptx`) | implemented: slide list, `--slide`, `--notes`, `--all` |

Wave 2 viewers are written in Blood. PDF handles uncompressed and FlateDecode streams plus `Tj` / `TJ` text operators. Exotic filters fail softly with metadata and a note. DOCX and PPTX reuse the zip + XML path from `.xlsx`.

### Wave 3

| Format | Status |
| --- | --- |
| RTF (`.rtf`) | implemented: control-word parse, paragraphs, tables, `\'hh` / `\uN`, `\ansicpg`, title/author |
| OpenDocument text (`.odt`) | implemented: headings, paragraphs, lists, tables, `meta.xml` |
| OpenDocument sheet (`.ods`) | implemented: sheet list, `--sheet`, row cap, `--all` |
| OpenDocument presentation (`.odp`) | implemented: slide list, `--slide`, `--notes`, `--all` |
| EPUB (`.epub`) | implemented: metadata, chapter list, `--chapter`, `--all` |

Wave 3 viewers are written in Blood. RTF is a pure control-word parser. ODT, ODS, ODP, and EPUB reuse the zip + XML path from `.xlsx`. Detection uses the `{\rtf` header and the ODF/EPUB `mimetype` zip entry, with extension fallback.

### Wave 4

| Format | Status |
| --- | --- |
| YAML (`.yaml`, `.yml`) | implemented: block/flow collections, quoted and block scalars, comments, multiple documents, structured tree, soft parse-error fallback |
| TOML (`.toml`) | implemented: tables, arrays of tables, dotted keys, inline tables, arrays, strings, numbers, bools, datetimes, table-grouped view, soft parse-error fallback |
| XML (`.xml`, `.xsd`, `.xsl`, `.plist`, `.csproj`) | implemented: pretty-printed element tree, attributes, text, CDATA, comments, entities, `--depth N`, soft parse-error fallback |

Wave 4 viewers are written in Blood. YAML and TOML use dedicated parsers. XML reuses the first-party `xml` scanner. Detection uses extension plus cheap `<?xml` and YAML `---` sniffing when the extension is unknown.

### Wave 5

| Format | Status |
| --- | --- |
| INI (`.ini`, `.cfg`, `.conf`, `.desktop`, `.editorconfig`, `.gitconfig`) | implemented: sections, `key=value` and `key: value`, comments, quoted values, continuation lines, duplicate keys/sections, structured view, soft parse-error fallback |
| SQLite (`.db`, `.sqlite`, `.sqlite3`) | implemented: `SQLite format 3` magic, header fields, sqlite_master SQL, cheap row counts, B-tree preview, `--table`, `-n`, `--all`, overflow pages, WAL/journal notes |
| Parquet (`.parquet`) | implemented: `PAR1` magic, Thrift footer metadata, schema tree, column chunk stats, Snappy/GZIP/uncompressed PLAIN and dictionary previews |

Wave 5 viewers are written in Blood. INI uses a dedicated parser with text fallback. SQLite is a read-only B-tree page reader with depth and cycle guards. Parquet reads the Thrift compact footer and decompresses Snappy in Blood, with GZIP via the existing inflate path. Unsupported codecs still show metadata and schema.

### Wave 6

| Format | Status |
| --- | --- |
| Arrow IPC / Feather (`.arrow`, `.feather`, `.arrows`) | implemented: `ARROW1` and stream continuation detection, FlatBuffers schema tree, record batch counts, first-batch preview, `--batch`, `-n`, `--all`; LZ4/ZSTD bodies keep metadata and a note; Feather v1 reports a metadata note |
| Avro (`.avro`) | implemented: `Obj\x01` magic, header metadata, pretty `avro.schema`, codec, sync marker, block/record counts, row preview for null, deflate, and snappy |
| WAV (`.wav`, RF64) | implemented: PCM/IEEE float/extensible format, channels, sample rate, bit depth, duration, LIST/INFO tags, cue/smpl notes, sampled waveform preview, optional `--play`, GUI waveform |

Wave 6 viewers are written in Blood. Arrow parses the IPC footer and FlatBuffers schema with depth and length guards. Avro decodes the object container and reuses the Wave 5 Snappy decoder plus the existing inflate path. WAV walks RIFF chunks and samples peaks with an early-stop budget so large files stay cheap.

### Wave 7

| Format | Status |
| --- | --- |
| MP3 (`.mp3`) | implemented: ID3v2.2/2.3/2.4 with unsynchronisation and extended headers, ID3v1, APIC cover detection, MPEG frame header, Xing/Info/VBRI or CBR duration, frame-count early stop, optional ffmpeg waveform and `--play` |
| FLAC (`.flac`) | implemented: `fLaC` marker, STREAMINFO, Vorbis comments, PICTURE, SEEKTABLE, CUESHEET summary, duration, bounded pure-Blood prefix decode for waveform peaks |
| OGG Vorbis / Opus (`.ogg`, `.oga`, `.opus`) | implemented: page parse with CRC, Vorbis identification/comment headers, OpusHead/OpusTags, granule duration from the file tail, multiple logical streams listed |

Wave 7 viewers are written in Blood. MP3, FLAC, and OGG seek through tags and headers with size caps so hostile files fail safely. FLAC waveform peaks decode a bounded prefix in Blood. MP3, Vorbis, and Opus peaks use ffmpeg when present and otherwise print a clear note. `--play` shells out to a system player when one is installed.

### Wave 8

| Format | Status |
| --- | --- |
| M4A (`.m4a`, `.m4b`) | implemented: ISO BMFF/QuickTime box walker, `ftyp` brands, `moov`/`mvhd` duration, AAC/ALAC/Opus sample entries, iTunes `ilst` tags, cover art, Nero `chpl` chapters, optional ffmpeg waveform and `--play` |
| MP4 (`.mp4`, `.m4v`) | implemented: per-track table, `avc1`/`hvc1`/`mp4v` codecs, width/height, `stts` frame rate, `stsz` sample counts, edit lists, fragmented `moof`/`mvex`, moov-at-end seeking, optional ffmpeg storyboard and `--play` |
| MOV (`.mov`) | implemented: QuickTime `ftyp qt  ` and leading `moov`/`mdat`/`wide`/`free` atoms, `udta` keys, MPEG-4 Visual or H.264 tracks, storyboard preview |

Wave 8 viewers are written in Blood. The shared box walker handles 64-bit `largesize`, `size=0` to EOF, nested depth limits, and hostile sizes past EOF. `mdat` is measured and skipped. M4A waveform peaks and MP4/MOV thumbnails use ffmpeg when present and otherwise print a clear note. `--play` shells out to ffplay, mpv, or xdg-open when one is installed.

### Wave 9

| Format | Status |
| --- | --- |
| MKV (`.mkv`, `.mka`, `.mk3d`) | implemented: EBML header, SeekHead jumps, Info/Tracks/Tags/Chapters/Attachments/Cues, per-track table, optional ffmpeg storyboard or waveform and `--play` |
| WebM (`.webm`, `.weba`) | implemented: DocType `webm`, VP8/VP9/AV1 and Opus/Vorbis tracks, live files without Duration estimated from the last Cluster timestamp |

Wave 9 viewers are written in Blood. The shared EBML reader decodes 1–8 byte VINTs, rejects invalid markers, and treats unknown-size Segments and Clusters as live streams. Clusters and SimpleBlocks are skipped by size. Missing Duration is estimated from a bounded tail scan and marked as an estimate. Video storyboards and audio waveforms use ffmpeg when present and otherwise print a clear note.

### Wave 10

| Format | Status |
| --- | --- |
| tar (`.tar`) | implemented: ustar/GNU/PAX entry table, GNU long names/links, PAX path/size overrides, sparse/unknown notes, `-n`, `--all`, `--entry` |
| gzip (`.gz`, `.tar.gz`, `.tgz`) | implemented: FNAME/FCOMMENT/MTIME/OS/FEXTRA, multi-member streams, ISIZE, tar sniff after inflate, text/hex preview otherwise |
| zstd (`.zst`, `.tar.zst`, `.tzst`) | implemented: frame window/content size/dict id/checksum, skippable frames, multi-frame streams, tar sniff after decode |

Wave 10 viewers are written in Blood. The tar reader stops at two zero blocks, rejects negative or huge sizes, and displays path-traversal names without extracting. Gzip reuses the streaming inflate path. Zstd uses the Blood stdlib decoder. Nested archives stop at a depth cap.

### Wave 11

| Format | Status |
| --- | --- |
| 7z (`.7z`) | implemented: signature header, next-header offset/CRC, plain and LZMA/LZMA2 encoded headers, names, sizes, mtimes, attributes, solid/encrypted flags, `-n`, `--all`; `--entry` for stored/copy members |
| RAR (`.rar`) | implemented: RAR4 and RAR5 signatures, archive/file headers, names, sizes, mtimes, host OS, method, solid/encrypted/multivolume flags; listing only |
| xz (`.xz`, `.txz`, `.tar.xz`) | implemented: stream/block headers, check type, LZMA2 decode under the 32 MiB preview budget; tar payloads list as tar |
| bzip2 (`.bz2`, `.tbz2`, `.tar.bz2`) | implemented: block-size header, BWT/Huffman decode under the same budget; tar payloads list as tar |

Wave 11 viewers are written in Blood. 7z decodes encoded headers with the in-tree LZMA/LZMA2 decoder. RAR is listing-only; `--entry` prints an unsupported note. xz and bzip2 decompress in Blood and preview text the same way gzip does. Hostile files hit size, depth, and count caps; truncated streams warn in the default view and exit 1 with `--all`.

### Wave 12

| Format | Status |
| --- | --- |
| SVG (`.svg`) | implemented: dimensions/viewBox, element counts, title/desc, embedded raster refs, text listing, highlighted source, cheap shape raster; scripts are not executed and external refs are not fetched |
| BMP (`.bmp`) | implemented: CORE/INFO/V4/V5, 1/4/8/16/24/32-bit, RLE4/RLE8, bitfields, top-down; decoded in Blood |
| TIFF (`.tif`, `.tiff`) | implemented: II/MM, BigTIFF, IFD walk with cycle guard, dimensions, compression, photometric, EXIF, multi-page count; uncompressed/PackBits/LZW/Deflate preview |
| ICO / CUR (`.ico`, `.cur`) | implemented: directory of every image with size, bpp, and PNG vs BMP payload; preview of the largest |
| WebP (`.webp`) | implemented: RIFF chunks, VP8/VP8L/VP8X, dimensions, alpha/animation/ICC/EXIF flags; native Blood decode when the image package succeeds |
| AVIF / HEIC (`.avif`, `.heic`, `.heif`) | implemented: ISO BMFF brands, meta/iinf/iprp/ispe/pixi/colr, primary/grid/thumbnail/EXIF items; preview via ffmpeg or heif-convert with a note when missing |

Wave 12 viewers are written in Blood. Detection uses magic plus extension fallback. Preview budgets and depth guards stay in place. Truncated or corrupt files print a readable note in the default view and exit 1 with `--all`. TIFF DateTime values are shown as UTC.

### Wave 13

| Format | Status |
| --- | --- |
| Fonts (`.ttf`, `.otf`, `.ttc`, `.woff`, `.woff2`) | implemented: table directory, name table, OS/2 metrics, glyph count, cmap coverage, variable axes; WOFF inflate; WOFF2 header plus Brotli note |
| ELF | implemented: 32/64-bit, endianness, type, machine, entry, program/section headers, interpreter, `DT_NEEDED`, symbols, build-id; never executed |
| Hex dump | implemented: offset/hex/ASCII fallback for unknown binary files, `-n` limited |
| iCalendar (`.ics`) | implemented: line unfolding, events/todos table, timezone offsets, UTC display |
| Email (`.eml`) | implemented: headers, MIME tree, quoted-printable/base64, text/plain body, HTML as text, attachments; no remote fetches |
| mbox (`.mbox`) | implemented: message index, `-n`/`--all`, `--entry N` |
| AVI (`.avi`) | implemented: RIFF header, streams, FourCC, dimensions, fps, sample rate, duration, idx1/OpenDML notes, optional ffmpeg storyboard and `--play` |
| AAC (`.aac`) | implemented: ADTS header, profile, sample rate, channels, bitrate, duration estimate, ID3 skip, optional ffmpeg waveform |
| Arrow ZSTD bodies | implemented: ZSTD-compressed record batch bodies decode and preview rows |

Wave 13 viewers are written in Blood. Detection uses magic plus extension fallback. Budgets and depth guards stay in place. Truncated or corrupt files print a readable note in the default view and exit 1 with `--all`. Dates are shown as UTC.

## Upcoming waves

Follow-ups that are not part of this roadmap wave: WOFF2 Brotli decode, LZ4 Arrow bodies, and a full TrueType outline rasterizer.
