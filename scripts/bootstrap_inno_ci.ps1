#Requires -Version 7.4
# Install the approved compiler only on an ephemeral GitHub-hosted CI account.
$ErrorActionPreference = 'Stop'
if ($env:GITHUB_ACTIONS -ne 'true') { throw 'CI bootstrap requires a disposable GitHub Actions runner.' }
$toolRoot = Join-Path (Get-Location) 'build/tooling'
New-Item -ItemType Directory -Force -Path $toolRoot | Out-Null
$bootstrap = Join-Path $toolRoot 'innosetup-7.1.1-x64.exe'
Invoke-WebRequest -Uri 'https://github.com/jrsoftware/issrc/releases/download/is-7_1_1/innosetup-7.1.1-x64.exe' -OutFile $bootstrap -ConnectionTimeoutSeconds 30 -OperationTimeoutSeconds 120
if ((Get-FileHash -LiteralPath $bootstrap -Algorithm SHA256).Hash -ne '8A5A6711C3766A6E5FB74F280BA0E3551E719CE94538D901FDBD1F8F9920B3F0') {
    throw 'Inno Setup bootstrap checksum mismatch.'
}
$signature = Get-AuthenticodeSignature -LiteralPath $bootstrap
if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notmatch '(^|,\s*)CN=Pyrsys B\.V\.(,|$)') {
    throw 'Inno Setup bootstrap signature/publisher mismatch.'
}
$compilerRoot = Join-Path $toolRoot 'InnoSetup'
$process = Start-Process -FilePath $bootstrap -ArgumentList @('/CURRENTUSER', '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/SP-', ('/DIR="' + $compilerRoot + '"')) -WindowStyle Hidden -PassThru
$null = $process.Handle
if (-not $process.WaitForExit(120000)) { throw 'Inno Setup bootstrap timed out.' }
$process.Refresh()
if ($process.ExitCode -ne 0) { throw 'Inno Setup bootstrap failed.' }
$compiler = Join-Path $compilerRoot 'ISCC.exe'
if ((& $compiler --version | Out-String).Trim() -ne '7.1.1' -or $LASTEXITCODE -ne 0) {
    throw 'Unexpected Inno Setup compiler version.'
}
