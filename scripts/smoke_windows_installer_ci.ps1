# Actual installer/EXE checks on a disposable account, with synthetic data only.
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
if ($env:GITHUB_ACTIONS -ne 'true') { throw 'Installed smoke requires a disposable GitHub Actions runner.' }

function Assert-Smoke([bool]$Condition, [string]$Message) {
    if (-not $Condition) { throw $Message }
}
function Invoke-Setup([string]$File, [bool]$Success) {
    $operation = Start-Process -FilePath $File -ArgumentList @('/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/SP-') -WindowStyle Hidden -PassThru
    $null = $operation.Handle
    if (-not $operation.WaitForExit(120000)) { throw 'Installer operation timed out.' }
    $operation.Refresh()
    Assert-Smoke (($operation.ExitCode -eq 0) -eq $Success) 'Unexpected installer exit code.'
}

$manifest = Get-Content -Raw -LiteralPath 'dist/windows/Desktop2FA-manifest.json' | ConvertFrom-Json
$version = $manifest.build.version
Assert-Smoke ($version -match '^\d+\.\d+\.\d+$') 'Unexpected product version.'
$setup = Join-Path (Get-Location) ('dist/windows/Desktop2FA-' + $version + '-win11-x64-setup.exe')
$installRoot = Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'Programs\Desktop-2FA'
$registration = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{4F3540CB-8138-42B9-97D7-74944CC5E858}_is1'
$shortcut = Join-Path ([Environment]::GetFolderPath('Programs')) 'Desktop-2FA.lnk'
Assert-Smoke (-not (Test-Path -LiteralPath $installRoot)) 'Installation directory already exists; use a fresh runner.'
Assert-Smoke (-not (Test-Path -LiteralPath $registration)) 'Installation registration already exists.'
Assert-Smoke (-not (Test-Path -LiteralPath $shortcut)) 'Start shortcut already exists.'
Invoke-Setup $setup $true
$installedDirectory = Join-Path $installRoot ('versions\' + $version)
$installedExe = Join-Path $installedDirectory 'Desktop2FA.exe'

function Assert-Inventory {
    Assert-Smoke ((Get-ItemProperty -LiteralPath $registration).DisplayVersion -eq $version) 'Registered version mismatch.'
    Assert-Smoke ((Get-Item -LiteralPath $installedExe).VersionInfo.FileVersion -eq $version) 'Installed PE version mismatch.'
    foreach ($entry in $manifest.files_sha256.PSObject.Properties) {
        $file = [IO.Path]::GetFullPath((Join-Path $installedDirectory $entry.Name.Replace('/', '\')))
        Assert-Smoke ($file.StartsWith($installedDirectory + '\', [StringComparison]::OrdinalIgnoreCase)) 'Inventory path escaped installation.'
        Assert-Smoke ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -eq $entry.Value) 'Installed payload hash mismatch.'
    }
    $shell = New-Object -ComObject WScript.Shell
    Assert-Smoke ($shell.CreateShortcut($shortcut).TargetPath -eq $installedExe) 'Start shortcut target mismatch.'
}
Assert-Inventory
$marker = Join-Path $installRoot 'SYNTHETIC-preservation.txt'
[IO.File]::WriteAllText($marker, 'SYNTHETIC CI preservation marker; not a vault.')
$markerHash = (Get-FileHash -LiteralPath $marker -Algorithm SHA256).Hash
$application = Start-Process -FilePath $installedExe -PassThru
$null = $application.Handle
try {
    # Wait for the real packaged entry point to create a window, bounded to 30s.
    $deadline = [DateTime]::UtcNow.AddSeconds(30)
    do {
        Start-Sleep -Milliseconds 250
        $application.Refresh()
        Assert-Smoke (-not $application.HasExited) 'Installed EXE exited during startup.'
    } while ($application.MainWindowHandle -eq 0 -and [DateTime]::UtcNow -lt $deadline)
    Assert-Smoke ($application.MainWindowHandle -ne 0) 'Installed EXE did not create a window.'
    Invoke-Setup $setup $false
    Invoke-Setup (Join-Path $installRoot 'unins000.exe') $false
    Assert-Inventory
} finally {
    $application.Refresh()
    if (-not $application.HasExited) {
        $null = $application.CloseMainWindow()
        if (-not $application.WaitForExit(10000)) { $application.Kill(); $application.WaitForExit() }
    }
    $application.Dispose()
}
Invoke-Setup $setup $true
Assert-Inventory
Assert-Smoke ((Get-FileHash -LiteralPath $marker -Algorithm SHA256).Hash -eq $markerHash) 'Repair changed synthetic marker.'
Invoke-Setup (Join-Path $installRoot 'unins000.exe') $true
Assert-Smoke (-not (Test-Path -LiteralPath $registration)) 'Uninstall registration retained.'
Assert-Smoke (-not (Test-Path -LiteralPath $shortcut)) 'Start shortcut retained.'
Assert-Smoke (-not (Test-Path -LiteralPath $installedExe)) 'Installed EXE retained.'
Assert-Smoke ((Get-FileHash -LiteralPath $marker -Algorithm SHA256).Hash -eq $markerHash) 'Uninstall changed synthetic marker.'
@{
    version = $version
    installed_inventory = $true
    exe_window = $true
    running_app_guards = $true
    same_version_repair = $true
    uninstall_preserves_unknown_file = $true
} | ConvertTo-Json | Set-Content -Encoding UTF8 -LiteralPath 'build/windows-installer/installed-smoke.json'
Write-Output 'PASS: actual install, EXE launch, guards, repair and uninstall preservation'
