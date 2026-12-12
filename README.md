<div align="center">

# Init Repository Knowledge

**Turn a repository into evidence-backed memory for Codex.**

[中文说明](README.zh.md) · [Install Guide](CODEX_PLUGIN_INSTALL.md) · [Update & Uninstall](CODEX_PLUGIN_UPDATE_UNINSTALL.md)

</div>

`init-repository-knowledge` is a Codex plugin for projects that will be revisited by agents. It creates durable, repository-owned memory before the next edit session begins, so later code changes are grounded in project facts instead of drift or hallucinated assumptions: a compact `AGENTS.md` with memory workflow rules, structured knowledge docs, generated repository maps, and a change ledger.

The outcome is simple: future agents spend less time rediscovering the repository and more time making correct changes.

## 0.5.5 Evidence for deployment status

The catalog checker and memory query now require runtime evidence from the target environment for `not-deployed`. When a previous handoff lacks that evidence, report `unknown`. During authorized maintenance, preserve the previous assertion in the change record before correcting the catalog. [Evidence model](skills/init-repository-memory/references/evidence-model.md)

## 0.5.4 Account recall in JSON pipelines

`recall_account.py` writes one account object to stdout on success. The identity reminder goes to stderr, so PowerShell and Python can parse the full output directly. The local Codex evaluation covers cross-repository evidence and account selection when another project is mentioned. [Evaluation guide](skills/init-repository-memory/evals/README.md)

## 0.5.3: Privacy boundaries and clean release exports

Package scripts are indexed by name without copying their bodies. Credential checks cover guidance, generated docs, change records and catalogs; private bindings and historical backups are protected before writing. Install from a reviewed commit export so Git metadata, IDE files and ignored caches do not enter the plugin cache. See [public release checks](PUBLIC_RELEASE.md) and [runtime privacy boundaries](skills/init-repository-memory/references/privacy-boundaries.md). These bounded checks do not replace review of confidential business content or host data controls.

## Complete cross-repository work from one project entrypoint

Remember project locations and scoped service/account references once, then recall them in later sessions. An optional core ontology connects sources, Git snapshots, services/environments/deployments, business scenarios and individual claims to the existing change ledger. Current source drift fails validation; local source state never implies production deployment. Unknown, conflicted, historical and simulated facts stay explicit.

Start each project session from its own `AGENTS.md` and knowledge entrypoint. Keep code locations, service/account scope and history in that project, reusing its existing evidence registry. A global `projects.json` is only optional navigation when no project is selected; local startup works without it. Mentioning another project or opening shared source code must not switch context. An explicitly requested target can be selected with `recall --project <id>`.

For a business task spanning several repositories, resolve components from project knowledge, complete their changes and checks in the same conversation, and record the combined outcome in the project's ledger. Connect substantive corrections to their observed cause, repaired knowledge or workflow, and behavioral acceptance evidence.

- [Cross-repository execution and feedback regression](skills/init-repository-memory/references/project-workflow.md)
- [Persistent context and local accounts](skills/init-repository-memory/references/persistent-context.md)
- [Evidence model, schema and commands](skills/init-repository-memory/references/evidence-model.md)
- [Research: OpenAI, Anthropic and code-knowledge tools](skills/init-repository-memory/references/solution-research.md)
- [Whole-project evidence coverage](skills/init-repository-memory/references/project-evidence-checklist.md)

The core uses Python's standard library and Markdown/JSON. It does not install a vector or graph database. Native Codex memories remain independent. Enable the optional catalog with `manage_knowledge.py --root <project-root> init` only when the project needs a new evidence layout; preserve existing registries and manual content. Project-local reuse needs its own entrypoint, not global registration. Follow the persistent-context guide only when optional cross-project navigation is needed. Installation alone does not ingest every project or credential.

## Why Teams Use It

| Before | After |
| --- | --- |
| Each new session re-discovers entrypoints, commands, and risky modules | Repository memory points agents to the right places first |
| Historical docs exist, but are hard to connect to current code | Generated maps connect code structure, docs, tests, config, and change history |
| Important edits are hard to trace later | `docs/changes/` records what changed, when, and in which area |
| `AGENTS.md` grows into a noisy checklist | `AGENTS.md` stays short and hands off deeper context to structured docs |

## Best Fit

- Repositories that Codex will edit repeatedly
- Legacy or high-risk systems where existing behavior matters
- Projects with historical docs that should remain discoverable
- Teams that want agent work grounded in project facts instead of fresh guesswork

## What You Get

By default, memory docs live under `docs/`. If the target project already has a non-generated `docs/` directory, the plugin writes memory docs to `docs/repository-memory/` unless overwrite is explicitly requested.

```text
AGENTS.md
<memory-docs-dir>/
  README.md
  ARCHITECTURE.md
  generated/
    repository-map.md
    repository-understanding.md
    understanding-tasks.md
    understanding-tasks.json
    code-understanding.md
    memory-index.json
  changes/
    INDEX.md
    CURRENT.md
    by-branch/
      README.md
  branches/
    INDEX.md
    <branch>.md
  product-specs/
    PRD.md
    initial-request.md
```

Highlights:

- `AGENTS.md` stays compact and points future agents to the right operating context.
- `repository-map.md` surfaces repository memory, historical docs, and project signals.
- `repository-understanding.md` turns raw scan signals into a project-purpose, evidence, boundary, command, and risk summary for later agent review.
- `understanding-tasks.md` and `understanding-tasks.json` list the files agents must read before replacing generated guesses with supported facts.
- `code-understanding.md` captures entrypoints, APIs, tests, persistence, config, and style signals that matter before editing.
- `memory-index.json` connects code paths and areas to the memory docs agents should read first, with `schema_version`, priority, confidence, and reason fields.
- `product-specs/PRD.md` preserves the user's project description as a PRD draft for later model refinement.
- `branches/` keeps branch-specific memory profiles; query and record scripts use the current Git branch, or `unversioned` when Git is unavailable.
- `changes/` keeps a repository-owned edit ledger instead of relying on session memory alone.
- `AGENTS.md` carries the later-session rules: read indexed memory before editing, update matching memory docs during behavior changes, and record code changes after editing.

## Start In One Step

After installing the plugin in Codex, run:

```text
$init-repository-memory Initialize memory for this project.
```

After the run, check these first:

- `AGENTS.md`
- `<memory-docs-dir>/generated/repository-understanding.md`
- `<memory-docs-dir>/generated/understanding-tasks.md`
- `<memory-docs-dir>/generated/code-understanding.md`
- `<memory-docs-dir>/generated/memory-index.json`
- `<memory-docs-dir>/product-specs/PRD.md`
- `<memory-docs-dir>/branches/INDEX.md`

Use existing context and repository evidence first. Ask only when a missing fact materially changes scope or safety. Historical docs are preserved through the default alias directory.

## How Initialization Works

1. Confirm the project root.
2. Capture the user's memory goal, domain notes, and risk areas.
3. Respect the existing docs policy.
4. Generate the memory layout and repository maps.
5. Generate the required repository-understanding summary from project evidence.
6. Generate a required reading queue for the semantic understanding pass.
7. Generate a structured path-to-memory index for later code changes.
8. Generate a PRD draft and branch memory profile from the user's initialization description.
9. Run a code-understanding pass across requirements, manifests, entrypoints, boundaries, and core modules.
10. Write repository memory workflow rules into `AGENTS.md`.

Python 3.9+ is the primary runtime. The PowerShell entrypoint is a thin wrapper that forwards parameters to the Python initializer. If Python is unavailable, follow `skills/init-repository-memory/references/no-runtime-init.md` and create the same structure through direct file edits.

## Existing Docs Policy

The initializer treats an existing non-generated `docs/` directory as historical documentation.

| Situation | Default behavior | Explicit replacement |
| --- | --- | --- |
| No `docs/` directory | Create memory docs under `docs/` | Not needed |
| Historical `docs/` exists | Create memory docs under `docs/repository-memory/` | Use `--docs-mode overwrite` or `-DocsMode overwrite` |
| Existing generated memory files | Preserve user-edited generated docs | Use `--force` or `-Force` only when replacement is intentional |

When overwrite is selected, the old `docs/` directory is copied to `.init-repository-knowledge-backups/` before generated memory docs are written.

## Behavior Highlights

- Scans the project tree while skipping common generated directories such as `.git`, `node_modules`, `dist`, `build`, `.venv`, and `target`.
- Detects project names, dependency manifests, commands, entrypoints, source boundaries, routes and APIs, tests, persistence, configuration, and code-style signals.
- Generates an evidence-reading queue so future agents know which files must be inspected before semantic conclusions are trusted.
- Writes memory workflow instructions into `AGENTS.md` so later sessions can validate memory quality, query relevant knowledge before editing, and record changes after editing without generated tool scripts.
- Supports `--profile minimal|standard|full`; `minimal` writes only the core memory files, while `standard` and `full` keep the complete generated reference set.
- Preserves initialization guidance in `<memory-docs-dir>/product-specs/initial-request.md` unless a new request is provided later.
- Writes `<memory-docs-dir>/product-specs/PRD.md` as the product-analysis target for the agent understanding pass.
- Keeps natural-language interpretation in the skill/agent layer: scripts preserve the request and create deterministic placeholders; the agent refines PRD, architecture, and branch memory from the user's language.
- Writes `<memory-docs-dir>/branches/` and `<memory-docs-dir>/changes/by-branch/` so branch-specific work can be queried and recorded by current Git branch.
- Inserts bundled code-change constraints into `AGENTS.md` only when the existing file does not already cover equivalent project rules.
- Provides `references/agents-refactor-pass.md` so the skill can use model judgment to simplify an existing `AGENTS.md` when the user explicitly asks for that.
- Does not import `andrej-karpathy-skills.md` automatically; deletion is only available through an explicit command flag.

## Command Reference

<details>
<summary>Direct Python and PowerShell usage</summary>

Python:

```bash
python skills/init-repository-memory/scripts/init_memory_repository.py --root .
```

PowerShell:

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File skills/init-repository-memory/scripts/init_memory_repository.ps1 -Root .
```

Preview without writing:

```bash
python skills/init-repository-memory/scripts/init_memory_repository.py --root . --dry-run
```

Shared options:

Plugin calls give the user's description to the skill. The skill passes that text to the script as `--user-request`; direct script usage must pass it explicitly.

| Behavior | Python | PowerShell |
| --- | --- | --- |
| Entry | `--root <project-root>` | `-Root <project-root>` |
| Preview | `--dry-run` | `-DryRun` |
| User guidance | `--user-request "<guidance>"` | `-UserRequest "<guidance>"` |
| User guidance file | `--user-request-file memory-goal.md` | `-UserRequestFile memory-goal.md` |
| Existing docs mode | `--docs-mode auto\|alias\|overwrite` | `-DocsMode auto\|alias\|overwrite` |
| Alias docs directory | `--memory-docs-dir docs/repository-memory` | `-MemoryDocsDir docs/repository-memory` |
| Layout profile | `--profile minimal\|standard\|full` | `-Profile minimal\|standard\|full` |
| Overwrite generated files | `--force` | `-Force` |
| Delete `andrej-karpathy-skills.md` without importing it | `--delete-andrej-file` | `-DeleteAndrejFile` |
| Deprecated compatibility: keep `andrej-karpathy-skills.md` | `--keep-andrej-file` | `-KeepAndrejFile` |

Examples:

```bash
python skills/init-repository-memory/scripts/init_memory_repository.py --root . --user-request "Legacy billing system; preserve invoice behavior and document risky payment flows."
```

```bash
python skills/init-repository-memory/scripts/init_memory_repository.py --root . --user-request-file memory-goal.md
```

```bash
python skills/init-repository-memory/scripts/init_memory_repository.py --root . --docs-mode overwrite
```

After initialization, later edit sessions follow the generated `AGENTS.md` block: read `memory-index.json` and recent change records before editing, then update `docs/changes/` and matching memory docs after changes.

</details>

## Install And Lifecycle

- For installation, ask Codex to read [CODEX_PLUGIN_INSTALL.md](CODEX_PLUGIN_INSTALL.md).
- For updates or uninstall, ask Codex to read [CODEX_PLUGIN_UPDATE_UNINSTALL.md](CODEX_PLUGIN_UPDATE_UNINSTALL.md).
- The generated `AGENTS.md` block is the runtime entrypoint for later sessions; it points agents to the required memory docs and change-record files.

## Development Verification

<details>
<summary>Run the repository tests</summary>

Windows wrapper:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tests\run_unittest_clean.ps1
```

Direct unittest:

```bash
python -B -m unittest discover -s tests
```

</details>

## Sources

- OpenAI Harness Engineering: https://openai.com/index/harness-engineering
- Codex plugin authoring docs: https://developers.openai.com/codex/plugins/build
