# Agent Understanding Pass

Use this pass after the initializer creates the memory layout. The scripts provide deterministic discovery; the agent is responsible for semantic understanding.

Scripts preserve user language and repository signals; they do not decide product strategy, MVP scope, target users, architecture choices, or branch plans. The agent must perform that model analysis in this pass and write the conclusions into PRD, architecture, and branch memory files.

## Read Order

1. Read `README.md`, original requirement files, and existing docs.
2. Read `docs/product-specs/initial-request.md` when it exists; use it as initialization intent, not as a replacement for code evidence.
3. Read `docs/product-specs/PRD.md` and refine it from the user request when the repository is new or the request describes a new product.
4. Read `docs/branches/INDEX.md` and the current branch profile; use `unversioned` when Git is unavailable.
5. Read `docs/generated/understanding-tasks.md` when it exists; treat it as the required evidence queue.
6. Inspect dependency manifests and build/test commands.
7. Inspect likely entrypoints and top-level source boundaries.
8. Sample core modules in each boundary until responsibilities, data flow, and public contracts are clear.
9. Check recent change records when `docs/changes/` already exists, including `docs/changes/by-branch/`.
10. For multi-service or field-data projects, use [project-evidence-checklist.md](project-evidence-checklist.md) to check coverage across all supplied requirements, repositories and artifacts. Read each component's own applicable instructions/skills before its code or operations.
11. For durable cross-session context and operational identities, use [persistent-context.md](persistent-context.md). For typed source/scenario/claim records, use [evidence-model.md](evidence-model.md). Do not infer production status or data authenticity from a source checkout or a document alone.

## Write Targets

- `docs/ARCHITECTURE.md`: replace guesses with actual runtime boundaries, entrypoints, data flow, and commands.
- `docs/generated/repository-understanding.md`: refine project purpose, evidence read, entrypoints, commands, source boundaries, and risk/unknowns after reading the repository.
- `docs/generated/understanding-tasks.md`: keep the required reading queue accurate when evidence files move or new high-signal files appear.
- `AGENTS.md`: keep the generated repository memory maintenance workflow present in the marked block.
- `docs/generated/code-understanding.md`: refine generated entrypoint, route, test, persistence, and configuration signals from code inspection.
- `docs/product-specs/initial-request.md`: preserve or refine the captured user initialization intent.
- `docs/product-specs/PRD.md`: generate or refine product goal, users, MVP scope, requirements, data assumptions, non-goals, and acceptance criteria from the user description and repository evidence.
- `docs/product-specs/index.md`: summarize detected requirements, user-visible behavior, and missing requirement sources.
- `docs/product-specs/new-user-onboarding.md`: describe first-run setup and activation path when applicable.
- `docs/branches/INDEX.md`: list detected branch profiles and branch reconstruction notes from the initialization request.
- `docs/branches/<branch>.md`: record branch intent, branch-specific assumptions, and recent branch records.
- `docs/generated/dependency-map.md`: add package managers, scripts, important runtime dependencies, and external services.
- `docs/generated/db-schema.md`: summarize persistence only when a database, migrations, ORM schema, or SQL files exist.
- `docs/DESIGN.md`, `docs/FRONTEND.md`, `docs/SECURITY.md`, `docs/RELIABILITY.md`, `docs/QUALITY_SCORE.md`: add concise facts only when supported by code or docs.
- `docs/changes/CURRENT.md`: record initialization actions, assumptions, and verification.
- `docs/changes/by-branch/<branch>.md`: record branch-specific change history when a Git branch or `unversioned` profile is active.

## Required Output Format

Update these sections in place. If a fact is not supported by the request, code, tests, manifests, or docs, write `Unknown` and name the missing evidence.

- PRD: keep `## Source Intent`, then fill `## Product Goal`, `## Users and Jobs`, `## MVP Scope`, `## Functional Requirements`, `## Data and State`, `## Non-Goals`, and `## Agent Write-Back Format`.
- Architecture: fill project purpose, runtime boundaries, entrypoints, commands, data flow, public contracts, risk areas, and `## Agent Write-Back Format`.
- Branch profile: fill branch intent, active task scope, recent branch records, continuation notes, and `## Agent Write-Back Format`.
- Query guidance: when target files are known, use `docs/generated/memory-index.json` and recent `docs/changes/` records to decide what to read before editing.

## Rules

- Mark unknown facts as unknown instead of inventing details.
- For new or empty repositories, use the user's description to draft PRD and architecture assumptions, and mark them as assumptions until code or docs confirm them.
- For existing repositories, distinguish the user's intended behavior, implementation at a source revision, and runtime observations. Each answers a different question; record disagreement rather than imposing one universal evidence ranking.
- Do not create Git branches during memory initialization. Record suggested branch profiles only.
- Prefer concise bullets and stable file links.
- Do not preserve script-generated placeholder text when code inspection provides a better fact.
- Keep generated repository maps factual; put interpretation in architecture, product, quality, reliability, and security docs.
- Do not create broad plans or refactors during memory initialization.
