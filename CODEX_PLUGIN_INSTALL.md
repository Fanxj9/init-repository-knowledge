# Codex Plugin Installation

Install from a clean export of a reviewed commit. The marketplace points to that immutable directory, and Codex installs a separate cache copy. Do not point a public release at a working checkout or distribute an installed cache: ignored files and Git metadata can be copied too.

## Prepare and install

Run from this source repository after reviewing and committing the changes. Complete [PUBLIC_RELEASE.md](PUBLIC_RELEASE.md), including any project-specific private identifiers, before publication. Installation updates local marketplace/configuration only; it does not publish the repository.

```powershell
$ErrorActionPreference = "Stop"
$ReleaseCommit = (git rev-parse --verify HEAD).Trim()
if ($LASTEXITCODE -ne 0 -or $ReleaseCommit -notmatch '^[0-9a-f]{40,64}$') {
    throw "A committed source revision is required."
}
$ReleaseRelative = "./plugins/init-repository-knowledge-releases/$ReleaseCommit"
$ReleaseDirectory = Join-Path $env:USERPROFILE "plugins/init-repository-knowledge-releases/$ReleaseCommit"

python -B -X utf8 tools/prepare_public_release.py --ref $ReleaseCommit --history --output-dir $ReleaseDirectory
if ($LASTEXITCODE -ne 0) { throw "Release export failed; inspect category-only findings before installing." }

$MarketplaceRoot = Join-Path $env:USERPROFILE ".agents/plugins"
$MarketplaceFile = Join-Path $MarketplaceRoot "marketplace.json"
$Entry = [ordered]@{
    name = "init-repository-knowledge"
    source = [ordered]@{ source = "local"; path = $ReleaseRelative }
    policy = [ordered]@{ installation = "AVAILABLE"; authentication = "ON_INSTALL" }
    category = "Productivity"
}
if (Test-Path -LiteralPath $MarketplaceFile) {
    $Marketplace = Get-Content -Raw -LiteralPath $MarketplaceFile | ConvertFrom-Json
    $Existing = @($Marketplace.plugins | Where-Object { $_.name -eq "init-repository-knowledge" })
    if ($Existing.Count -gt 1) { throw "Resolve duplicate marketplace entries before updating." }
    if ($Existing.Count -eq 1) {
        $Existing[0].source = $Entry.source
    } else {
        $Marketplace.plugins = @($Marketplace.plugins) + @($Entry)
    }
} else {
    New-Item -ItemType Directory -Force -Path $MarketplaceRoot | Out-Null
    $Marketplace = [ordered]@{
        name = "personal"
        interface = [ordered]@{ displayName = "Personal" }
        plugins = @($Entry)
    }
}
$Marketplace | ConvertTo-Json -Depth 30 | Set-Content -LiteralPath $MarketplaceFile -Encoding utf8
codex plugin add init-repository-knowledge@personal --json
if ($LASTEXITCODE -ne 0) { throw "Plugin installation failed; retain the export for diagnosis." }
```

The exporter requires a new directory. For an already exported revision, verify its receipt and complete file inventory before reusing it; do not recursively overwrite it. A source junction from an older installation can stay in place, but the marketplace entry should now point to the clean export. No source directory or previous cache needs deletion during this migration. Preserve other marketplace entries and existing plugin policy fields.

## Verify

```powershell
codex plugin list --marketplace personal --json
```

Confirm the installed plugin/version is enabled. Use the `installedPath` returned by `plugin add`; compare every relative file path and SHA-256 with the export, including `PUBLIC-RELEASE.json`. Extra `.git`, IDE or bytecode files are a failed package check even if all skill source files match. Do not execute package scripts without `python -B` during this comparison.

Open a new project conversation to discover the updated instructions; an existing conversation may already contain the old skill text. Test initialization in a temporary synthetic project:

```text
$init-repository-memory Initialize repository memory for the current project.
```

Check `AGENTS.md` and the knowledge entrypoint. The memory directory is normally `docs/`, or `docs/repository-memory/` when unrelated historical docs already exist. Verify generated maps and the change ledger. Updating the plugin must not reset project knowledge, private bindings, the optional global registry or host-wide instructions.

Official references: [local marketplaces and installed copies](https://developers.openai.com/plugins/build/plugins#how-local-marketplaces-work), [plugin CLI](https://learn.chatgpt.com/docs/developer-commands#codex-plugin). Use the current CLI result for the actual cache path; do not assume a fixed cache-version naming convention.
