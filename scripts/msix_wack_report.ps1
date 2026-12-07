function Read-MsixWackReport {
    param([Parameter(Mandatory = $true)][string]$Path)
    $settings = New-Object System.Xml.XmlReaderSettings
    $settings.DtdProcessing = [System.Xml.DtdProcessing]::Prohibit
    $settings.XmlResolver = $null
    $reader = [System.Xml.XmlReader]::Create($Path, $settings)
    try {
        $document = New-Object System.Xml.XmlDocument
        $document.XmlResolver = $null
        $document.Load($reader)
    } finally { $reader.Dispose() }
    $report = $document.DocumentElement
    if ($report.Name -ne 'REPORT' -or
        $report.GetAttribute('OVERALL_RESULT') -notin @('PASS', 'WARNING', 'FAIL') -or
        $report.GetAttribute('PARTIAL_RUN') -ne 'FALSE') {
        throw 'Missing, partial or unrecognized WACK report.'
    }
    $tests = @($report.SelectNodes('REQUIREMENTS/REQUIREMENT/TEST'))
    if ($tests.Count -eq 0) { throw 'WACK report contains no tests.' }
    $requiredFailures = 0
    $requiredWarnings = 0
    $optionalFailures = 0
    $warnings = 0
    foreach ($test in $tests) {
        $result = $test.SelectSingleNode('RESULT')
        if ($null -eq $result -or $result.InnerText -notin @('PASS', 'WARNING', 'FAIL') -or
            $test.GetAttribute('OPTIONAL') -notin @('TRUE', 'FALSE')) {
            throw 'Unrecognized WACK test result.'
        }
        if ($result.InnerText -eq 'WARNING') {
            $warnings++
            if ($test.GetAttribute('OPTIONAL') -eq 'FALSE') { $requiredWarnings++ }
        }
        if ($result.InnerText -eq 'FAIL') {
            if ($test.GetAttribute('OPTIONAL') -eq 'TRUE') { $optionalFailures++ }
            else { $requiredFailures++ }
        }
    }
    [pscustomobject]@{
        overall_result = $report.GetAttribute('OVERALL_RESULT')
        test_count = $tests.Count
        required_failures = $requiredFailures
        required_warnings = $requiredWarnings
        optional_failures = $optionalFailures
        warnings = $warnings
    }
}
