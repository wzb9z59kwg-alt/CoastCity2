$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/../offline/start-wurst-city.ps1"
function Assert-Wurst($condition, $message) {
    if (!$condition) { throw $message }
}
function Fake-Release($version, $published, $draft = $false, $complete = $true) {
    $assets = @([pscustomobject]@{name=$wcAsset;state='uploaded'})
    if ($complete) { $assets += [pscustomobject]@{name="$wcAsset.sha256";state='uploaded'} }
    [pscustomobject]@{tag_name="wurst-city-offline-$version";published_at=$published;draft=$draft;prerelease=$true;assets=$assets}
}
$old = Fake-Release ('a'*40) '2026-01-01T10:00:00Z'
$new = Fake-Release ('b'*40) '2026-02-01T10:00:00Z'
$draft = Fake-Release ('c'*40) '2026-03-01T10:00:00Z' $true
$partial = Fake-Release ('d'*40) '2026-04-01T10:00:00Z' $false $false
$other = Fake-Release ('e'*40) '2026-05-01T10:00:00Z'
$other.tag_name = 'unrelated-desktop-release'
$selected = Select-WurstRelease @($partial,$old,$other,$new,$draft)
Assert-Wurst ($selected.tag_name -eq $new.tag_name) 'Wrong or incomplete release selected'
$temp = Join-Path ([IO.Path]::GetTempPath()) ([Guid]::NewGuid().ToString())
New-Item -ItemType Directory $temp | Out-Null
try {
    $file = Join-Path $temp 'game.exe'
    $checksum = Join-Path $temp 'game.sha256'
    Set-Content $file 'test fixture'
    $hash = (Get-FileHash $file -Algorithm SHA256).Hash.ToLowerInvariant()
    Set-Content $checksum "$hash  $wcAsset"
    Assert-Wurst ((Read-WurstChecksum $checksum "sha256:$hash") -eq $hash) 'Valid checksum not accepted'
    Assert-Wurst (Test-WurstHash $file $hash) 'Valid file not accepted'
    Assert-Wurst (!(Test-WurstHash $file ('f'*64))) 'Wrong file hash accepted'
    $rejected = $false
    try { Read-WurstChecksum $checksum "sha256:$('f'*64)" | Out-Null } catch { $rejected = $true }
    Assert-Wurst $rejected 'Conflicting GitHub digest accepted'
    # Exercise the actual launcher control flow using local test doubles.
    $originalLocal = $env:LOCALAPPDATA
    $env:LOCALAPPDATA = $temp
    $script:launches = 0
    $script:installations = 0
    $script:appPresent = $true
    function Get-WurstApp {
        if ($script:appPresent) { [pscustomobject]@{FullName='test-game.exe'} }
    }
    function Get-Process { param($Name,$ErrorAction) }
    function Start-Process {
        param($FilePath,$ArgumentList,[switch]$Wait,[switch]$PassThru)
        if ($FilePath -eq 'test-game.exe') { $script:launches++; return }
        if ($FilePath -ne (Join-Path $temp 'WurstCity-Offline/WurstCity-Setup.exe')) { throw 'Unexpected executable' }
        $script:installations++
        [pscustomobject]@{ExitCode=0}
    }
    function Invoke-WebRequest { throw 'Unexpected download' }
    function Get-WurstRelease { throw 'Simulated offline connection' }
    Start-WurstCity
    Assert-Wurst ($script:launches -eq 1) 'Offline installed game did not start'
    $script:appPresent = $false
    $rejected = $false
    try { Start-WurstCity } catch { $rejected = $true }
    Assert-Wurst $rejected 'Offline first installation unexpectedly succeeded'
    $script:appPresent = $true
    function Get-WurstRelease { $new }
    Set-Content (Join-Path $temp 'WurstCity-Offline/installed-version.txt') ('b'*40)
    Start-WurstCity
    Assert-Wurst ($script:launches -eq 2) 'Same installed version did not start'
    # A complete newer release is verified before installation.
    $next = Fake-Release ('f'*40) '2026-06-01T10:00:00Z'
    function Get-WurstRelease { $next }
    $script:fixtureChecksum = $checksum
    $script:fixtureExe = $file
    function Invoke-WebRequest {
        param([switch]$UseBasicParsing,$Uri,$OutFile,$TimeoutSec)
        if ($Uri.EndsWith('.sha256')) { Copy-Item $script:fixtureChecksum $OutFile -Force }
        else { Copy-Item $script:fixtureExe $OutFile -Force }
    }
    Start-WurstCity
    Assert-Wurst ($script:installations -eq 1 -and $script:launches -eq 3) 'Verified new update not installed and started'
    $marker = Join-Path $temp 'WurstCity-Offline/installed-version.txt'
    Assert-Wurst ((Get-Content $marker -Raw).Trim() -eq ('f'*40)) 'Version not saved'
    # Never run a modified download, and keep the old installation usable.
    $next = Fake-Release ('1'*40) '2026-07-01T10:00:00Z'
    Set-Content $checksum "$('0'*64)  $wcAsset"
    Start-WurstCity
    Assert-Wurst ($script:installations -eq 1 -and $script:launches -eq 4) 'Corrupt update was installed or fallback failed'
    Assert-Wurst ((Get-Content $marker -Raw).Trim() -eq ('f'*40)) 'Corrupt version marker saved'
    $env:LOCALAPPDATA = $originalLocal
    Write-Host 'PASS: latest complete release, digest verification, offline fallback, no redownload of installed release' 
} finally { Remove-Item -LiteralPath $temp -Recurse -Force }
