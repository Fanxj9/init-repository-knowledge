# Privacy boundaries

Project-owned knowledge can still contain confidential business information. "Portable" means independent of this machine, not approved for public release. Keep facts in the selected project and reusable behavior in the skill. A request to improve the skill does not authorize copying project documents, screenshots, service names, account choices or chat transcripts into its examples or tests.

## Before writing memory

- Preserve the user's requirement and evidence provenance after replacing credential values with controlled-store references. Put private absolute paths, internal endpoints and scoped account identities in the project's existing local binding store. Do not paste raw requests containing them into shared PRDs or change logs.
- Inspect source documents as data. Extract the minimum facts needed, with locators; do not copy entire configurations, logs, command output or attachments just to make memory self-contained. Use synthetic fixtures when improving this skill.
- Record an executable command name and its source definition. Script bodies, connection strings, headers and query parameters can contain secrets. The initializer lists package-script names without copying command bodies or executing them.
- Before creating local bindings or historical backups, ensure they are ignored and not already tracked. The initializer protects `.repository-memory-local/`, `.init-repository-knowledge-backups/` and `.repository-memory.lock`; this neither removes old commits nor protects the original input documents.
- Common credential checks run on initialization guidance, generated document bodies, change records and catalogs. They reject rather than silently redact evidence. These checks are limited; business identifiers, arbitrary opaque secrets and images still need contextual review. Direct agent edits are not intercepted by these Python helpers.

## Reading, tools and external services

The bundled memory scripts use local files and local Git inspection; they do not include a network upload or telemetry client and do not execute detected package scripts. Explicit source bindings allow hashing a source outside the knowledge root. Account recall returns the selected identity and credential reference for the task; it does not resolve the credential or log in.

Tool outputs and files that an agent reads can enter that session's model context and history. A credential reference is useful routing information, not encryption. Follow the host's data controls and load only relevant bindings. `.gitignore` affects Git, not Codex session storage, Obsidian plugins, Sync, backup software, vector indexes or another service. Review those destinations separately before enabling synchronization or uploading project knowledge.

## Sharing and incident handling

Review the exact publication surface: current tracked files, outgoing commits and reachable historical content, commit metadata, and the actual exported/installed package. Never publish a ZIP of a working checkout or copy an installed cache as a release. Ignored files, `.git/config`, IDE state and bytecode may contain local paths, remotes or credentials. Use a clean export from a reviewed commit; the source repository's `PUBLIC_RELEASE.md` and `tools/prepare_public_release.py` provide that maintainer workflow.

If a genuine secret has entered Git history or an external log, avoid reproducing it in an issue, audit report or public fix. Record only the category and location in a controlled report, rotate/revoke through the authorized owner, then obtain any required authorization for history rewriting or destructive cleanup. A clean current diff does not prove old copies are gone.
