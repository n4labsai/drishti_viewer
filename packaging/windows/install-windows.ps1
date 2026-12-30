# Register Drishti as a Windows Explorer "Open With" handler.
param(
    [string]$Prefix = "$env:LOCALAPPDATA\Drishti"
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Bin = if ($env:DRISHTI_BIN) { $env:DRISHTI_BIN } else { Join-Path $Root "drishti.exe" }

if (-not (Test-Path $Bin)) {
    Write-Error "Build the viewer first: blood build -o .\drishti.exe"
}

New-Item -ItemType Directory -Force -Path $Prefix | Out-Null
Copy-Item $Bin (Join-Path $Prefix "drishti.exe") -Force

$exe = (Join-Path $Prefix "drishti.exe").Replace("\", "\\")
$prog = "HKCU:\Software\Classes\Drishti.File"
New-Item -Path $prog -Force | Out-Null
Set-ItemProperty -Path $prog -Name "(default)" -Value "Drishti File"
New-Item -Path "$prog\shell\open\command" -Force | Out-Null
Set-ItemProperty -Path "$prog\shell\open\command" -Name "(default)" -Value "`"$exe`" --gui `"%1`""

$exts = @(
    ".txt", ".md", ".csv", ".tsv", ".json", ".yaml", ".yml", ".toml", ".xml", ".ini", ".cfg", ".conf",
    ".sqlite", ".sqlite3", ".db", ".parquet", ".arrow", ".arrows", ".feather", ".avro",
    ".pdf", ".rtf", ".epub", ".xlsx", ".docx", ".pptx", ".odt", ".ods", ".odp",
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".bmp", ".tif", ".tiff", ".ico", ".cur", ".avif", ".heic", ".heif",
    ".wav", ".mp3", ".flac", ".ogg", ".oga", ".opus", ".m4a", ".m4b", ".aac",
    ".mp4", ".m4v", ".mov", ".mkv", ".mka", ".mk3d", ".webm", ".weba", ".avi",
    ".zip", ".tar", ".gz", ".tgz", ".zst", ".tzst", ".7z", ".rar", ".xz", ".txz", ".bz2", ".tbz2",
    ".ttf", ".otf", ".ttc", ".woff", ".woff2", ".ics", ".eml", ".mbox"
)
foreach ($ext in $exts) {
    $key = "HKCU:\Software\Classes\$ext\OpenWithProgids"
    New-Item -Path $key -Force | Out-Null
    New-ItemProperty -Path $key -Name "Drishti.File" -Value "" -PropertyType String -Force | Out-Null
}

Write-Host "Installed $Prefix\drishti.exe"
Write-Host "Explorer can now offer Open With Drishti for supported files."
