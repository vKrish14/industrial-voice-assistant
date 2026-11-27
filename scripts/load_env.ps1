$envFile = Join-Path $appDir '.env'
if (Test-Path -LiteralPath $envFile) {
    foreach ($line in Get-Content -LiteralPath $envFile) {
        $value = $line.Trim()
        if (-not $value -or $value.StartsWith('#') -or $value -notmatch '^([A-Za-z_][A-Za-z0-9_]*)=(.*)$') { continue }
        [Environment]::SetEnvironmentVariable($Matches[1], $Matches[2].Trim().Trim('"').Trim("'"), 'Process')
    }
}
