# Metashape'in yerini bulur ve kaydeder (Windows). Windows'ta henüz denenmedi.
#   setup.ps1                  bulunan yolları listeler, tek ise kaydeder
#   setup.ps1 -Set "<yol>"     kullanıcının verdiği metashape.exe yolunu kaydeder
#   setup.ps1 -Claude          skill'i ayrıca %USERPROFILE%\.claude\skills altına kurar
param([string]$Set = "", [switch]$Claude, [switch]$SkipRtklib)
$ErrorActionPreference = "Stop"
$base = Join-Path $env:USERPROFILE ".metashape-drone-survey"
$skill = Split-Path -Parent $PSScriptRoot
New-Item -ItemType Directory -Force -Path $base | Out-Null

function Test-RtklibCli([string]$Path) {
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = $Path
    $psi.Arguments = '-?'
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    $proc = [System.Diagnostics.Process]::Start($psi)
    try {
        $stdout = $proc.StandardOutput.ReadToEndAsync()
        $stderr = $proc.StandardError.ReadToEndAsync()
        if (-not $proc.WaitForExit(15000)) {
            $proc.Kill()
            throw "[KUR] STOP RTKLIB zaman aşımı"
        }
        if ($proc.ExitCode -ne 0 -or ($stdout.Result + $stderr.Result) -notmatch 'usage:\s*rnx2rtkp') {
            throw "[KUR] STOP RTKLIB doğrulanamadı: $Path"
        }
    } finally { $proc.Dispose() }
}

function Install-RtklibCli {
    $folder = Join-Path $base 'bin'
    $target = Join-Path $folder 'rnx2rtkp.exe'
    $existing = $env:MSD_RNX2RTKP
    if (-not $existing -and (Test-Path -LiteralPath $target -PathType Leaf)) { $existing = $target }
    if (-not $existing) {
        $app = Get-Command rnx2rtkp.exe -CommandType Application -ErrorAction SilentlyContinue
        if ($app) { $existing = $app.Source }
    }
    if ($existing) {
        Test-RtklibCli $existing
        Write-Output "[KUR] RTKLIB hazır: $existing"
        return
    }
    $revision = 'a28fe19b627956c7bc7f447472b752b74e9d2cbe'
    $sha = '759741a5593c918f91d53612b6d0137d6d497dbccdda81a55c2c032d3e260d47'
    $url = "https://raw.githubusercontent.com/tomojitakasu/RTKLIB_bin/$revision/bin/rnx2rtkp.exe"
    New-Item -ItemType Directory -Force -Path $folder | Out-Null
    $temp = Join-Path $folder ([guid]::NewGuid().ToString() + '.exe')
    try {
        Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $temp -TimeoutSec 120
        if ((Get-FileHash -LiteralPath $temp -Algorithm SHA256).Hash -ne $sha) {
            throw "[KUR] STOP RTKLIB SHA-256 uyuşmadı."
        }
        Test-RtklibCli $temp
        [System.IO.File]::Move($temp, $target)
        Write-Output "[KUR] RTKLIB 2.4.2 kuruldu: $target"
    } finally {
        if (Test-Path -LiteralPath $temp) { Remove-Item -LiteralPath $temp }
    }
}

if (-not $SkipRtklib) { Install-RtklibCli }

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
