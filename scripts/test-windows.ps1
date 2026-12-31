# Exercise real release media on a fresh GitHub-hosted Windows VM.
$ErrorActionPreference = 'Stop'
if ($env:GITHUB_ACTIONS -ne 'true' -or !$env:RUNNER_TEMP) { throw 'Requires a disposable Actions runner' }
$version = python -c "from backend.native import VERSION; print(VERSION)"
$label = "Jennie-$version-Windows-x64"
$test = Join-Path $env:RUNNER_TEMP "Jennie 中文路径 $([guid]::NewGuid())"
New-Item -ItemType Directory -Path $test | Out-Null

function Invoke-Checked([string] $Exe, [string] $Arguments) {
    Write-Host "Testing $Exe"
    $process = Start-Process -FilePath $Exe -ArgumentList $Arguments -PassThru
    if (!$process.WaitForExit(90000)) { throw "Timeout during $Exe" }
    if ($process.ExitCode -ne 0) { throw "$Exe returned $($process.ExitCode)" }
}

$portable = Join-Path $test '免安装版'
Expand-Archive -LiteralPath "release\$label-portable.zip" -DestinationPath $portable
$exe = Join-Path $portable 'Jennie\Jennie.exe'
$info = (Get-Item $exe).VersionInfo
if ($info.ProductName -ne 'Jennie' -or $info.ProductVersion -ne $version) { throw 'Invalid PE version information' }
if (!(Get-ChildItem -Path $portable -Filter WebView2Loader.dll -Recurse)) { throw 'WebView2 loader missing' }
Invoke-Checked $exe '--smoke-test'

$installed = Join-Path $test '安装版'
$installer = (Resolve-Path "release\$label-Setup.exe").Path
Invoke-Checked $installer "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP- /LANG=chinesesimplified /DIR=""$installed"" /LOG=""$test\installation.log"""
if (!(Select-String -LiteralPath "$test\installation.log" -Pattern 'chinesesimplified' -Quiet)) {
    throw 'Chinese language was not selected by the installer'
}
$installedExe = Join-Path $installed 'Jennie.exe'
if ((Get-FileHash $exe).Hash -ne (Get-FileHash $installedExe).Hash) { throw 'Installed binary differs from ZIP' }
Invoke-Checked $installedExe '--smoke-test'
Invoke-Checked (Join-Path $installed 'unins000.exe') '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART'
if (Test-Path $installedExe) { throw 'Uninstall left the application behind' }
Write-Host 'Portable, setup, installed app and uninstall tests passed.'
