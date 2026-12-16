# Metashape'in yerini bulur ve kaydeder (Windows). Windows'ta henüz denenmedi.
#   setup.ps1                  bulunan yolları listeler, tek ise kaydeder
#   setup.ps1 -Set "<yol>"     kullanıcının verdiği metashape.exe yolunu kaydeder
#   setup.ps1 -Claude          skill'i ayrıca %USERPROFILE%\.claude\skills altına kurar
param([string]$Set = "", [switch]$Claude)
$ErrorActionPreference = "Stop"
$base = Join-Path $env:USERPROFILE ".metashape-drone-survey"
$skill = Split-Path -Parent $PSScriptRoot
New-Item -ItemType Directory -Force -Path $base | Out-Null

if ($Claude) {
    $dest = Join-Path $env:USERPROFILE ".claude\skills\metashape-drone-survey"
    if ($skill -ne $dest) {
        New-Item -ItemType Directory -Force -Path (Split-Path -Parent $dest) | Out-Null
        if (Test-Path $dest) {
            $old = Join-Path $base ("eski-skill-" + (Get-Date -Format "yyyyMMdd-HHmmss"))
            Move-Item $dest $old; Write-Output "[KUR] eski sürüm taşındı: $old"
        }
        Copy-Item -Recurse $skill $dest; Write-Output "[KUR] skill kuruldu: $dest"
    }
}

if ($Set) {
    $found = @($Set)
} else {
    $candidates = @()
    foreach ($root in @($env:ProgramFiles, ${env:ProgramFiles(x86)}, "D:\Program Files")) {
        if ($root) { $candidates += Join-Path $root "Agisoft\Metashape Pro\metashape.exe" }
    }
    $found = @($candidates | Where-Object { Test-Path $_ } | Select-Object -Unique)
}
if ($found.Count -eq 0) { Write-Output "[KUR] STOP Metashape bulunamadı. Kullanıcıdan yolunu alıp: setup.ps1 -Set `"<yol>`""; exit 2 }
if ($found.Count -gt 1) { Write-Output "[KUR] STOP birden çok kurulum var; kullanıcıya seçtirin:"; $found; exit 2 }
if (-not (Test-Path $found[0] -PathType Leaf)) { Write-Output "[KUR] STOP dosya yok: $($found[0])"; exit 2 }
Set-Content -Path (Join-Path $base "metashape_path") -Value $found[0] -Encoding UTF8
Write-Output "[KUR] OK işletim sistemi: Windows | Metashape: $($found[0])"
Write-Output "[KUR] sürüm: $((Get-Item $found[0]).VersionInfo.ProductVersion) (scriptler 2.1.3 ile denendi)"
