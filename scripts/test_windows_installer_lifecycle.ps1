# Run only on a disposable Windows 11 account with synthetic application data.
# No Python, internet, administrator rights or real vaults are required.
param([string]$PackageDirectory = $PSScriptRoot)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

function Assert-Test([bool]$Condition, [string]$Message) {
    if (-not $Condition) { throw $Message }
}

function Invoke-TestInstaller([string]$File, [bool]$ExpectSuccess, [string]$Tasks = '') {
    $process = Start-Process -FilePath $File -ArgumentList @(
        '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/LANG=pl', ('/TASKS=' + $Tasks)
    ) -WindowStyle Hidden -PassThru
    $null = $process.Handle
    if (-not $process.WaitForExit(120000)) {
        throw 'Installer did not exit within 120 seconds. Check the test account manually.'
    }
    $process.Refresh()
    if ($ExpectSuccess) {
        Assert-Test ($process.ExitCode -eq 0) 'Installer operation failed unexpectedly.'
    } else {
        Assert-Test ($process.ExitCode -ne 0) 'Installer unexpectedly accepted a rejected operation.'
    }
}

$testRoot = [IO.Path]::GetFullPath((Join-Path $env:LOCALAPPDATA 'Programs\Desktop-2FA-Installer-Test'))
$testRegistry = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{87DD5004-8E0A-4C6E-B725-647D1C1B1101}_is1'
$shortcut = Join-Path ([Environment]::GetFolderPath('Programs')) 'Desktop-2FA TEST ONLY.lnk'
$desktopShortcut = Join-Path ([Environment]::GetFolderPath('Desktop')) 'Desktop-2FA TEST ONLY.lnk'
Assert-Test (-not (Test-Path -LiteralPath $testRoot)) 'Test installation directory already exists. Use a fresh test account.'
Assert-Test (-not (Test-Path -LiteralPath $testRegistry)) 'Test installer registration already exists.'
Assert-Test (-not (Test-Path -LiteralPath $shortcut)) 'Test shortcut already exists.'
Assert-Test (-not (Test-Path -LiteralPath $desktopShortcut)) 'Test desktop shortcut already exists.'
Assert-Test (-not (Get-Process Desktop2FA -ErrorAction SilentlyContinue)) 'Close Desktop-2FA before testing.'

$bundle = Get-Content -LiteralPath (Join-Path $PackageDirectory 'lifecycle-bundle.json') -Raw | ConvertFrom-Json
Assert-Test ($bundle.test_only -eq $true) 'Expected a TEST ONLY bundle.'
Assert-Test ($bundle.product_version -eq '0.11.0') 'Unexpected payload version for this test procedure.'
Assert-Test (@($bundle.packages).Count -eq 2) 'Expected exactly two test installers.'
foreach ($entry in $bundle.packages) {
    Assert-Test ($entry.name -match '^Desktop2FA-LIFECYCLE-TEST-0\.11\.0\.[12]\.exe$') 'Unexpected test package name.'
    $hash = (Get-FileHash -LiteralPath (Join-Path $PackageDirectory $entry.name) -Algorithm SHA256).Hash
    Assert-Test ($hash -eq $entry.sha256) 'Test package hash mismatch.'
}
$first = Join-Path $PackageDirectory 'Desktop2FA-LIFECYCLE-TEST-0.11.0.1.exe'
$second = Join-Path $PackageDirectory 'Desktop2FA-LIFECYCLE-TEST-0.11.0.2.exe'
$oldDirectory = Join-Path $testRoot 'versions\0.11.0.1'
$newDirectory = Join-Path $testRoot 'versions\0.11.0.2'
$expectedExe = $bundle.exe_sha256

function Assert-Installed([string]$Version, [string]$Directory) {
    $installed = Get-ItemProperty -LiteralPath $testRegistry
    Assert-Test ($installed.DisplayVersion -eq $Version) 'Installed version registration mismatch.'
    $exe = Join-Path $Directory 'Desktop2FA.exe'
    Assert-Test ((Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash -eq $expectedExe) 'Installed EXE hash mismatch.'
    foreach ($entry in $bundle.files_sha256.PSObject.Properties) {
        $relative = $entry.Name.Replace('/', '\')
        $file = [IO.Path]::GetFullPath((Join-Path $Directory $relative))
        Assert-Test ($file.StartsWith($Directory + '\', [StringComparison]::OrdinalIgnoreCase)) 'Inventory path escaped test version directory.'
        Assert-Test ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -eq $entry.Value) 'Installed payload hash mismatch.'
    }
    $shell = New-Object -ComObject WScript.Shell
    Assert-Test ($shell.CreateShortcut($shortcut).TargetPath -eq $exe) 'Start shortcut points to an unexpected version.'
    Assert-Test ($shell.CreateShortcut($desktopShortcut).TargetPath -eq $exe) 'Desktop shortcut points to an unexpected version.'
}

# Exercise the exact native marker protocol used by the app without reading its data.
$identityBytes = [Text.Encoding]::UTF8.GetBytes([Environment]::GetFolderPath('LocalApplicationData'))
$hasher = [Security.Cryptography.SHA256]::Create()
try { $identity = ([BitConverter]::ToString($hasher.ComputeHash($identityBytes))).Replace('-', '').ToLowerInvariant() }
finally { $hasher.Dispose() }
$appMarker = New-Object Threading.Mutex($false, ('Global\Desktop2FA.' + $identity + '.Application'))
try {
    Invoke-TestInstaller $first $false
    Assert-Test (-not (Test-Path -LiteralPath $testRegistry)) 'Blocked install created registration.'
} finally { $appMarker.Dispose() }
Write-Output 'PASS: installer refuses an active native application marker'

Invoke-TestInstaller $first $true 'desktopicon'
Assert-Installed '0.11.0.1' $oldDirectory
Write-Output 'PASS: fresh TEST ONLY installation and Start shortcut'

# Unknown files must survive uninstall, even inside the installation directory.
$marker = Join-Path $testRoot 'SYNTHETIC-user-file.txt'
[IO.File]::WriteAllText($marker, 'SYNTHETIC preservation marker; not a vault.')
$markerHash = (Get-FileHash -LiteralPath $marker -Algorithm SHA256).Hash

# A file occupying the next version's directory causes a real destination I/O error.
Assert-Test (-not (Test-Path -LiteralPath $newDirectory)) 'Next version directory unexpectedly exists.'
[IO.File]::WriteAllText($newDirectory, 'SYNTHETIC destination collision')
$collisionHash = (Get-FileHash -LiteralPath $newDirectory -Algorithm SHA256).Hash
Invoke-TestInstaller $second $false
Assert-Installed '0.11.0.1' $oldDirectory
Assert-Test ((Get-FileHash -LiteralPath $newDirectory -Algorithm SHA256).Hash -eq $collisionHash) 'Failed upgrade changed the occupied destination.'
Write-Output 'PASS: destination I/O failure preserves prior registration, EXE and shortcut'
# Delete only the exact synthetic file created above, never recursively.
Assert-Test ([IO.Path]::GetFullPath($newDirectory).StartsWith($testRoot + '\', [StringComparison]::OrdinalIgnoreCase)) 'Collision path escaped test root.'
Remove-Item -LiteralPath $newDirectory

Invoke-TestInstaller $second $true
Assert-Installed '0.11.0.2' $newDirectory
Assert-Test (Test-Path -LiteralPath (Join-Path $oldDirectory 'lifecycle-old-only.txt')) 'Missing old-version fixture.'
Assert-Test (-not (Test-Path -LiteralPath (Join-Path $newDirectory 'lifecycle-old-only.txt'))) 'New version contains the old-only fixture.'
Write-Output 'PASS: installer revision upgrade and separated version directories'

Invoke-TestInstaller $first $false
Assert-Installed '0.11.0.2' $newDirectory
Write-Output 'PASS: downgrade rejected and newer installation preserved'

Invoke-TestInstaller $second $true
Assert-Installed '0.11.0.2' $newDirectory
Write-Output 'PASS: same-revision repair'

Invoke-TestInstaller (Join-Path $testRoot 'unins000.exe') $true
Assert-Test (-not (Test-Path -LiteralPath $testRegistry)) 'Uninstall registration was retained.'
Assert-Test (-not (Test-Path -LiteralPath $shortcut)) 'Start shortcut was retained.'
Assert-Test (-not (Test-Path -LiteralPath $desktopShortcut)) 'Desktop shortcut was retained.'
Assert-Test (-not (Test-Path -LiteralPath (Join-Path $oldDirectory 'Desktop2FA.exe'))) 'Old executable was retained.'
Assert-Test (-not (Test-Path -LiteralPath (Join-Path $newDirectory 'Desktop2FA.exe'))) 'New executable was retained.'
Assert-Test ((Get-FileHash -LiteralPath $marker -Algorithm SHA256).Hash -eq $markerHash) 'Uninstall changed the unknown synthetic file.'
Write-Output 'PASS: uninstall removes both installed versions and preserves unknown synthetic file byte-for-byte'
Write-Output 'DONE: installer lifecycle checks passed; no real vault or GUI preferences were read.'
