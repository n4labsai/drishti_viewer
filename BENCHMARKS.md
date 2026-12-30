# Drishti v1 benchmarks

Verified on this Linux x86-64 VM after the v1 viewer was already working. Wave 2 fixture timings are included at the end for the new office formats.

## Method

- Host: Linux x86-64, kernel `6.12.120+`
- Toolchain: Blood `0.0.25`, release `blood build -o ./drishti`
- Binary: `3,385,760` bytes
- Isolation: cgroup v2 at `/sys/fs/cgroup/drishti-bench`
- Memory: peak of sampled `memory.current` while the process ran. This VM accepts writes to `memory.peak` but does not reset that file, so the peak was sampled instead.
- Cache: page cache dropped (`drop_caches`) before every measured run
- Output: stdout and stderr discarded
- Statistic: median wall time and median cgroup peak
- Runs: 7 for small fixtures, 5 for large files, 3 for LibreOffice

LibreOffice Calc GUI timings run until a LibreOffice window appears, then 3 seconds of settle. Headless LibreOffice is `soffice --headless --convert-to csv`.

Comparison tools on this VM: LibreOffice Calc 24.2.7.2 (GUI and headless), openpyxl 3.1.2, pandas 2.1.4, `jq`, `bat` (`batcat`), `pandoc`, Pillow, ImageMagick (`identify` / `convert`), `less`, `cat`, `unzip`.

Large inputs were generated for the comparison and are not checked into `fixtures/`:

| File | Size |
| --- | --- |
| `large.txt` | 13,400,000 bytes, 200,000 lines |
| `large.csv` | 1,397,800 bytes, 50,000 rows |
| `large.json` | 1,007,780 bytes, 20,000 objects |
| `large.md` | 573,799 bytes |
| `large.xlsx` | 173,651 bytes, 8,000 rows |
| `large.png` | 168,451 bytes, 1600x1000 |
| `large.jpg` | 262,840 bytes, 1600x1000 |
| `large.zip` | 876,821 bytes |

## Small fixtures

| Command | Median time | Median cgroup peak |
| --- | --- | --- |
| `drishti --detect fixtures/hello.txt` | 10.93 ms | 2.56 MiB |
| `drishti fixtures/hello.txt` | 13.11 ms | 2.56 MiB |
| `cat fixtures/hello.txt` | 8.02 ms | 0.68 MiB |
| `less -E fixtures/hello.txt` | 10.85 ms | 1.19 MiB |
| `batcat --paging=never fixtures/hello.txt` | 42.08 ms | 7.62 MiB |
| `drishti fixtures/readme.md` | 9.65 ms | 3.06 MiB |
| `pandoc -t plain fixtures/readme.md` | 158.17 ms | 32.96 MiB |
| `drishti fixtures/people.csv` | 10.54 ms | 2.58 MiB |
| pandas `read_csv(people.csv)` | 1018.13 ms | 77.99 MiB |
| `drishti fixtures/sample.json` | 6.68 ms | 2.81 MiB |
| `jq . fixtures/sample.json` | 11.24 ms | 2.18 MiB |
| `drishti fixtures/sample.xlsx` | 12.45 ms | 2.81 MiB |
| openpyxl `load_workbook(sample.xlsx)` | 731.80 ms | 48.90 MiB |
| pandas `read_excel(sample.xlsx)` | 1503.46 ms | 98.56 MiB |
| LibreOffice headless convert `sample.xlsx` | 1663.35 ms | 228.96 MiB |
| `drishti fixtures/sample.png` | 16.91 ms | 2.81 MiB |
| `identify fixtures/sample.png` | 45.74 ms | 8.20 MiB |
| `convert fixtures/sample.png txt:-` | 88.85 ms | 8.54 MiB |
| Pillow open/load `sample.png` | 239.18 ms | 18.49 MiB |
| `drishti fixtures/sample.zip` | 10.48 ms | 2.81 MiB |
| `unzip -l fixtures/sample.zip` | 7.19 ms | 1.55 MiB |
| `drishti fixtures` | 8.92 ms | 2.31 MiB |

## Large files

| Command | Median time | Median cgroup peak |
| --- | --- | --- |
| `drishti large.txt` (default 200-line cap) | 11.19 ms | 2.74 MiB |
| `drishti --all large.txt` | 58.41 ms | 30.07 MiB |
| `cat large.txt` | 31.12 ms | 13.62 MiB |
| `less -E large.txt` | 238.76 ms | 14.18 MiB |
| `batcat --paging=never large.txt` | 157.93 ms | 20.88 MiB |
| `drishti large.csv` (default cap) | 43.68 ms | 12.05 MiB |
| `drishti --all large.csv` | 58.51 ms | 13.76 MiB |
| pandas `read_csv(large.csv)` | 1108.92 ms | 89.11 MiB |
| `drishti large.json` | 47.51 ms | 7.30 MiB |
| `jq . large.json` | 121.45 ms | 15.02 MiB |
| `drishti large.md` | 39.93 ms | 6.05 MiB |
| `pandoc -t plain large.md` | 5618.05 ms | 294.23 MiB |
| `drishti large.xlsx` | 85.81 ms | 10.55 MiB |
| openpyxl read-only scan of `large.xlsx` | 1129.80 ms | 50.25 MiB |
| pandas `read_excel(large.xlsx)` | 2120.81 ms | 102.72 MiB |
| LibreOffice headless convert `large.xlsx` | 2381.76 ms | 229.05 MiB |
| LibreOffice Calc GUI open `large.xlsx` | 5118.18 ms | 201.34 MiB |
| `drishti large.png` | 29.44 ms | 9.55 MiB |
| `drishti large.jpg` | 23.70 ms | 10.05 MiB |
| `identify large.png` | 38.34 ms | 8.30 MiB |
| `convert large.png txt:-` | 30435.19 ms | 20.00 MiB |
| Pillow open/load `large.png` | 197.48 ms | 24.50 MiB |
| `drishti large.zip` | 19.06 ms | 5.32 MiB |
| `unzip -l large.zip` | 9.01 ms | 1.55 MiB |

Default text viewing stays near 3 MiB on a 13.4 MB / 200,000-line file because Drishti reads 64 KiB chunks and stops at the line cap. `--all` streams the file and peaks at 30.07 MiB.

On the 8,000-row workbook, Drishti used 10.55 MiB and 85.81 ms. LibreOffice Calc GUI used 201.34 MiB; headless conversion used 229.05 MiB.

## Wave 2 office and PDF

Linux cgroup medians from Wave 2 local testing, plus a follow-up `large.pdf` run on this VM after `/ToUnicode` decoding landed.

### DOCX

| File | Tool | Median time | Median cgroup peak |
| --- | --- | --- | --- |
| `sample.docx` | Drishti | 1.6 ms | 4.0 MiB |
| `sample.docx` | pandoc | 13.0 ms | 30.7 MiB |
| `sample.docx` | LibreOffice Writer GUI | 547.3 ms | 319.6 MiB |
| `large.docx` (20 pages) | Drishti `--all` | 2.0 ms | 4.4 MiB |
| `large.docx` (20 pages) | pandoc | 187.4 ms | 128.2 MiB |
| `large.docx` (20 pages) | LibreOffice Writer GUI | 537.3 ms | 323.9 MiB |

### PPTX

| File | Tool | Median time | Median cgroup peak |
| --- | --- | --- | --- |
| `sample.pptx` (2 slides) | Drishti `--all --notes` | 1.3 ms | 4.0 MiB |
| `sample.pptx` (2 slides) | LibreOffice Impress GUI | 445.5 ms | 215.3 MiB |
| `large.pptx` (30 slides) | Drishti `--all --notes` | 2.8 ms | 4.2 MiB |
| `large.pptx` (30 slides) | LibreOffice Impress GUI | 824.1 ms | 285.6 MiB |

### PDF

`large.pdf` is a 50-page LibreOffice export (143,743 bytes) with embedded Carlito/Caladea subset fonts and `/ToUnicode` CMaps. After CMap decoding, `drishti --all` extracts the same 9,150 words as `pdftotext`.

Measured on this VM with the same cgroup method as the v1 tables: page cache dropped before each sample, stdout discarded, median of 7 runs. Release binary for this run: `3,410,336` bytes.

| Command | Median time | Median cgroup peak |
| --- | --- | --- |
| `drishti --page 1 large.pdf` | 6.52 ms | 3.33 MiB |
| `drishti --all large.pdf` | 53.71 ms | 3.36 MiB |
| `pdftotext large.pdf` (this VM) | 179.19 ms | 15.38 MiB |

Wave 2 local comparison figures for the same file:

| Tool | Median time | Median RAM |
| --- | --- | --- |
| `pdftotext` | 51.7 ms | 17.8 MiB |
| LibreOffice Draw GUI | 987.9 ms | 265.6 MiB |

## Wave 4 YAML, TOML, and XML

Linux wall-clock medians from `bench/compare_viewers.py` on this VM after Wave 4 landed. Large inputs were generated by that harness and are not checked into `fixtures/`. Stdout was discarded. These figures are process wall times, not the earlier cgroup `memory.peak` method.

| File | Size |
| --- | --- |
| `large.yaml` | 373,801 bytes, 8,000 items |
| `large.toml` | 197,798 bytes, 4,000 `[[item]]` tables |
| `large.xml` | 397,823 bytes, 8,000 `<item>` elements |

Release binary for this run: `3,709,344` bytes.

| Command | Median time |
| --- | --- |
| `drishti large.yaml --all` | 7.17 ms |
| `yq . large.yaml` | 300.98 ms |
| `python3 yaml.safe_load large.yaml` | 1094.30 ms |
| `cat large.yaml` | 0.54 ms |
| `drishti large.toml --all` | 3.89 ms |
| `python3 tomllib.load large.toml` | 71.70 ms |
| `cat large.toml` | 0.50 ms |
| `drishti large.xml --all` | 8.52 ms |
| `xmllint --format large.xml` | 10.73 ms |
| `cat large.xml` | 0.51 ms |

`bat` / `batcat` was not installed on this VM. Cgroup peak RAM for these Wave 4 files is pending a local measurement with the v1 cgroup method.

## Wave 5 INI, SQLite, and Parquet

Measured on this Linux x86-64 VM on 2026-12-28 after Wave 5 landed. Host kernel `6.12.120+`, Blood `0.0.25`, release binary `3,914,696` bytes. Harness: `bench/compare_viewers.py --wave 5`. Wall time is process wall clock; CPU and peak RSS come from `/usr/bin/time`. Stdout was discarded. Median of 5 runs.

Large inputs were generated by that harness and are not checked into `fixtures/`:

| File | Size |
| --- | --- |
| `large.ini` | 2,277,802 bytes, 100,002 lines |
| `large.sqlite` | 23,048,192 bytes, 1,000,000 `events` rows |
| `large.parquet` | 12,675,187 bytes, 1,000,000 rows, Snappy + dictionary |

| Command | Wall ms | CPU ms | Peak RSS MiB |
| --- | --- | --- | --- |
| `drishti large.ini` (default 200-line cap) | 3.52 | 0.00 | 5.93 |
| `drishti large.ini --all` | 33.54 | 20.00 | 15.56 |
| `cat large.ini` | 2.87 | 0.00 | 2.11 |
| `crudini --get large.ini root name` | 3785.32 | 3680.00 | 176.29 |
| `drishti large.sqlite` | 4.35 | 0.00 | 5.98 |
| `drishti large.sqlite --table events -n 20` | 4.20 | 0.00 | 6.01 |
| `sqlite3 large.sqlite` schema + first 20 rows | 3.26 | 0.00 | 4.33 |
| `python3 sqlite3` first 20 rows | 30.61 | 20.00 | 11.87 |
| `drishti large.parquet` | 29.81 | 20.00 | 16.93 |
| `drishti large.parquet --all` | 150.64 | 140.00 | 27.28 |
| `python3 pyarrow` first 20 rows | 248.28 | 240.00 | 79.49 |
| `python3 duckdb` first 20 rows | 202.49 | 210.00 | 83.62 |
| `python3 pyarrow read_table large.parquet` | 614.86 | 670.00 | 163.16 |

Default views stop early: the 100k-line INI prints 200 lines, the 1M-row SQLite table prints the default row cap, and the 1M-row Parquet preview stops at row 199. `less` and `sqlitebrowser` were not installed on this VM.

## Wave 6 Arrow, Avro, and WAV

Measured on this Linux x86-64 VM on 2026-12-29 after Wave 6 landed. Host kernel `6.12.120+`, Blood `0.0.25`, release binary `4,307,416` bytes. Harness: `bench/compare_viewers.py --wave 6`. Wall time is process wall clock; CPU and peak RSS come from `/usr/bin/time`. Stdout was discarded. Median of 5 runs.

Large inputs were generated by that harness and are not checked into `fixtures/`:

| File | Size |
| --- | --- |
| `large.arrow` | 3,515,538 bytes, 200,000 rows, uncompressed IPC |
| `large.avro` | 2,884,613 bytes, 200,000 records, null codec |
| `large.wav` | 5,292,044 bytes, 30 s stereo 44.1 kHz PCM |

| Command | Wall ms | CPU ms | Peak RSS MiB |
| --- | --- | --- | --- |
| `drishti large.arrow` | 9.92 | 0.00 | 6.82 |
| `drishti large.arrow --all` | 111.32 | 70.00 | 15.82 |
| `python3 pyarrow` first 20 rows | 435.38 | 360.00 | 56.35 |
| `drishti large.avro` | 13.84 | 0.00 | 6.14 |
| `drishti large.avro --all` | 181.41 | 130.00 | 21.18 |
| `python3 fastavro` first 20 rows | 112.98 | 70.00 | 19.92 |
| `drishti large.wav` | 26.81 | 10.00 | 5.80 |
| `python3 wave` header | 35.31 | 10.00 | 10.01 |
| `ffprobe large.wav` | 130.68 | 80.00 | 50.34 |

Default views stop early: the 200k-row Arrow and Avro files print the default row cap, and the 30-second WAV samples a bounded set of peak buckets. `duckdb` could not preview the Arrow IPC file on this VM. `soxi`, `mediainfo`, and `avro-tools` were not installed.

## Wave 7 MP3, FLAC, OGG, and Opus

Measured on this Linux x86-64 VM on 2026-12-29 after Wave 7 landed. Host kernel `6.12.120+`, Blood `0.0.25`, release binary `4,434,392` bytes. Harness: `bench/compare_viewers.py --wave 7`. Wall time is process wall clock; CPU and peak RSS come from `/usr/bin/time`. Stdout was discarded. Median of 5 runs.

Large inputs were generated by that harness with ffmpeg from a 30-second stereo 44.1 kHz WAV and are not checked into `fixtures/`:

| File | Size |
| --- | --- |
| `large.mp3` | 481,115 bytes, 30 s stereo 128 kbps |
| `large.flac` | 932,259 bytes, 30 s stereo |
| `large.ogg` | 103,914 bytes, 30 s stereo Vorbis |
| `large.opus` | 502,184 bytes, 30 s stereo Opus |

| Command | Wall ms | CPU ms | Peak RSS MiB |
| --- | --- | --- | --- |
| `drishti large.mp3 --no-preview` | 2.18 | 0.00 | 6.09 |
| `drishti large.mp3` | 65.43 | 60.00 | 52.86 |
| `ffprobe large.mp3` | 43.88 | 30.00 | 50.99 |
| `mediainfo large.mp3` | 9.26 | 0.00 | 14.07 |
| `exiftool large.mp3` | 76.21 | 60.00 | 17.89 |
| `python3 mutagen large.mp3` | 42.83 | 30.00 | 14.68 |
| `drishti large.flac --no-preview` | 2.33 | 0.00 | 6.01 |
| `drishti large.flac` | 5.94 | 0.00 | 6.88 |
| `ffprobe large.flac` | 43.46 | 30.00 | 50.44 |
| `mediainfo large.flac` | 9.27 | 0.00 | 14.23 |
| `exiftool large.flac` | 75.04 | 60.00 | 17.78 |
| `soxi large.flac` | 3.81 | 0.00 | 5.25 |
| `python3 mutagen large.flac` | 43.12 | 30.00 | 14.53 |
| `drishti large.ogg --no-preview` | 2.26 | 0.00 | 6.20 |
| `drishti large.ogg` | 66.48 | 60.00 | 52.69 |
| `ffprobe large.ogg` | 45.26 | 30.00 | 51.25 |
| `mediainfo large.ogg` | 10.11 | 0.00 | 14.58 |
| `exiftool large.ogg` | 75.95 | 70.00 | 17.77 |
| `soxi large.ogg` | 3.82 | 0.00 | 5.46 |
| `python3 mutagen large.ogg` | 45.25 | 40.00 | 14.67 |
| `drishti large.opus --no-preview` | 2.31 | 0.00 | 6.17 |
| `drishti large.opus` | 73.67 | 70.00 | 52.48 |
| `ffprobe large.opus` | 46.22 | 30.00 | 50.66 |
| `mediainfo large.opus` | 10.92 | 0.00 | 14.34 |
| `exiftool large.opus` | 74.96 | 60.00 | 17.87 |
| `python3 mutagen large.opus` | 43.72 | 40.00 | 14.66 |

Metadata views stay near 6 MiB because Drishti seeks through tags and headers. Default MP3, Vorbis, and Opus views spawn ffmpeg for a 6-second mono PCM preview capped at 96,000 bytes; `/usr/bin/time` peak RSS then includes that decoder, which is why those rows sit near 53 MiB. FLAC default preview decodes a bounded prefix in Blood and stays near 6.88 MiB. `soxi` could not read the MP3 or Opus files on this VM.

## Wave 8 M4A, MP4, and MOV

Measured on this Linux x86-64 VM on 2026-12-29 after Wave 8 landed. Host kernel `6.12.120+`, Blood `0.0.25`, release binary `4,528,600` bytes. Harness: `bench/compare_viewers.py --wave 8`. Wall time is process wall clock; CPU and peak RSS come from `/usr/bin/time`. Stdout was discarded. Median of 5 runs.

Large inputs were generated by that harness with ffmpeg and are not checked into `fixtures/`:

| File | Size |
| --- | --- |
| `large.m4a` | 486,586 bytes, 30 s mono AAC |
| `large.mp4` | 410,620 bytes, 30 s 320x240 H.264 + AAC |
| `large.mov` | 1,056,518 bytes, 30 s 320x240 MPEG-4 Visual |

| Command | Wall ms | CPU ms | Peak RSS MiB |
| --- | --- | --- | --- |
| `drishti large.m4a --no-preview` | 2.10 | 0.00 | 6.14 |
| `drishti large.m4a` | 60.66 | 50.00 | 53.12 |
| `ffprobe large.m4a` | 45.24 | 30.00 | 51.85 |
| `mediainfo large.m4a` | 13.75 | 10.00 | 15.00 |
| `exiftool large.m4a` | 90.71 | 80.00 | 21.29 |
| `MP4Box -info large.m4a` | 45.97 | 40.00 | 48.76 |
| `python3 mutagen large.m4a` | 44.09 | 30.00 | 14.66 |
| `drishti large.mp4 --no-preview` | 2.11 | 0.00 | 6.09 |
| `drishti large.mp4` | 108.54 | 150.00 | 63.88 |
| `ffprobe large.mp4` | 50.01 | 40.00 | 54.46 |
| `mediainfo large.mp4` | 16.54 | 10.00 | 16.38 |
| `exiftool large.mp4` | 95.57 | 80.00 | 21.29 |
| `MP4Box -info large.mp4` | 50.84 | 40.00 | 48.80 |
| `python3 mutagen large.mp4` | 44.33 | 30.00 | 14.53 |
| `drishti large.mov --no-preview` | 2.36 | 0.00 | 6.09 |
| `drishti large.mov` | 96.00 | 130.00 | 57.09 |
| `ffprobe large.mov` | 45.87 | 40.00 | 51.32 |
| `mediainfo large.mov` | 11.92 | 0.00 | 15.26 |
| `exiftool large.mov` | 91.85 | 80.00 | 21.29 |
| `MP4Box -info large.mov` | 47.47 | 40.00 | 48.73 |
| `python3 mutagen large.mov` | 45.90 | 40.00 | 14.61 |

Metadata views stay near 6 MiB because Drishti seeks ISO BMFF boxes and never loads `mdat`. Default M4A views spawn ffmpeg for a 6-second mono PCM preview; default MP4/MOV views spawn ffmpeg once for six 48x27 RGB thumbnails. `/usr/bin/time` peak RSS then includes that decoder.

## Wave 9 MKV and WebM

Measured on this Linux x86-64 VM on 2026-12-30 after Wave 9 landed. Host kernel `6.12.120+`, Blood `0.0.25`, release binary `4,639,192` bytes. Harness: `bench/compare_viewers.py --wave 9`. Wall time is process wall clock; CPU and peak RSS come from `/usr/bin/time`. Stdout was discarded. Median of 5 runs.

Large inputs were generated by that harness with ffmpeg and are not checked into `fixtures/`:

| File | Size |
| --- | --- |
| `large.mkv` | 400,952 bytes, 30 s 320x240 H.264 + AAC |
| `large.webm` | 808,456 bytes, 30 s 320x240 VP9 + Opus |
| `large.mka` | 269,526 bytes, 30 s mono AAC |
| `large.weba` | 309,364 bytes, 30 s mono Opus |

| Command | Wall ms | CPU ms | Peak RSS MiB |
| --- | --- | --- | --- |
| `drishti large.mkv --no-preview` | 3.89 | 0.00 | 6.28 |
| `drishti large.mkv` | 185.12 | 290.00 | 63.85 |
| `ffprobe large.mkv` | 75.68 | 60.00 | 54.19 |
| `mediainfo large.mkv` | 25.93 | 20.00 | 15.71 |
| `exiftool large.mkv` | 110.29 | 100.00 | 17.67 |
| `mkvinfo large.mkv` | 41.69 | 30.00 | 15.20 |
| `mkvmerge -J large.mkv` | 44.94 | 30.00 | 18.70 |
| `drishti large.webm --no-preview` | 3.71 | 0.00 | 6.29 |
| `drishti large.webm` | 291.66 | 450.00 | 57.27 |
| `ffprobe large.webm` | 72.03 | 60.00 | 52.19 |
| `mediainfo large.webm` | 30.40 | 20.00 | 15.71 |
| `exiftool large.webm` | 109.65 | 100.00 | 17.66 |
| `mkvinfo large.webm` | 42.20 | 30.00 | 15.37 |
| `mkvmerge -J large.webm` | 46.00 | 30.00 | 18.85 |
| `drishti large.mka --no-preview` | 3.74 | 0.00 | 6.21 |
| `drishti large.mka` | 92.98 | 90.00 | 49.24 |
| `ffprobe large.mka` | 71.89 | 60.00 | 51.57 |
| `mediainfo large.mka` | 20.83 | 10.00 | 14.94 |
| `exiftool large.mka` | 109.31 | 100.00 | 17.75 |
| `mkvinfo large.mka` | 41.94 | 30.00 | 15.17 |
| `mkvmerge -J large.mka` | 44.10 | 30.00 | 18.71 |
| `drishti large.weba --no-preview` | 3.86 | 0.00 | 6.27 |
| `drishti large.weba` | 94.91 | 90.00 | 52.29 |
| `ffprobe large.weba` | 60.15 | 40.00 | 50.65 |
| `mediainfo large.weba` | 19.81 | 10.00 | 15.21 |
| `exiftool large.weba` | 108.71 | 100.00 | 17.67 |
| `mkvinfo large.weba` | 40.48 | 30.00 | 15.27 |
| `mkvmerge -J large.weba` | 40.26 | 30.00 | 18.75 |

Metadata views stay near 6.3 MiB because Drishti seeks EBML headers, SeekHead entries, and track metadata and never loads Cluster payloads. Default MKV/WebM video views spawn ffmpeg once for six 48x27 RGB thumbnails; default MKA/WEBA views spawn ffmpeg for a 6-second mono PCM preview. `/usr/bin/time` peak RSS then includes that decoder.
