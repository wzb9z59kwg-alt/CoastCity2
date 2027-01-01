# Wurst City: Start und automatische Updates (Windows x64, PowerShell 5.1/7).
$ErrorActionPreference = 'Stop'
$wcRepo = 'wzb9z59kwg-alt/CoastCity2'
$wcAsset = 'Wurst-City-Offline-Windows-x64.exe'

function Select-WurstRelease($releases) {
    $releases | Where-Object {
        !$_.draft -and $_.published_at -and
        $_.tag_name -cmatch '^wurst-city-offline-[0-9a-f]{40}$' -and
        @($_.assets | Where-Object { $_.name -ceq $wcAsset -and $_.state -eq 'uploaded' }).Count -eq 1 -and
        @($_.assets | Where-Object { $_.name -ceq "$wcAsset.sha256" -and $_.state -eq 'uploaded' }).Count -eq 1
    } | Sort-Object published_at -Descending | Select-Object -First 1
}

function Get-WurstRelease {
    $headers = @{ 'User-Agent' = 'WurstCity-Offline-Updater'; 'Accept' = 'application/vnd.github+json' }
    for ($page = 1; $page -le 5; $page++) {
        $response = Invoke-RestMethod -Uri "https://api.github.com/repos/$wcRepo/releases?per_page=100&page=$page" `
            -Headers $headers -TimeoutSec 8
        $rows = @($response)
        $release = Select-WurstRelease $rows
        if ($release) { return $release }
        if ($rows.Count -lt 100) { break }
    }
}

function Get-WurstApp {
    $path = Join-Path $env:LOCALAPPDATA 'Programs\Wurst City Offline\Wurst City Offline.exe'
    if (Test-Path -LiteralPath $path -PathType Leaf) { return Get-Item -LiteralPath $path }
    $programs = Join-Path $env:LOCALAPPDATA 'Programs'
    if (Test-Path -LiteralPath $programs) {
        Get-ChildItem -LiteralPath $programs -Recurse -File -Filter 'Wurst City Offline.exe' -ErrorAction SilentlyContinue |
            Select-Object -First 1
    }
}

function Test-WurstHash($path, $expected) {
    (Test-Path -LiteralPath $path -PathType Leaf) -and
        ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ieq $expected)
}

function Read-WurstChecksum($path, $digest) {
    $line = (Get-Content -LiteralPath $path -Raw).Trim()
    if ($line -notmatch '^([0-9a-fA-F]{64})[ \t]+\*?Wurst-City-Offline-Windows-x64\.exe$') {
        throw 'Ungueltige SHA-256-Pruefsumme.'
    }
    $hash = $Matches[1].ToLowerInvariant()
    if ($digest -and $digest -ine "sha256:$hash") {
        throw 'GitHub-Pruefsumme und Release-Pruefsumme stimmen nicht ueberein.'
    }
    return $hash
}

function Start-WurstCity {
    if ($env:OS -ne 'Windows_NT' -or ![Environment]::Is64BitOperatingSystem) {
        throw 'Wurst City benoetigt Windows x64.'
    }
    $root = Join-Path $env:LOCALAPPDATA 'WurstCity-Offline'
    $installer = Join-Path $root 'WurstCity-Setup.exe'
    $marker = Join-Path $root 'installed-version.txt'
    New-Item -ItemType Directory -Force $root | Out-Null
    $app = Get-WurstApp

    # Nicht aktualisieren, solange das Spiel laeuft (Spielstaende bleiben erhalten).
    if ($app -and (Get-Process -Name 'Wurst City Offline' -ErrorAction SilentlyContinue)) {
        Write-Host 'Wurst City laeuft bereits.' -ForegroundColor Cyan
        return
    }

    try {
        $release = Get-WurstRelease
        if (!$release) { throw 'Kein vollstaendiger Windows-Release gefunden.' }
        $version = $release.tag_name.Substring('wurst-city-offline-'.Length)
        $installed = if (Test-Path -LiteralPath $marker) { (Get-Content -LiteralPath $marker -Raw).Trim() } else { '' }

        if (!$app -or $installed -ne $version) {
            Write-Host "WURST CITY: Update $($version.Substring(0,7))" -ForegroundColor Cyan
            $base = "https://github.com/$wcRepo/releases/download/$($release.tag_name)"
            $asset = $release.assets | Where-Object { $_.name -ceq $wcAsset } | Select-Object -First 1
            $checksum = Join-Path $root 'download.sha256'
            Invoke-WebRequest -UseBasicParsing -Uri "$base/$wcAsset.sha256" -OutFile $checksum -TimeoutSec 15
            $expected = Read-WurstChecksum $checksum $asset.digest

            if (!(Test-WurstHash $installer $expected)) {
                $part = "$installer.part"
                Invoke-WebRequest -UseBasicParsing -Uri "$base/$wcAsset" -OutFile $part -TimeoutSec 1800
                if (!(Test-WurstHash $part $expected)) {
                    Remove-Item -LiteralPath $part -Force
                    throw 'Download beschaedigt. Update abgebrochen.'
                }
                Move-Item -LiteralPath $part -Destination $installer -Force
            }

            Write-Host 'INSTALLATION LAEUFT...' -ForegroundColor Yellow
            $process = Start-Process -FilePath $installer -ArgumentList '/S' -Wait -PassThru
            if ($process.ExitCode -ne 0) { throw "Installer-Fehler: $($process.ExitCode)" }
            $app = Get-WurstApp
            if (!$app) { throw 'Installiertes Spiel nicht gefunden.' }
            Set-Content -LiteralPath $marker -Value $version -Encoding ascii
        }
    } catch {
        $app = Get-WurstApp
        if (!$app) { throw "Erste Installation benoetigt Internet und einen gueltigen Release: $($_.Exception.Message)" }
        Write-Warning "Update nicht verfuegbar. Vorhandene Version wird gestartet. $($_.Exception.Message)"
    }
    Write-Host 'WURST CITY STARTET...' -ForegroundColor Green
    Start-Process -FilePath $app.FullName
}

# Beim Dot-Sourcing nur die Funktionen laden (fuer die automatischen Tests).
if ($MyInvocation.InvocationName -ne '.') { Start-WurstCity }
