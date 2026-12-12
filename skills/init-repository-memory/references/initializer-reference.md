# Initializer Reference

Use this reference after reading `SKILL.md` when exact parameters, script responsibilities, generated files, or memory rules are needed.

## Parameter Mapping

Plugin calls do not pass script arguments automatically. Translate user wording before running the initializer.

| User intent | Python | PowerShell |
| --- | --- | --- |
| Target path | `--root <project-root>` | `-Root <project-root>` |
| Preview or dry run | `--dry-run` | `-DryRun` |
| User guidance | `--user-request "<text>"` | `-UserRequest "<text>"` |
| Long guidance file | `--user-request-file <file>` | `-UserRequestFile <file>` |
| Existing docs policy | `--docs-mode auto|alias|overwrite` | `-DocsMode auto|alias|overwrite` |
| Custom memory docs directory | `--memory-docs-dir <relative-dir>` | `-MemoryDocsDir <relative-dir>` |
| Layout profile | `--profile minimal|standard|full` | `-Profile minimal|standard|full` |
| Replace generated memory files | `--force` | `-Force` |
| Delete `andrej-karpathy-skills.md` | `--delete-andrej-file` | `-DeleteAndrejFile` |
| Deprecated compatibility | `--keep-andrej-file` | `-KeepAndrejFile` |

Rules:

- Use `--profile minimal` only when the user asks for a smaller core memory repository.
- Use `--docs-mode overwrite` only when the user explicitly chooses replacement; the initializer backs up old `docs/` first.
- Use `--force` only when the user explicitly wants generated memory files replaced.
- Keeping `andrej-karpathy-skills.md` is the default. Delete it only with explicit user wording.

## Script Inventory

Keep these scripts because they handle deterministic repository memory work that should not be delegated to free-form model text.

| Script | Responsibility |
| --- | --- |
| `init_memory_repository.py` | Main initializer, safe writes, docs policy, AGENTS.md workflow rules, tool copy, and next-step guidance |
| `init_memory_repository.ps1` | Windows parameter wrapper that delegates to Python |
| `memory_scanner.py` | Tree scanning, project name, commands, requirements, entrypoints, boundaries, and style signals |
| `memory_templates.py` | Generated memory file templates, manual workflows, and generated AGENTS block |
| `memory_map_signals.py` | Repository map, memory signals, historical docs signals, and symbol signals |
| `understanding_tasks.py` | Required evidence-reading tasks for the agent understanding pass |
| `code_understanding.py` | Entry, route/API, test, persistence, configuration, and code-style signals |
| `memory_index.py` | Path-to-memory index, roles, read priority, confidence, and area records |
| `branch_memory.py` | Git branch detection and branch memory path helpers |
| `memory_schema.py` | Shared memory schema version |
| `query_repository_memory.py` | Development helper for checking memory query behavior |
| `record_repository_change.py` | Development helper for checking change-record behavior |
| `validate_repository_memory.py` | Development helper for checking memory quality validation |

Do not move product strategy, MVP decisions, target users, architecture choices, or feature branch planning into scripts. Those belong in `agent-understanding-pass.md` and the agent's edits to PRD, architecture, and branch memory.

## Generated Output Checks

After initialization and the agent understanding pass, inspect these files when present:

- `AGENTS.md`
- `<memory-docs-dir>/README.md`
- `<memory-docs-dir>/ARCHITECTURE.md`
- `<memory-docs-dir>/generated/repository-map.md`
- `<memory-docs-dir>/generated/repository-understanding.md`
- `<memory-docs-dir>/generated/understanding-tasks.md`
- `<memory-docs-dir>/generated/understanding-tasks.json`
- `<memory-docs-dir>/generated/code-understanding.md`
- `<memory-docs-dir>/generated/memory-index.json`
- `<memory-docs-dir>/generated/dependency-map.md`
- `<memory-docs-dir>/generated/db-schema.md`
- `<memory-docs-dir>/product-specs/initial-request.md`
- `<memory-docs-dir>/product-specs/PRD.md`
- `<memory-docs-dir>/product-specs/index.md`
- `<memory-docs-dir>/product-specs/new-user-onboarding.md`
- `<memory-docs-dir>/branches/INDEX.md`
- `<memory-docs-dir>/branches/<current-branch>.md` or `<memory-docs-dir>/branches/unversioned.md`
- `<memory-docs-dir>/changes/INDEX.md`
- `<memory-docs-dir>/changes/CURRENT.md`
- `<memory-docs-dir>/changes/by-branch/README.md`

When `--profile minimal` is used, extended references and topical docs such as `FRONTEND.md`, `SECURITY.md`, `RELIABILITY.md`, and `QUALITY_SCORE.md` may be absent until a later task creates them.

## Quality Checks

- `repository-map.md` includes `## Memory Repository Signals` and `## Historical Docs Signals`.
- `repository-understanding.md` includes project purpose, evidence read, key entrypoints, commands, source boundaries, risk/unknowns, and the agent review rule.
- `understanding-tasks.md` and `understanding-tasks.json` list evidence-reading tasks for requirements, manifests, entrypoints, core source, tests, and configuration when those files exist.
- `code-understanding.md` includes entrypoint, route/API, symbol/handler, project structure, test, persistence, configuration, code style, and change-history signals.
- `memory-index.json` maps likely target paths to relevant memory docs with `schema_version`, read priority, confidence, and reason fields.
- `PRD.md` preserves the initialization request and contains MVP scope plus an agent expansion rule.
- `branches/INDEX.md` and the current branch profile exist. If Git is unavailable, `unversioned.md` explains that no Git branch was detected.
- `AGENTS.md` contains exactly one generated marker block.
- Existing human-authored memory files are preserved unless explicit replacement was requested.
- Confirm `AGENTS.md` tells later agents to query memory before editing and record changes after editing.

## Required Memory Rules

- Treat `AGENTS.md` as a compact map, not a full manual.
- Treat `<memory-docs-dir>/README.md` as the memory repository entry.
- Treat `<memory-docs-dir>/` as the repository knowledge source for architecture, product requirements, plans, quality, reliability, security, references, and changes.
- Read `<memory-docs-dir>/product-specs/initial-request.md` when initialization includes a project idea or product description.
- Use `<memory-docs-dir>/product-specs/PRD.md` as the product-analysis target.
- Use `<memory-docs-dir>/branches/INDEX.md` and the current branch profile to keep branch-specific context separate from shared repository context.
- Treat the generated `AGENTS.md` block as the repository-level trigger for later code and requirement changes.
- Read `<memory-docs-dir>/generated/memory-index.json` before later code edits when target files or areas are known.
- Inspect `<memory-docs-dir>/generated/code-understanding.md` before edits to entrypoints, routes, handlers, exported symbols, project structure, tests, persistence, code style, runtime configuration, or related change-history areas.
- Inspect `<memory-docs-dir>/generated/repository-understanding.md` before edits that depend on project purpose, source boundaries, entrypoints, commands, or risk areas.
- Use `<memory-docs-dir>/generated/memory-index.json` to connect target paths to relevant memory docs and area histories.
- Check `<memory-docs-dir>/changes/` before changing code to avoid repeating or undoing prior work.
- Create or update a change record under `<memory-docs-dir>/changes/` for every code or behavior change and link it from `<memory-docs-dir>/changes/INDEX.md`.
- Create or update `<memory-docs-dir>/changes/by-branch/<branch>.md` for every branch-specific code or behavior change.
- Update `<memory-docs-dir>/changes/CURRENT.md`, `<memory-docs-dir>/changes/INDEX.md`, and the matching area and branch change records after code changes.
- Keep memory files synchronized with code behavior.
- Prefer simple, local changes and avoid speculative refactors.
- Verify work with concrete commands or inspections before claiming completion.

## Optional evidence and persistent context

Use `manage_knowledge.py` for immutable source capture and structure/freshness checking; `knowledge_catalog.py` defines the typed model. Reuse an existing project's equivalent evidence registry and checks. `project_registry.py` provides optional navigation to project entrypoints; project-local startup bypasses it, and text mentions or shared code paths cannot override local context. `recall --project <id>` selects an explicit user-requested target. `recall_account.py` selects an existing account within the selected project's bindings by exact service/environment/purpose without resolving secrets. `memory_io.py` supplies shared path, lock, atomic JSON and strict parsing utilities. See `evidence-model.md`, `persistent-context.md` and `project-evidence-checklist.md` for the conditional workflows.

The initializer adds `MAINTENANCE.md`, skips known private/ignored paths, and rejects common literal credentials in initialization guidance and generated document bodies before writing knowledge. It protects local bindings, writer locks and historical backups in `.gitignore`, including without the optional catalog, and refuses already tracked private storage. Package-script definitions remain in their source; only their command names are listed. Preserve the user's purpose while separating private bindings from portable intent. See `privacy-boundaries.md`; this guard is not a complete privacy detector. Existing catalogs are not initializer-owned and remain untouched even under `--force`. Mutating helper commands use a per-root writer lock; inspect interrupted multi-file ledgers before retrying.
