# Run once per new integration database. Existing databases are preserved.
$ErrorActionPreference = 'Stop'
$database = if ($env:TEST_DB_NAME) { $env:TEST_DB_NAME } else { 'lab_reserve_test' }
if ($database -cnotmatch '^lab_reserve_test(_[a-z0-9]+)*$') {
    throw 'Use lab_reserve_test or a lab_reserve_test_<suffix> database.'
}
if (-not $env:DB_PASSWORD) { throw 'Set DB_PASSWORD before running this script.' }
$dbHost = if ($env:DB_HOST) { $env:DB_HOST } else { '127.0.0.1' }
$dbPort = if ($env:DB_PORT) { $env:DB_PORT } else { '3306' }
$dbUser = if ($env:DB_USER) { $env:DB_USER } else { 'root' }
$sqlDir = Join-Path $PSScriptRoot '../src/main/resources/db'
$schema = Get-Content -Raw -Encoding utf8 (Join-Path $sqlDir 'schema.sql')
$subjects = Get-Content -Raw -Encoding utf8 (Join-Path $sqlDir 'subject_labs.sql')
# CREATE without IF NOT EXISTS makes mysql stop before any DROP TABLE on reruns.
$create = 'CREATE DATABASE IF NOT EXISTS lab_reserve_db'
if (-not $schema.Contains($create)) { throw 'Unrecognized schema header.' }
$schema = $schema.Replace($create, "CREATE DATABASE $database").Replace('USE lab_reserve_db;', "USE $database;")
$previousPassword = $env:MYSQL_PWD
$previousEncoding = $OutputEncoding
try {
    $env:MYSQL_PWD = $env:DB_PASSWORD
    $OutputEncoding = [System.Text.UTF8Encoding]::new($false)
    ($schema + [Environment]::NewLine + $subjects) | mysql --protocol=TCP --default-character-set=utf8mb4 -h $dbHost -P $dbPort -u $dbUser
    if ($LASTEXITCODE -ne 0) { throw "MySQL could not initialize $database. Check the error above." }
    Write-Output "Initialized $database."
} finally {
    $env:MYSQL_PWD = $previousPassword
    $OutputEncoding = $previousEncoding
}
