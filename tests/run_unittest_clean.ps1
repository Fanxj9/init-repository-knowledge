$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$cachePaths = @(
    (Join-Path $root "tests\__pycache__"),
    (Join-Path $root "skills\init-repository-memory\scripts\__pycache__")
)

foreach ($path in $cachePaths) {
    if (Test-Path -LiteralPath $path) {
        try {
            Remove-Item -LiteralPath $path -Recurse -Force -ErrorAction Stop
        } catch {
            Write-Warning "Unable to remove bytecode cache at ${path}: $($_.Exception.Message)"
        }
    }
}

$env:PYTHONDONTWRITEBYTECODE = "1"
python -B -m unittest discover -s tests
exit $LASTEXITCODE
