# No-Runtime Memory Initialization

Use this fallback when Python 3.9+ is unavailable. The PowerShell entrypoint delegates to Python and cannot replace this manual path.

Apply [privacy-boundaries.md](privacy-boundaries.md) manually: separate private bindings and credentials before copying user guidance, record command names without secret-bearing bodies, and protect local bindings, writer locks and historical backups with `.gitignore` after checking they are not already tracked. State that the automatic credential and publication checks were not run.

## Required Layout

- `AGENTS.md`
- `docs/README.md`
- `docs/MAINTENANCE.md`
- `docs/ARCHITECTURE.md`
- `docs/design-docs/index.md`
- `docs/design-docs/core-beliefs.md`
- `docs/exec-plans/active/README.md`
- `docs/exec-plans/completed/README.md`
- `docs/exec-plans/tech-debt-tracker.md`
- `docs/generated/repository-map.md`
- `docs/generated/repository-understanding.md`
- `docs/generated/understanding-tasks.md`
- `docs/generated/understanding-tasks.json`
- `docs/generated/code-understanding.md`
- `docs/generated/memory-index.json`
- `docs/generated/dependency-map.md`
- `docs/generated/db-schema.md`
- `docs/product-specs/initial-request.md`
- `docs/product-specs/PRD.md`
- `docs/product-specs/index.md`
- `docs/product-specs/new-user-onboarding.md`
- `docs/branches/INDEX.md`
- `docs/branches/unversioned.md` or `docs/branches/<current-branch>.md`
- `docs/references/README.md`
- `docs/references/design-system-reference-llms.txt`
- `docs/references/nixpacks-llms.txt`
- `docs/references/uv-llms.txt`
- `docs/DESIGN.md`
- `docs/FRONTEND.md`
- `docs/PLANS.md`
- `docs/PRODUCT_SENSE.md`
- `docs/QUALITY_SCORE.md`
- `docs/RELIABILITY.md`
- `docs/SECURITY.md`
- `docs/changes/README.md`
- `docs/changes/INDEX.md`
- `docs/changes/CURRENT.md`
- `docs/changes/by-area/README.md`
- `docs/changes/by-branch/README.md`

## Discovery Steps

1. List top-level files and directories.
2. Locate dependency manifests: `package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, `pom.xml`, `build.gradle`, `requirements.txt`.
3. Locate likely entrypoints: `src/main.*`, `src/index.*`, `main.py`, `app.py`, `manage.py`, `main.go`, `cmd/main.go`, `Dockerfile`, `*Application.java`, `*Application.kt`.
4. Locate original requirements: `README.md`, `PRD.md`, `PRODUCT.md`, `REQUIREMENTS.md`, `SPEC.md`, `DESIGN.md`, `ROADMAP.md`, `requirements/`, `specs/`.
5. Read `references/code-change-constraints.md` only as comparison material. If the existing human-authored `AGENTS.md` does not already cover equivalent code-change constraints, convert its numbered source headings into `###` subsections and write it into the generated block under `## Code Change Constraints`.
6. Do not import `andrej-karpathy-skills.md` from the target repository. Preserve the source file unless the user explicitly requested deletion.
7. If the user provided project goals, domain notes, risk areas, legacy-system constraints, or requested memory focus, write them to `docs/product-specs/initial-request.md`.
8. Write `docs/product-specs/PRD.md` with the original request, product goal, MVP scope, requirements, data assumptions, non-goals, an `## Agent Write-Back Format` section, and an agent expansion rule.
9. Detect the current Git branch when available; otherwise use `unversioned`. Write `docs/branches/INDEX.md` with the text `Schema version: 1`, a matching branch profile with `## Agent Write-Back Format`, and `docs/changes/by-branch/README.md`.
10. Write the repository memory maintenance workflow into the generated `AGENTS.md` block so future code, requirement, architecture, dependency, and command changes trigger memory maintenance without a generated skill.
11. Do not create generated tool scripts. Keep later-session workflow instructions in `AGENTS.md` and memory docs.
12. Write `docs/generated/repository-understanding.md` with project purpose, evidence read, key entrypoints, commands, source boundaries, risk/unknowns, and an agent review rule.
13. Write `docs/generated/understanding-tasks.md` and `docs/generated/understanding-tasks.json` with `schema_version: 1` and the required reading queue for requirements, manifests, entrypoints, core source, tests, and configuration.
14. Write `docs/generated/code-understanding.md` with entrypoint, route, test, persistence, and configuration signals found during lightweight scanning.
15. Write `docs/generated/memory-index.json` with `schema_version: 1`, path, area, role, read priority, confidence, reason, and related-memory-doc records for files found during scanning.
16. Ensure the generated `AGENTS.md` block tells later agents to query memory before editing, update matching memory docs during behavior changes, and record code changes after editing.
17. Write the files in the required layout with concise findings and mark unknowns explicitly.
18. Run `agent-understanding-pass.md` manually: inspect requirements, manifests, entrypoints, source boundaries, branch context, and core modules, then replace placeholders with supported facts.

For provenance or durable operational context, follow `evidence-model.md` and `persistent-context.md` with direct file edits. Keep the optional catalog separate from initializer-owned scaffolding. State which deterministic checks could not run; never fabricate hashes, commit IDs or validation results. Protect private bindings before writing them and keep credential values out of memory.

## AGENTS.md Block

```md
<!-- init-repository-knowledge:start -->
## Repository Memory Rules

- Start by reading `AGENTS.md`, then use `docs/README.md` as the memory repository entry.
- Keep `AGENTS.md` compact. Put durable details in the matching file under `docs/`.
- Read `docs/product-specs/initial-request.md` during memory initialization and requirement changes.
- Read `docs/product-specs/PRD.md` when the task depends on product scope or the user's initialization description.
- Read `docs/branches/INDEX.md` and the current branch profile before branch-specific edits.
- Record every code change in `docs/changes/` and link the record from `docs/changes/INDEX.md`.
- Record branch-specific changes in `docs/changes/by-branch/` and update the matching `docs/branches/<branch>.md`.
- Before changing code, check `docs/changes/INDEX.md` and recent same-area records to avoid repeating or reverting prior work.
- When project behavior, requirements, architecture, boundaries, commands, or public contracts change, update the matching memory document in the same task.
- State assumptions before coding. If requirements conflict or remain unclear, stop and name the uncertainty.
- Prefer the smallest local change that solves the request. Do not add speculative abstractions or unrelated cleanup.
- Touch only files required by the task. Clean up only artifacts introduced by the current change.
- Define verification before implementation and run the relevant checks before claiming completion.

## Repository Memory Maintenance Workflow

- This `AGENTS.md` block is the repository-level maintenance workflow. Do not require a generated repository-level skill for memory upkeep.
- Before changing code, read `docs/generated/memory-index.json` and collect the memory docs listed for the target files or area.
- Read the current branch profile under `docs/branches/` and recent records under `docs/changes/by-branch/` when they exist.
- Read recent records for the same code area under `docs/changes/by-area/` when they exist.
- Read `docs/generated/code-understanding.md` for entrypoint, route, test, persistence, configuration, code style, and change-history anchors.
- After code changes, update `docs/changes/CURRENT.md`, append a newest-first row to `docs/changes/INDEX.md`, and update the matching `docs/changes/by-area/*.md` and `docs/changes/by-branch/*.md` files.
- When memory structure or generated docs change, inspect `AGENTS.md`, `docs/README.md`, `docs/generated/repository-understanding.md`, `docs/generated/understanding-tasks.json`, `docs/generated/memory-index.json`, `docs/branches/INDEX.md`, and `docs/changes/INDEX.md`.
- Inspect `docs/changes/CURRENT.md`, `docs/changes/INDEX.md`, the matching `docs/changes/by-area/*.md` entry, and the matching `docs/changes/by-branch/*.md` entry before claiming completion.

## Code Change Constraints

Insert the formatted rules from `references/code-change-constraints.md` here only when the existing human-authored `AGENTS.md` does not already cover equivalent rules. Use `###` subsections, keep the original meaning, and do not duplicate existing rules.
<!-- init-repository-knowledge:end -->
```

## Minimum File Content

Every generated file must include:

- Title
- `Generated by init-repository-knowledge.`
- Current known facts
- Maintenance rule for when to update the file

For `docs/changes/INDEX.md`, use this table:

```md
# Change Index

Generated by init-repository-knowledge.

| Date | Area | Summary | Record | Verification |
| --- | --- | --- | --- | --- |
| init | repository-memory | Initialized memory repository | `docs/changes/CURRENT.md` | file generation |
```

For `docs/generated/repository-understanding.md`, use these sections:

```md
# Repository Understanding

Generated by init-repository-knowledge.

## Project Purpose

## Evidence Read

## Key Entrypoints

## Commands

## Source Boundaries

## Risk and Unknowns

## Agent Review Rule

Replace generated guesses with facts after reading the evidence files. Keep unknown facts explicit instead of inventing details.
```

For `docs/generated/code-understanding.md`, use these sections:

```md
# Code Understanding Map

Generated by init-repository-knowledge.

## Entrypoint Signals

## API and Route Signals

## Test Signals

## Persistence Signals

## Configuration Signals

## Maintenance Rule

Update this file when entrypoints, routes, public handlers, test locations, persistence files, or runtime configuration change.
```

For `docs/generated/memory-index.json`, use this minimum shape:

```json
{
  "generated_by": "init-repository-knowledge",
  "generated_marker": "Generated by init-repository-knowledge",
  "docs_dir": "docs",
  "required_entrypoints": [
    "AGENTS.md",
    "docs/README.md",
    "docs/changes/INDEX.md",
    "docs/generated/repository-understanding.md",
    "docs/generated/memory-index.json"
  ],
  "areas": [],
  "records": []
}
```

No generated helper script directory is required.
