<div align="center">

# Init Repository Knowledge

**Codex plugin · Version [0.5.5](.codex-plugin/plugin.json)**

[中文说明](README.zh.md) · [Install](CODEX_PLUGIN_INSTALL.md) · [Update & uninstall](CODEX_PLUGIN_UPDATE_UNINSTALL.md) · [Validation history](tests/VALIDATION.md)

</div>

The `init-repository-memory` skill helps Codex resume work across sessions. It links project requirements, source revisions, evidence and change records through the project's `AGENTS.md`. One project can refer to multiple Git repositories.

## Quick start

Clone the source repository and follow the [installation guide](CODEX_PLUGIN_INSTALL.md) to export a reviewed commit and install the **Init Repository Knowledge** plugin. Its marketplace ID is `init-repository-knowledge`.

```bash
git clone https://github.com/Fanxj9/init-repository-knowledge.git
cd init-repository-knowledge
```

Open a new Codex conversation in **the project you want to document**. Invoke the skill by its name.

```text
$init-repository-memory Initialize memory for this project. Preserve existing docs and record how to run the tests.
```

Start with `AGENTS.md` and the generated `docs/README.md`. If the project already has its own `docs/`, open `docs/repository-memory/README.md` instead.

## Deployment evidence in 0.5.5

Both `manage_knowledge.py check` and `query_repository_memory.py` validate the evidence behind a deployment record. If you only have source commits, simulated tests or observations from another environment, report the target deployment as `unknown`.

| Status | Evidence required |
| --- | --- |
| `observed` | Runtime evidence from the target environment, the deployed artifact and the observation time |
| `not-deployed` | Runtime evidence confirming absence in the target environment |
| `unknown` | Use when the available evidence cannot establish either conclusion |

Both commands exit with code `1` for an unsupported `not-deployed` record and leave the file intact. During authorized maintenance, record the previous assertion in the change ledger before correcting it to `unknown`. [Evidence model](skills/init-repository-memory/references/evidence-model.md)

<details>
<summary>Previous plugin changes</summary>

- **0.5.4** — `recall_account.py` writes one JSON object to stdout on success and sends its identity reminder to stderr. PowerShell and Python can parse stdout directly. [Account recall](skills/init-repository-memory/references/persistent-context.md)
- **0.5.3** — The command index records package script names. Credential checks cover guidance, generated docs, change records and catalogs. Reviewed exports keep Git metadata, IDE files and ignored caches out of the installed plugin. [Release checks](PUBLIC_RELEASE.md) · [Privacy boundaries](skills/init-repository-memory/references/privacy-boundaries.md)

</details>

## Complete cross-repository work from one project entrypoint

Remember project locations and scoped service/account references once, then recall them in later sessions. An optional core ontology connects sources, Git snapshots, services/environments/deployments, business scenarios and individual claims to the existing change ledger. Current source drift fails validation; local source state never implies production deployment. Unknown, conflicted, historical and simulated facts stay explicit.

Start each project session from its own `AGENTS.md` and knowledge entrypoint. Keep code locations, service/account scope and history in that project, reusing its existing evidence registry. A global `projects.json` is only optional navigation when no project is selected; local startup works without it. Mentioning another project or opening shared source code must not switch context. An explicitly requested target can be selected with `recall --project <id>`.

For a business task spanning several repositories, resolve components from project knowledge, complete their changes and checks in the same conversation, and record the combined outcome in the project's ledger. Connect substantive corrections to their observed cause, repaired knowledge or workflow, and behavioral acceptance evidence.

- [Cross-repository execution and feedback regression](skills/init-repository-memory/references/project-workflow.md)
- [Persistent context and local accounts](skills/init-repository-memory/references/persistent-context.md)
- [Evidence model, schema and commands](skills/init-repository-memory/references/evidence-model.md)
- [Research: OpenAI, Anthropic and code-knowledge tools](skills/init-repository-memory/references/solution-research.md)
- [Whole-project evidence coverage](skills/init-repository-memory/references/project-evidence-checklist.md)

The core uses the Python standard library, Markdown and JSON. Reuse the project's existing evidence registry and manual edits. For a project that needs a new registry, `manage_knowledge.py --root <project-root> init` creates the optional `knowledge/catalog.json` under the memory directory. Store private connection details and credential references locally in `.repository-memory-local/bindings.json`.

## Why Teams Use It

| Before | After |
| --- | --- |
| Each new session re-discovers entrypoints, commands, and risky modules | Repository memory points agents to the right places first |
| Historical docs exist, but are hard to connect to current code | Generated maps connect code structure, docs, tests, config, and change history |
| Important edits are hard to trace later | `<memory-docs-dir>/changes/` records what changed, when, and in which area |
| `AGENTS.md` grows into a noisy checklist | `AGENTS.md` stays short and hands off deeper context to structured docs |

## Best Fit

- Repositories that Codex will edit repeatedly
- Legacy or high-risk systems where existing behavior matters
- Projects with historical docs that should remain discoverable
- Teams that want agent work grounded in project facts instead of fresh guesswork

## What You Get

The standard profile creates these main entrypoints under the selected memory directory.

```text
AGENTS.md
<memory-docs-dir>/
  README.md
  ARCHITECTURE.md
  MAINTENANCE.md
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
    by-area/
      README.md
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

- `MAINTENANCE.md` explains how to keep source evidence and project knowledge current.
- `repository-map.md` surfaces repository memory, historical docs, and project signals.
- `repository-understanding.md` turns raw scan signals into a project-purpose, evidence, boundary, command, and risk summary for later agent review.
- `understanding-tasks.md` and `understanding-tasks.json` list the files agents must read before replacing generated guesses with supported facts.
- `code-understanding.md` captures entrypoints, APIs, tests, persistence, config, and style signals that matter before editing.
- `memory-index.json` connects code paths and areas to the memory docs agents should read first, with `schema_version`, priority, confidence, and reason fields.
- `product-specs/PRD.md` preserves the user's project description as a PRD draft for later model refinement.
- `branches/` keeps branch-specific memory profiles; query and record scripts use the current Git branch, or `unversioned` when Git is unavailable.
- `changes/` keeps a repository-owned edit ledger instead of relying on session memory alone.
- `AGENTS.md` carries the later-session rules: read indexed memory before editing, update matching memory docs during behavior changes, and record code changes after editing.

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

Run these commands from the plugin source checkout. Replace `../my-project` with the target project's path. The initializer prepares the files and reading queue. Codex then reviews the evidence and completes the project-specific sections.

Python:

```bash
python -B -X utf8 skills/init-repository-memory/scripts/init_memory_repository.py --root ../my-project
```

PowerShell:

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File skills/init-repository-memory/scripts/init_memory_repository.ps1 -Root ../my-project
```

Preview without writing:

```bash
python -B -X utf8 skills/init-repository-memory/scripts/init_memory_repository.py --root ../my-project --dry-run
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
python -B -X utf8 skills/init-repository-memory/scripts/init_memory_repository.py --root ../my-project --user-request "Preserve invoice behavior and document payment flows."
```

```bash
python -B -X utf8 skills/init-repository-memory/scripts/init_memory_repository.py --root ../my-project --user-request-file memory-goal.md
```

```bash
python -B -X utf8 skills/init-repository-memory/scripts/init_memory_repository.py --root ../my-project --profile minimal --dry-run
```

For subsequent edits, follow the generated `AGENTS.md`. Read `generated/memory-index.json` and recent changes first, then update the relevant documents and `changes/` under the selected memory directory.

</details>

## Install And Lifecycle

- For installation, ask Codex to read [CODEX_PLUGIN_INSTALL.md](CODEX_PLUGIN_INSTALL.md).
- For updates or uninstall, ask Codex to read [CODEX_PLUGIN_UPDATE_UNINSTALL.md](CODEX_PLUGIN_UPDATE_UNINSTALL.md).
- The generated `AGENTS.md` block is the runtime entrypoint for later sessions; it points agents to the required memory docs and change-record files.

## Development Verification

Version **0.5.5** passed 94 unit tests, all 3 Codex scenarios and 7 deployment checks on synthetic inputs. The scenarios cover a two-repository change that preserves manual edits and records both revisions, account selection when another project is mentioned, and a handoff with missing deployment evidence. [Validation history](tests/VALIDATION.md)

The optional model evaluations require Python 3.11+, Git, an authenticated Codex CLI and `skill-up`. On Windows they use Git Bash. [Run the evaluations](skills/init-repository-memory/evals/README.md)

<details>
<summary>Run the repository tests</summary>

Windows wrapper:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tests\run_unittest_clean.ps1
```

Direct unittest:

```bash
python -B -X utf8 -m unittest discover -s tests
```

</details>

## Sources

- OpenAI Harness Engineering: https://openai.com/index/harness-engineering
- Codex plugin authoring docs: https://developers.openai.com/codex/plugins/build
