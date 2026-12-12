# Codex Plugin Update and Uninstall

## Update

1. Edit the source repository, run relevant tests and review the actual diff for project data and credentials.
2. Set `.codex-plugin/plugin.json` to the actual new version and commit. Do not temporarily change and restore the version; the source, receipt and installed package must agree.
3. Follow [PUBLIC_RELEASE.md](PUBLIC_RELEASE.md) to audit the selected commit and locally reachable history, then export to a new directory outside the source checkout.
4. Follow [CODEX_PLUGIN_INSTALL.md](CODEX_PLUGIN_INSTALL.md) to update only this plugin's marketplace source to the clean export and run `codex plugin add init-repository-knowledge@personal --json`.
5. Compare the entire installed file inventory and hashes against the export, verify the installed version/enabled state, and use a fresh project conversation for skill discovery.

Working source edits do not alter an immutable export or an installed cache. Export/install again after committing a new version. Keep previous exports for rollback if needed; routine updates do not delete source directories, junctions, historical caches or unrelated Codex state. Existing chats may have already loaded old instructions.

If migrating from the old source-junction installation, redirect the marketplace entry to the clean export. Do not continue copying the working repository. Any legacy junction or cache remains local and must not be distributed. Cleanup, if requested, must inspect the exact path and link target first.

The optional global project navigation and project-owned knowledge are independent of plugin upgrades. Do not reset `repository-memory/projects.json`, local bindings, global `AGENTS.md` or native Codex memories during an update.

## Uninstall

Only when the user requests uninstall:

```powershell
codex plugin remove init-repository-knowledge@personal --json
codex plugin list --marketplace personal --available --json
```

The marketplace may still advertise the uninstalled plugin. If the user also requests removing that entry, edit only its `init-repository-knowledge` item and preserve other plugins. Removing installation state does not authorize deleting the source repository, exported packages, project knowledge or private bindings. Inspect the CLI result and actual paths before any separately authorized cleanup.

If installation fails, retain the error locally and diagnose only the affected operation; do not delete unrelated Codex temporary state as a retry mechanism.
