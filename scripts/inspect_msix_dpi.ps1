# Read-only inspection of a running synthetic app; no install or certificate changes.
param([string]$OutputDirectory = 'build/msix-dpi-probe')
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$package = @(Get-AppxPackage -Name 'Desktop2FA.Synthetic.MsixAcceptance')
if ($package.Count -ne 1 -or $package[0].Publisher -ne 'CN=Desktop2FA Synthetic MSIX Acceptance') {
    throw 'Exactly one installed synthetic acceptance package is required.'
}
$installed = $package[0]
$executable = Join-Path $installed.InstallLocation 'Desktop2FA.exe'
$application = @(Get-Process -Name Desktop2FA -ErrorAction SilentlyContinue | Where-Object {
    $_.SessionId -eq (Get-Process -Id $PID).SessionId -and $_.Path -eq $executable -and
    $_.MainWindowHandle -ne 0
})
if ($application.Count -ne 1) { throw 'Keep the synthetic GUI open during manual acceptance, then run this probe.' }
Add-Type @'
using System;
using System.ComponentModel;
using System.Runtime.InteropServices;
public static class Desktop2FADpiProbe {
    [DllImport("user32.dll", SetLastError = true)]
    public static extern IntPtr GetWindowDpiAwarenessContext(IntPtr window);
    [DllImport("user32.dll")]
    public static extern bool AreDpiAwarenessContextsEqual(IntPtr first, IntPtr second);
    [DllImport("user32.dll")]
    public static extern uint GetDpiForWindow(IntPtr window);
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern IntPtr LoadLibraryEx(string path, IntPtr file, uint flags);
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern IntPtr FindResource(IntPtr module, IntPtr name, IntPtr type);
    [DllImport("kernel32.dll", SetLastError = true)]
    private static extern uint SizeofResource(IntPtr module, IntPtr resource);
    [DllImport("kernel32.dll", SetLastError = true)]
    private static extern IntPtr LoadResource(IntPtr module, IntPtr resource);
    [DllImport("kernel32.dll", SetLastError = true)]
    private static extern IntPtr LockResource(IntPtr resource);
    [DllImport("kernel32.dll")]
    private static extern bool FreeLibrary(IntPtr module);
    public static byte[] ReadManifest(string path) {
        // DATAFILE | IMAGE_RESOURCE maps resources without running executable code.
        IntPtr module = LoadLibraryEx(path, IntPtr.Zero, 0x22);
        if (module == IntPtr.Zero) throw new Win32Exception();
        try {
            IntPtr resource = FindResource(module, new IntPtr(1), new IntPtr(24));
            if (resource == IntPtr.Zero) throw new Win32Exception();
            uint size = SizeofResource(module, resource);
            if (size == 0 || size > 1048576) throw new InvalidOperationException("Invalid manifest size.");
            IntPtr loaded = LoadResource(module, resource);
            if (loaded == IntPtr.Zero) throw new Win32Exception();
            IntPtr data = LockResource(loaded);
            if (data == IntPtr.Zero) throw new Win32Exception();
            byte[] result = new byte[size];
            Marshal.Copy(data, result, 0, (int)size);
            return result;
        } finally { FreeLibrary(module); }
    }
}
'@
$window = $application[0].MainWindowHandle
$context = [Desktop2FADpiProbe]::GetWindowDpiAwarenessContext($window)
$dpi = [Desktop2FADpiProbe]::GetDpiForWindow($window)
if ($context -eq [IntPtr]::Zero -or $dpi -eq 0) { throw 'Windows did not return valid window DPI information.' }
$perMonitorV2 = [Desktop2FADpiProbe]::AreDpiAwarenessContextsEqual($context, [IntPtr](-4))
$before = (Get-FileHash -LiteralPath $executable -Algorithm SHA256).Hash
$manifest = [Desktop2FADpiProbe]::ReadManifest($executable)
if ((Get-FileHash -LiteralPath $executable -Algorithm SHA256).Hash -ne $before) { throw 'Executable changed during inspection.' }
$destination = Join-Path $OutputDirectory ([guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $destination -Force | Out-Null
[IO.File]::WriteAllBytes((Join-Path (Resolve-Path -LiteralPath $destination).Path 'installed-executable.manifest'), $manifest)
$report = @{
    synthetic_only = $true
    package_full_name = $installed.PackageFullName
    version = [string]$installed.Version
    executable_sha256 = $before.ToLowerInvariant()
    process_id = $application[0].Id
    window_dpi = $dpi
    window_per_monitor_v2 = $perMonitorV2
    manifest_sha256 = (Get-FileHash -LiteralPath (Join-Path $destination 'installed-executable.manifest') -Algorithm SHA256).Hash.ToLowerInvariant()
    scope = 'Observed main window only; not all windows or display configurations.'
}
$report | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $destination 'dpi-report.json') -Encoding UTF8
$report | ConvertTo-Json | Write-Output
Write-Output ('Evidence directory: ' + (Resolve-Path -LiteralPath $destination).Path)
if (-not $perMonitorV2) { throw 'The observed main window is not PerMonitorV2-aware.' }
