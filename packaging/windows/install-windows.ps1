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

$exts = @(".txt", ".md", ".csv", ".tsv", ".json", ".pdf", ".rtf", ".zip", ".epub", ".xlsx", ".docx", ".pptx", ".odt", ".ods", ".odp", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".wav", ".mp3", ".flac", ".ogg", ".opus", ".m4a", ".m4b", ".mp4", ".m4v", ".mov", ".mkv", ".mka", ".mk3d", ".webm", ".weba", ".tar", ".gz", ".tgz", ".zst", ".tzst")
foreach ($ext in $exts) {
    $key = "HKCU:\Software\Classes\$ext\OpenWithProgids"
    New-Item -Path $key -Force | Out-Null
    New-ItemProperty -Path $key -Name "Drishti.File" -Value "" -PropertyType String -Force | Out-Null
}

Write-Host "Installed $Prefix\drishti.exe"
Write-Host "Explorer can now offer Open With Drishti for supported files."
