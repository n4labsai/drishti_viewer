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

Measured on this Linux x86-64 VM on 2026-12-30 after the v0.7.2 harness fix. Host kernel `6.12.120+`, Blood `0.0.25`, release binary `4,639,192` bytes. Harness: `bench/compare_viewers.py --wave 6`. Wall time is process wall clock; CPU comes from `os.wait4` `ru_utime+ru_stime`; peak RSS uses a fresh per-command child cgroup `memory.peak` only when the harness created that cgroup, otherwise `wait4+vmhwm`. Ambient/shared cgroup peaks are ignored. Stdout was discarded. Median of 5 runs. Peak RSS method: `wait4+vmhwm`.

Large inputs were generated by that harness and are not checked into `fixtures/`:

| File | Size |
| --- | --- |
| `large.arrow` | 3,515,538 bytes, 200,000 rows, uncompressed IPC |
| `large.avro` | 2,884,613 bytes, 200,000 records, null codec |
| `large.wav` | 5,292,044 bytes, 30 s stereo 44.1 kHz PCM |

| Command | Wall ms | CPU ms | Peak RSS MiB |
| --- | --- | --- | --- |
| `drishti large.wav` | 30.36 | 14.47 | 6.10 |
| `python3 wave large.wav` | 23.75 | 21.25 | 10.00 |
| `ffprobe large.wav` | 109.19 | 78.19 | 50.71 |
| `mediainfo large.wav` | 26.53 | 26.10 | 14.42 |
| `drishti large.arrow` | 8.39 | 3.82 | 7.00 |
| `drishti large.arrow --all` | 101.83 | 67.53 | 16.18 |
| `python3 pyarrow first 20` | 309.43 | 342.89 | 56.60 |
| `drishti large.avro` | 13.84 | 6.35 | 5.86 |
| `drishti large.avro --all` | 273.20 | 135.94 | 21.21 |
| `python3 fastavro first 20` | 85.12 | 63.98 | 18.41 |

Default views stop early: the 200k-row Arrow and Avro files print the default row cap, and the 30-second WAV samples a bounded set of peak buckets.

## Wave 7 MP3, FLAC, OGG, and Opus

Measured on this Linux x86-64 VM on 2026-12-30 after the v0.7.2 harness fix. Host kernel `6.12.120+`, Blood `0.0.25`, release binary `4,639,192` bytes. Harness: `bench/compare_viewers.py --wave 7`. Wall time is process wall clock; CPU comes from `os.wait4`; peak RSS method `wait4+vmhwm`. Stdout was discarded. Median of 5 runs.

Large inputs were generated by that harness with ffmpeg from a 30-second stereo 44.1 kHz WAV and are not checked into `fixtures/`:

| File | Size |
| --- | --- |
| `large.mp3` | 481,115 bytes, 30 s stereo 128 kbps |
| `large.flac` | 932,259 bytes, 30 s stereo |
| `large.ogg` | 103,914 bytes, 30 s stereo Vorbis |
| `large.opus` | 502,184 bytes, 30 s stereo Opus |

| Command | Wall ms | CPU ms | Peak RSS MiB |
| --- | --- | --- | --- |
| `drishti large.mp3 --no-preview` | 2.91 | 2.32 | 6.05 |
| `drishti large.mp3` | 116.05 | 98.42 | 53.02 |
| `ffprobe large.mp3` | 71.78 | 70.85 | 51.13 |
| `mediainfo large.mp3` | 15.62 | 15.20 | 14.10 |
| `exiftool large.mp3` | 116.44 | 115.89 | 18.01 |
| `python3 mutagen large.mp3` | 72.39 | 72.02 | 14.75 |
| `drishti large.flac --no-preview` | 2.38 | 2.23 | 6.09 |
| `drishti large.flac` | 8.49 | 8.32 | 6.64 |
| `ffprobe large.flac` | 70.10 | 69.39 | 50.69 |
| `mediainfo large.flac` | 15.04 | 14.71 | 14.28 |
| `exiftool large.flac` | 113.34 | 113.00 | 17.97 |
| `python3 mutagen large.flac` | 72.71 | 72.42 | 14.63 |
| `drishti large.ogg --no-preview` | 2.82 | 2.66 | 6.32 |
| `drishti large.ogg` | 93.69 | 99.15 | 52.92 |
| `ffprobe large.ogg` | 71.28 | 70.55 | 51.48 |
| `mediainfo large.ogg` | 16.34 | 15.92 | 14.59 |
| `exiftool large.ogg` | 113.75 | 113.34 | 17.98 |
| `python3 mutagen large.ogg` | 72.01 | 71.80 | 14.69 |
| `drishti large.opus --no-preview` | 2.89 | 2.77 | 6.25 |
| `drishti large.opus` | 112.51 | 117.97 | 52.81 |
| `ffprobe large.opus` | 68.91 | 68.27 | 50.86 |
| `mediainfo large.opus` | 20.15 | 17.49 | 14.50 |
| `exiftool large.opus` | 124.46 | 119.41 | 18.03 |
| `python3 mutagen large.opus` | 74.82 | 74.54 | 14.69 |

Metadata views stay near 6 MiB because Drishti seeks through tags and headers. Default MP3, Vorbis, and Opus views spawn ffmpeg for a 6-second mono PCM preview capped at 96,000 bytes; peak RSS then includes that decoder, which is why those rows sit near 53 MiB. FLAC default preview decodes a bounded prefix in Blood and stays near 6.64 MiB.

## Wave 8 M4A, MP4, and MOV

Measured on this Linux x86-64 VM on 2026-12-30 after the v0.7.2 harness fix. Host kernel `6.12.120+`, Blood `0.0.25`, release binary `4,639,192` bytes. Harness: `bench/compare_viewers.py --wave 8`. Wall time is process wall clock; CPU comes from `os.wait4`; peak RSS method `wait4+vmhwm`. Stdout was discarded. Median of 5 runs.

Large inputs were generated by that harness with ffmpeg and are not checked into `fixtures/`:

| File | Size |
| --- | --- |
| `large.m4a` | 486,586 bytes, 30 s mono AAC |
| `large.mp4` | 410,620 bytes, 30 s 320x240 H.264 + AAC |
| `large.mov` | 1,056,518 bytes, 30 s 320x240 MPEG-4 Visual |

| Command | Wall ms | CPU ms | Peak RSS MiB |
| --- | --- | --- | --- |
| `drishti large.m4a --no-preview` | 2.55 | 2.40 | 6.10 |
| `drishti large.m4a` | 79.61 | 85.00 | 53.39 |
| `ffprobe large.m4a` | 71.72 | 71.03 | 51.83 |
| `mediainfo large.m4a` | 15.88 | 15.55 | 15.14 |
| `exiftool large.m4a` | 103.93 | 103.51 | 21.24 |
| `python3 mutagen large.m4a` | 56.07 | 55.84 | 14.68 |
| `drishti large.mp4 --no-preview` | 2.72 | 2.56 | 6.06 |
| `drishti large.mp4` | 152.63 | 219.53 | 64.16 |
| `ffprobe large.mp4` | 75.51 | 74.78 | 54.37 |
| `mediainfo large.mp4` | 17.46 | 17.12 | 16.45 |
| `exiftool large.mp4` | 146.10 | 145.76 | 21.25 |
| `python3 mutagen large.mp4` | 74.32 | 74.09 | 14.69 |
| `drishti large.mov --no-preview` | 2.49 | 2.36 | 6.09 |
| `drishti large.mov` | 138.63 | 187.29 | 57.31 |
| `ffprobe large.mov` | 69.32 | 68.65 | 51.44 |
| `mediainfo large.mov` | 17.37 | 17.09 | 15.34 |
| `exiftool large.mov` | 146.23 | 145.87 | 21.26 |
| `python3 mutagen large.mov` | 73.17 | 72.92 | 14.74 |

Metadata views stay near 6 MiB because Drishti seeks ISO BMFF boxes and never loads `mdat`. Default M4A views spawn ffmpeg for a 6-second mono PCM preview; default MP4/MOV views spawn ffmpeg once for six 48x27 RGB thumbnails. Peak RSS then includes that decoder.

## Wave 9 MKV and WebM

Measured on this Linux x86-64 VM on 2026-12-30 after the v0.7.2 harness fix. Host kernel `6.12.120+`, Blood `0.0.25`, release binary `4,639,192` bytes. Harness: `bench/compare_viewers.py --wave 9`. Wall time is process wall clock; CPU comes from `os.wait4`; peak RSS method `wait4+vmhwm`. Stdout was discarded. Median of 5 runs.

Large inputs were generated by that harness with ffmpeg and are not checked into `fixtures/`:

| File | Size |
| --- | --- |
| `large.mkv` | 400,952 bytes, 30 s 320x240 H.264 + AAC |
| `large.webm` | 808,456 bytes, 30 s 320x240 VP9 + Opus |
| `large.mka` | 269,526 bytes, 30 s mono AAC |
| `large.weba` | 309,364 bytes, 30 s mono Opus |

| Command | Wall ms | CPU ms | Peak RSS MiB |
| --- | --- | --- | --- |
| `drishti large.mkv --no-preview` | 2.59 | 2.48 | 6.35 |
| `drishti large.mkv` | 197.09 | 298.67 | 64.05 |
| `ffprobe large.mkv` | 74.59 | 73.78 | 54.41 |
| `mediainfo large.mkv` | 24.46 | 24.15 | 15.59 |
| `exiftool large.mkv` | 110.75 | 110.41 | 17.76 |
| `mkvinfo large.mkv` | 40.49 | 40.00 | 15.42 |
| `mkvmerge -J large.mkv` | 43.46 | 43.12 | 18.79 |
| `drishti large.webm --no-preview` | 2.73 | 2.62 | 6.25 |
| `drishti large.webm` | 296.00 | 398.33 | 57.63 |
| `ffprobe large.webm` | 70.60 | 69.86 | 52.43 |
| `mediainfo large.webm` | 29.38 | 29.01 | 15.86 |
| `exiftool large.webm` | 109.63 | 109.32 | 17.80 |
| `mkvinfo large.webm` | 40.35 | 40.01 | 15.40 |
| `mkvmerge -J large.webm` | 43.10 | 42.77 | 18.90 |
| `drishti large.mka --no-preview` | 2.61 | 2.46 | 6.22 |
| `drishti large.mka` | 86.80 | 90.37 | 49.36 |
| `ffprobe large.mka` | 69.13 | 68.42 | 51.80 |
| `mediainfo large.mka` | 18.81 | 18.47 | 14.83 |
| `exiftool large.mka` | 107.55 | 107.14 | 17.78 |
| `mkvinfo large.mka` | 40.07 | 39.73 | 15.25 |
| `mkvmerge -J large.mka` | 42.82 | 42.47 | 18.72 |
| `drishti large.weba --no-preview` | 2.59 | 2.49 | 6.36 |
| `drishti large.weba` | 105.88 | 111.19 | 52.56 |
| `ffprobe large.weba` | 67.96 | 67.33 | 50.82 |
| `mediainfo large.weba` | 20.68 | 20.35 | 15.38 |
| `exiftool large.weba` | 107.06 | 106.68 | 17.79 |
| `mkvinfo large.weba` | 40.25 | 39.85 | 15.35 |
| `mkvmerge -J large.weba` | 43.12 | 42.74 | 18.77 |

Metadata views stay near 6.4 MiB because Drishti seeks EBML headers, SeekHead entries, and track metadata and never loads Cluster payloads. Default MKV/WebM video views spawn ffmpeg once for six 48x27 RGB thumbnails; default MKA/WEBA views spawn ffmpeg for a 6-second mono PCM preview. Peak RSS then includes that decoder.

## Wave 10 tar, gzip, and zstd

Measured on this Linux x86-64 VM on 2026-12-30 after Wave 10 landed. Host kernel `6.12.120+`, Blood `0.0.25`, release binary `4,884,952` bytes. Harness: `bench/compare_viewers.py --wave 10`. Wall time is process wall clock; CPU comes from `os.wait4`; peak RSS method `wait4+vmhwm`. Stdout was discarded. Median of 5 runs. Missing metrics print `n/a`.

Large inputs were generated by that harness and are not checked into `fixtures/`:

| File | Size |
| --- | --- |
| `large.tar` | 6,154,240 bytes, 4,000 members |
| `large.tar.gz` | 39,539 bytes |
| `large.tar.zst` | 14,089 bytes |
| `large.log.gz` | 27,450 bytes |
| `large.log.zst` | 925 bytes |

| Command | Wall ms | CPU ms | Peak RSS MiB |
| --- | --- | --- | --- |
| `drishti large.tar` | 13.05 | 12.93 | 6.80 |
| `drishti large.tar --all` | 220.28 | 220.16 | 8.18 |
| `tar -tvf large.tar` | 11.00 | 10.82 | 2.79 |
| `bsdtar -tvf large.tar` | 11.73 | 11.57 | 6.86 |
| `7z l large.tar` | 18.40 | 18.09 | 7.73 |
| `python -m tarfile -l large.tar` | 101.62 | 101.46 | 14.56 |
| `drishti large.tar.gz` | 2.75 | 2.69 | 7.20 |
| `drishti large.tar.gz --all` | 17.15 | 17.07 | 8.35 |
| `tar -tvf large.tar.gz` | 22.01 | 33.26 | 28.54 |
| `bsdtar -tvf large.tar.gz` | 12.56 | 12.37 | 6.96 |
| `7z l large.tar.gz` | 2.56 | 2.44 | 5.79 |
| `python -m tarfile -l large.tar.gz` | 113.29 | 113.09 | 14.64 |
| `gzip -l large.tar.gz` | 17.94 | 17.77 | 2.03 |
| `drishti large.tar.zst` | 3.19 | 3.13 | 7.59 |
| `drishti large.tar.zst --all` | 18.95 | 18.81 | 10.56 |
| `tar -tvf large.tar.zst` | 13.34 | 19.78 | 28.54 |
| `bsdtar -tvf large.tar.zst` | 12.54 | 12.41 | 9.11 |
| `7z l large.tar.zst` | failed | failed | failed |
| `zstd -l large.tar.zst` | 0.84 | 0.70 | 2.26 |
| `drishti large.log.gz` | 2.01 | 1.95 | 7.05 |
| `drishti large.log.gz --all` | 2.91 | 2.84 | 7.56 |
| `gzip -l large.log.gz` | 29.10 | 28.94 | 1.88 |
| `zcat large.log.gz \| head` | 191.94 | 236.55 | 28.54 |
| `drishti large.log.zst` | 1.99 | 1.92 | 6.90 |
| `drishti large.log.zst --all` | 2.99 | 2.91 | 7.63 |
| `zstd -l large.log.zst` | 0.80 | 0.69 | 2.38 |
| `zstdcat large.log.zst \| head` | 192.43 | 237.33 | 28.54 |

Default archive views stay near 7 MiB because Drishti streams tar headers and inflates gzip/zstd only until the entry cap or decompressed-bytes budget. `--all` still skips member payloads. `7z l large.tar.zst` failed on this VM and is reported as failed rather than a zero. Pipeline `| head` jobs include shell startup, which is why those wall times are higher than a single native lister.

## Wave 11 7z, RAR, xz, and bzip2

Measured on this Linux x86-64 VM on 2026-12-30 after Wave 11 landed. Host kernel `6.12.120+`, Blood `0.0.25`. Harness: `bench/compare_viewers.py --wave 11`. Wall time is process wall clock; CPU comes from `os.wait4`; peak RSS method `wait4+vmhwm`. Stdout was discarded. Median of 5 runs.

Large inputs were generated by that harness and are not checked into `fixtures/`:

| File | Size |
| --- | --- |
| `large.7z` | 689 bytes, 400 members |
| `large.rar` | 39,667 bytes |
| `large.tar.xz` | 9,928 bytes |
| `large.tar.bz2` | 9,600 bytes |
| `large.log.xz` | 1,548 bytes |
| `large.log.bz2` | 2,296 bytes |

| Command | Wall ms | CPU ms | Peak RSS MiB |
| --- | --- | --- | --- |
| `drishti large.7z` | 2.72 | 2.61 | 6.98 |
| `drishti large.7z --all` | 2.62 | 2.56 | 7.21 |
| `7z l large.7z` | 3.42 | 3.27 | 6.30 |
| `drishti large.rar` | 1.95 | 1.88 | 6.54 |
| `drishti large.rar --all` | 2.14 | 2.08 | 6.61 |
| `unrar l large.rar` | 3.06 | 2.72 | 6.42 |
| `bsdtar -tvf large.rar` | 3.16 | 3.02 | 6.90 |
| `drishti large.tar.xz` | 16.84 | 16.70 | 8.96 |
| `drishti large.tar.xz --all` | 313.99 | 313.86 | 21.01 |
| `tar -tvf large.tar.xz` | 12.25 | 19.73 | 19.61 |
| `bsdtar -tvf large.tar.xz` | 14.54 | 14.39 | 12.37 |
| `python -m tarfile -l large.tar.xz` | 104.04 | 103.96 | 20.58 |
| `xz -l large.tar.xz` | 0.86 | 0.72 | 2.48 |
| `drishti large.tar.bz2` | 90.37 | 90.27 | 15.47 |
| `drishti large.tar.bz2 --all` | 401.81 | 401.68 | 24.27 |
| `tar -tvf large.tar.bz2` | 56.60 | 70.02 | 19.61 |
| `bsdtar -tvf large.tar.bz2` | 60.38 | 60.21 | 9.87 |
| `python -m tarfile -l large.tar.bz2` | 157.67 | 157.57 | 18.06 |
| `drishti large.log.xz` | 40.06 | 39.97 | 24.59 |
| `drishti large.log.xz --all` | 46.04 | 45.96 | 24.72 |
| `xz -l large.log.xz` | 0.89 | 0.77 | 2.50 |
| `xz -dc large.log.xz \| head` | 178.86 | 221.63 | 19.61 |
| `drishti large.log.bz2` | 169.30 | 169.22 | 27.45 |
| `drishti large.log.bz2 --all` | 195.56 | 195.44 | 33.61 |
| `bzcat large.log.bz2 \| head` | 187.71 | 230.21 | 19.61 |

7z and RAR listing stay near 7 MiB because those viewers read headers and verify packed-stream CRCs without keeping member payloads. Default xz and bzip2 tar listings stop once the 200-entry preview cap is met, so `large.tar.xz` is 16.84 ms against 12.25 ms for `tar -tvf`, and `large.tar.bz2` is 90.37 ms against 56.60 ms. `--all` still decodes the whole stream and then lists every tar member.

## Wave 12 SVG, BMP, TIFF, ICO, WebP, AVIF, and HEIC

Measured on this Linux x86-64 VM on 2026-12-30 after Wave 12 landed. Host kernel `6.12.120+`, Blood `0.0.25`. Harness: `bench/compare_viewers.py --wave 12`. Wall time is process wall clock; CPU comes from `os.wait4`; peak RSS method `wait4+vmhwm`. Stdout was discarded. Median of 5 runs. Missing metrics print `failed`.

Large inputs were generated by that harness with Pillow and heif-enc and are not checked into `fixtures/`:

| File | Size |
| --- | --- |
| `large.svg` | 38,456 bytes, 800x600, 802 elements |
| `large.bmp` | 1,440,054 bytes, 800x600 24-bit |
| `large.tif` | 1,414,764 bytes, 800x600 LZW |
| `large.ico` | 5,645 bytes, 16/32/256 px |
| `large.webp` | 14,442 bytes, 800x600 VP8 |
| `large.avif` | 9,525 bytes, 800x600 |
| `large.heic` | 17,248 bytes, 800x600 |

| Command | Wall ms | CPU ms | Peak RSS MiB |
| --- | --- | --- | --- |
| `drishti large.svg --no-preview` | 1.97 | 1.88 | 6.57 |
| `drishti large.svg` | 2.64 | 2.57 | 7.11 |
| `identify large.svg` | 6.94 | 6.80 | 33.04 |
| `exiftool large.svg` | 85.98 | 85.83 | 19.79 |
| `ffprobe large.svg` | 101.82 | 102.56 | 61.22 |
| `python PIL large.svg` | failed | failed | failed |
| `drishti large.bmp --no-preview` | 2.42 | 2.35 | 7.75 |
| `drishti large.bmp` | 7.48 | 7.37 | 11.41 |
| `identify large.bmp` | 5.21 | 5.11 | 12.80 |
| `exiftool large.bmp` | 67.32 | 67.15 | 17.43 |
| `ffprobe large.bmp` | 39.28 | 38.96 | 50.37 |
| `python PIL large.bmp` | 52.63 | 52.53 | 21.32 |
| `drishti large.tif --no-preview` | 2.42 | 2.33 | 7.75 |
| `drishti large.tif` | 2.20 | 2.14 | 7.74 |
| `identify large.tif` | 4.54 | 4.40 | 11.41 |
| `exiftool large.tif` | 65.96 | 65.68 | 17.47 |
| `ffprobe large.tif` | 39.54 | 39.28 | 50.53 |
| `python PIL large.tif` | 75.45 | 75.37 | 25.03 |
| `drishti large.ico --no-preview` | 1.68 | 1.62 | 6.29 |
| `drishti large.ico` | 1.98 | 1.91 | 7.35 |
| `identify large.ico` | 4.48 | 4.36 | 11.51 |
| `exiftool large.ico` | 67.83 | 67.69 | 17.46 |
| `ffprobe large.ico` | 38.08 | 37.81 | 50.76 |
| `python PIL large.ico` | 72.70 | 72.59 | 21.82 |
| `drishti large.webp --no-preview` | 1.59 | 1.51 | 6.49 |
| `drishti large.webp` | 5.41 | 5.34 | 10.75 |
| `identify large.webp` | 4.07 | 3.96 | 10.89 |
| `exiftool large.webp` | 71.07 | 70.82 | 17.90 |
| `ffprobe large.webp` | 40.65 | 40.36 | 51.64 |
| `python PIL large.webp` | 77.49 | 77.41 | 29.39 |
| `drishti large.avif --no-preview` | 1.58 | 1.51 | 6.49 |
| `drishti large.avif` | 97.88 | 100.15 | 58.85 |
| `identify large.avif` | 7.12 | 6.98 | 12.36 |
| `exiftool large.avif` | 84.91 | 84.53 | 21.23 |
| `ffprobe large.avif` | 38.60 | 38.27 | 51.58 |
| `python PIL large.avif` | failed | failed | failed |
| `drishti large.heic --no-preview` | 1.51 | 1.43 | 6.63 |
| `drishti large.heic` | 197.65 | 197.31 | 49.82 |
| `identify large.heic` | 7.17 | 7.05 | 12.41 |
| `exiftool large.heic` | 83.70 | 83.52 | 21.23 |
| `ffprobe large.heic` | failed | failed | failed |
| `python PIL large.heic` | failed | failed | failed |

Metadata views stay near 6.3–7.8 MiB because Drishti reads headers, IFDs, and BMFF boxes without keeping a full decoded raster unless preview is on. BMP/WebP previews decode in Blood. AVIF and HEIC default views spawn ffmpeg or heif-convert once for a thumbnail, which is why those preview runs use more RAM. Pillow cannot open SVG, AVIF, or HEIC on this VM; `ffprobe` cannot open the HEIC fixture.

## Wave 13 fonts, ELF, ICS, EML, MBOX, AVI, AAC, and hex

Measured on this Linux x86-64 VM on 2026-12-30 after Wave 13 landed. Host kernel `6.12.120+`, Blood `0.0.25`, release binary `5,442,008` bytes. Harness: `bench/compare_viewers.py --wave 13`. Wall time is process wall clock; CPU comes from `os.wait4`; peak RSS method `wait4+vmhwm`. Stdout was discarded. Median of 5 runs. `otfinfo` was not installed on this VM.

Large inputs were generated by that harness and are not checked into `fixtures/`:

| File | Size |
| --- | --- |
| `large.ttf` | 759,720 bytes, DejaVu Sans |
| `large.elf` | 142,312 bytes, `/bin/ls` |
| `large.ics` | 65,455 bytes, 400 events |
| `large.eml` | 7,596 bytes |
| `large.mbox` | 29,580 bytes, 200 messages |
| `large.avi` | 262,146 bytes, 320x240, 2 s |
| `large.aac` | 27,219 bytes, 3 s |
| `large.bin` | 102,400 bytes |
| `large_zstd.arrow` | 289,442 bytes, 50,000 rows |

| Command | Wall ms | CPU ms | Peak RSS MiB |
| --- | --- | --- | --- |
| `drishti large.ttf --no-preview` | 6.30 | 2.32 | 7.21 |
| `drishti large.ttf` | 2.60 | 2.50 | 7.88 |
| `fc-scan large.ttf` | 5.41 | 5.19 | 5.19 |
| `drishti large.elf --no-preview` | 1.65 | 1.58 | 6.49 |
| `drishti large.elf` | 1.65 | 1.56 | 6.46 |
| `readelf -h -l -d large.elf` | 0.89 | 0.79 | 2.95 |
| `drishti large.ics --no-preview` | 2.43 | 2.34 | 6.74 |
| `drishti large.ics` | 2.42 | 2.35 | 6.85 |
| `python icalendar large.ics` | 127.84 | 127.64 | 20.49 |
| `drishti large.eml --no-preview` | 1.85 | 1.77 | 6.43 |
| `drishti large.eml` | 1.70 | 1.64 | 6.44 |
| `python email large.eml` | 30.95 | 30.86 | 12.91 |
| `drishti large.mbox --no-preview` | 2.50 | 2.44 | 6.38 |
| `drishti large.mbox` | 2.46 | 2.39 | 6.50 |
| `python mailbox large.mbox` | 33.32 | 33.24 | 13.34 |
| `drishti large.avi --no-preview` | 1.93 | 1.88 | 6.73 |
| `drishti large.avi` | 53.71 | 57.17 | 81.48 |
| `ffprobe large.avi` | 42.62 | 42.27 | 51.83 |
| `drishti large.aac --no-preview` | 1.87 | 1.82 | 6.23 |
| `drishti large.aac` | 54.63 | 56.73 | 81.48 |
| `ffprobe large.aac` | 44.84 | 44.40 | 51.77 |
| `drishti large.bin --no-preview` | 1.89 | 1.84 | 6.44 |
| `drishti large.bin` | 1.78 | 1.69 | 6.44 |
| `hexdump -C -n 256 large.bin` | 0.80 | 0.70 | 2.38 |
| `drishti large.arrow --no-preview` | 4.18 | 4.04 | 8.58 |
| `drishti large.arrow` | 4.29 | 4.22 | 8.45 |

Metadata views stay near 6.2–8.6 MiB because Drishti reads font tables, ELF headers, calendar and mail text, AVI/AAC headers, and a bounded hex window. Default AVI and AAC views spawn ffmpeg once for a storyboard or waveform, which is why those preview runs use more RAM. ZSTD Arrow bodies decode in Blood and preview rows.
