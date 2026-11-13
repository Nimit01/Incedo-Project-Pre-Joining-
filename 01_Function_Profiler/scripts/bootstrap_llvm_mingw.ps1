$ErrorActionPreference = 'Stop'
$moduleRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$projectRoot = (Resolve-Path (Join-Path $moduleRoot '..')).Path
$toolchainName = 'llvm-mingw-20261104-ucrt-x86_64'
$toolchainDir = Join-Path $projectRoot "tools\$toolchainName"
$clang = Join-Path $toolchainDir 'bin\clang.exe'
$archiveName = "$toolchainName.zip"
$archivePath = Join-Path $projectRoot "work\$archiveName"
$downloadUrl = "https://github.com/mstorsjo/llvm-mingw/releases/download/20261104/$archiveName"
$expectedSha256 = '552191b5754c49a5a20723276a6fc56541ea1922c4c50b7b669022333fc1b40f'
if (Test-Path $clang) {
    Write-Output "LLVM-MinGW is already available at $toolchainDir"
    return
}
New-Item -ItemType Directory -Force (Split-Path $archivePath -Parent), (Split-Path $toolchainDir -Parent) | Out-Null
if (-not (Test-Path $archivePath)) {
    Write-Output "Downloading the LLVM-MinGW release to $archivePath"
    Invoke-WebRequest -Uri $downloadUrl -OutFile $archivePath
}
$actualSha256 = (Get-FileHash -Algorithm SHA256 $archivePath).Hash.ToLowerInvariant()
if ($actualSha256 -ne $expectedSha256) {
    throw "LLVM-MinGW archive checksum mismatch. Expected $expectedSha256; got $actualSha256"
}
Write-Output 'Verified the archive SHA-256 against the upstream release digest.'
Expand-Archive -LiteralPath $archivePath -DestinationPath (Join-Path $projectRoot 'tools') -Force
if (-not (Test-Path $clang)) { throw "clang.exe was not found after extraction: $clang" }
Write-Output "LLVM-MinGW is ready at $toolchainDir"
