[CmdletBinding()]
param(
    [string]$Root = ".",
    [switch]$Force,
    [switch]$DryRun,
    [switch]$DeleteAndrejFile,
    [switch]$KeepAndrejFile,
    [string]$UserRequest = "",
    [string]$UserRequestFile = "",
    [ValidateSet("auto", "alias", "overwrite")]
    [string]$DocsMode = "auto",
    [string]$MemoryDocsDir = "docs/repository-memory",
    [ValidateSet("minimal", "standard", "full")]
    [string]$Profile = "standard"
)

$ErrorActionPreference = "Stop"

function Add-Flag {
    param([System.Collections.Generic.List[string]]$ArgsList, [string]$Name, [bool]$Enabled)
    if ($Enabled) {
        $ArgsList.Add($Name)
    }
}

function Add-Option {
    param([System.Collections.Generic.List[string]]$ArgsList, [string]$Name, [string]$Value)
    if (-not [string]::IsNullOrWhiteSpace($Value)) {
        $ArgsList.Add($Name)
        $ArgsList.Add($Value)
    }
}

$scriptPath = Join-Path $PSScriptRoot "init_memory_repository.py"
if (-not (Test-Path -LiteralPath $scriptPath)) {
    Write-Error "Unable to find init_memory_repository.py next to this PowerShell wrapper."
    exit 1
}

$argsList = [System.Collections.Generic.List[string]]::new()
$argsList.Add("-B")
$argsList.Add($scriptPath)
Add-Option $argsList "--root" $Root
Add-Flag $argsList "--force" $Force.IsPresent
Add-Flag $argsList "--dry-run" $DryRun.IsPresent
Add-Flag $argsList "--delete-andrej-file" $DeleteAndrejFile.IsPresent
Add-Flag $argsList "--keep-andrej-file" $KeepAndrejFile.IsPresent
Add-Option $argsList "--user-request" $UserRequest
Add-Option $argsList "--user-request-file" $UserRequestFile
Add-Option $argsList "--docs-mode" $DocsMode
Add-Option $argsList "--memory-docs-dir" $MemoryDocsDir
Add-Option $argsList "--profile" $Profile

$python = Get-Command python -ErrorAction SilentlyContinue
if ($python) {
    & $python.Source @($argsList.ToArray())
    exit $LASTEXITCODE
}

$py = Get-Command py -ErrorAction SilentlyContinue
if ($py) {
    $pyArgs = [System.Collections.Generic.List[string]]::new()
    $pyArgs.Add("-3")
    foreach ($item in $argsList) {
        $pyArgs.Add($item)
    }
    & $py.Source @($pyArgs.ToArray())
    exit $LASTEXITCODE
}

Write-Error "Python 3.9+ is required. Install Python or follow references/no-runtime-init.md."
exit 1
