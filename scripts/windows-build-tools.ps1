# Install the pinned compiler in the runner's ephemeral tools directory only.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$build = Join-Path $root 'build'
$tools = Join-Path $build 'Inno Setup 6'
New-Item -ItemType Directory -Force $build | Out-Null

function Get-VerifiedFile([string] $Url, [string] $Path, [string] $Expected) {
    Invoke-WebRequest -Uri $Url -OutFile $Path -MaximumRetryCount 3
    if ((Get-FileHash -Path $Path -Algorithm SHA256).Hash -ne $Expected) {
        throw "Checksum mismatch for $Path"
    }
}

$inno = Join-Path $build 'innosetup-6.7.4.exe'
Get-VerifiedFile 'https://github.com/jrsoftware/issrc/releases/download/is-6_7_4/innosetup-6.7.4.exe' $inno 'a549929319f9120716677c685535ca4671e4b937b5fdc87e2585f32d8eb30e8c'
Get-VerifiedFile 'https://raw.githubusercontent.com/jrsoftware/issrc/is-6_7_4/Files/Languages/Unofficial/ChineseSimplified.isl' (Join-Path $build 'ChineseSimplified.isl') '7d544b9bb1d142cfa11f2e5d3cc8abe2e55f8e066c5124e3772675aa236e1278'
$setup = Start-Process $inno -ArgumentList @('/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/SP-', '/CURRENTUSER', '/NOICONS', "/DIR=""$tools""") -PassThru -Wait
if ($setup.ExitCode -ne 0 -or !(Test-Path "$tools\ISCC.exe")) { throw "Inno Setup failed: $($setup.ExitCode)" }
if ($env:GITHUB_PATH) { Add-Content -Path $env:GITHUB_PATH -Value $tools }
$env:Path = "$tools;$env:Path"

# Only the ephemeral CI host may install a missing WebView2 runtime silently.
$version = python -c "from backend.windows import runtime_version; print(runtime_version())"
if ($LASTEXITCODE -ne 0) { throw 'WebView2 detection failed' }
if (!$version -and $env:GITHUB_ACTIONS -eq 'true') {
    $bootstrapper = Join-Path $env:RUNNER_TEMP 'MicrosoftEdgeWebview2Setup.exe'
    Invoke-WebRequest -Uri 'https://go.microsoft.com/fwlink/p/?LinkId=2124703' -OutFile $bootstrapper -MaximumRetryCount 3
    $signature = Get-AuthenticodeSignature $bootstrapper
    if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notmatch 'CN=Microsoft Corporation,') {
        throw 'Microsoft WebView2 publisher verification failed'
    }
    $process = Start-Process $bootstrapper -ArgumentList '/silent /install' -PassThru -Wait
    $version = python -c "from backend.windows import runtime_version; print(runtime_version())"
    if (!$version) { throw "WebView2 unavailable after installation. Exit code $($process.ExitCode)" }
}
Write-Host "WebView2 runtime $version"
