# Kullanım: msdrone.ps1 <komut> <config.json> [seçenek]   (Windows; henüz denenmedi)
param([Parameter(Mandatory)][string]$Command, [Parameter(Mandatory)][string]$Config,
      [Parameter(ValueFromRemainingArguments)][string[]]$Rest)
$conf = Join-Path $env:USERPROFILE ".metashape-drone-survey\metashape_path"
$exe = $env:METASHAPE_BIN
if (-not $exe -and (Test-Path $conf)) { $exe = (Get-Content $conf -Encoding UTF8 -TotalCount 1).Trim() }
if (-not $exe -or -not (Test-Path $exe)) { Write-Output "[MSD] STOP Metashape yolu yok; önce setup.ps1 çalıştırın."; exit 1 }
$config = (Resolve-Path $Config).Path
$logdir = Join-Path (Split-Path -Parent $config) "logs"
New-Item -ItemType Directory -Force -Path $logdir | Out-Null
$log = Join-Path $logdir ((Get-Date -Format "yyyyMMdd-HHmmss") + "-$Command.log")
$argList = @("-r", (Join-Path $PSScriptRoot "msdrone.py"), $Command, $config) + $Rest | Where-Object { $_ } | ForEach-Object { "`"$_`"" }
Start-Process -FilePath $exe -ArgumentList $argList -Wait -RedirectStandardOutput $log -RedirectStandardError "$log.err"
Get-Content $log -Encoding UTF8 | Where-Object { $_ -match "^\[MSD\]" }
Write-Output "log: $log"
if (-not (Select-String -Path $log -Pattern "^\[MSD\] OK" -Quiet)) { exit 1 }
