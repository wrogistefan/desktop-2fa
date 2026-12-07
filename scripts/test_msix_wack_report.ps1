# Synthetic XML only: exit code 0 must never mask report failures/warnings.
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
. (Join-Path $PSScriptRoot 'msix_wack_report.ps1')
$temporary = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString('N') + '.xml')
try {
    @'
<REPORT OVERALL_RESULT="WARNING" PARTIAL_RUN="FALSE"><REQUIREMENTS><REQUIREMENT>
<TEST OPTIONAL="FALSE"><RESULT>PASS</RESULT></TEST>
<TEST OPTIONAL="FALSE"><RESULT>WARNING</RESULT></TEST>
<TEST OPTIONAL="TRUE"><RESULT>FAIL</RESULT></TEST>
</REQUIREMENT></REQUIREMENTS></REPORT>
'@ | Set-Content -LiteralPath $temporary -Encoding UTF8
    $summary = Read-MsixWackReport -Path $temporary
    if ($summary.overall_result -ne 'WARNING' -or $summary.test_count -ne 3 -or
        $summary.required_failures -ne 0 -or $summary.required_warnings -ne 1 -or
        $summary.optional_failures -ne 1) { throw 'Warning/optional failure was lost.' }
    $xml = [IO.File]::ReadAllText($temporary)
    [IO.File]::WriteAllText($temporary, $xml.Replace('OPTIONAL="TRUE"', 'OPTIONAL="FALSE"'))
    if ((Read-MsixWackReport -Path $temporary).required_failures -ne 1) {
        throw 'Required failure was lost.'
    }
    [IO.File]::WriteAllText($temporary, '<REPORT OVERALL_RESULT="PASS" PARTIAL_RUN="FALSE"/>')
    $emptyMessage = ''
    try { $null = Read-MsixWackReport -Path $temporary } catch { $emptyMessage = $_.Exception.Message }
    if ($emptyMessage -ne 'WACK report contains no tests.') { throw 'Empty XmlNodeList was not rejected by the intended guard.' }
    foreach ($invalid in @(
        $xml.Replace('PARTIAL_RUN="FALSE"', 'PARTIAL_RUN="TRUE"'),
        $xml.Replace('<RESULT>PASS</RESULT>', '<RESULT>UNKNOWN</RESULT>'),
        '<REPORT OVERALL_RESULT="PASS" PARTIAL_RUN="FALSE"/>',
        '<!DOCTYPE REPORT [<!ENTITY x "synthetic">]><REPORT/>'
    )) {
        [IO.File]::WriteAllText($temporary, $invalid)
        $rejected = $false
        try { $null = Read-MsixWackReport -Path $temporary } catch { $rejected = $true }
        if (-not $rejected) { throw 'Invalid WACK evidence was accepted.' }
    }
    Write-Output 'WACK report regression checks passed.'
} finally { Remove-Item -LiteralPath $temporary -ErrorAction SilentlyContinue }
