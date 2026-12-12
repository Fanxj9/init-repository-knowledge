# AGENTS.md Refactor Pass

Use this pass only when the user explicitly asks to optimize, restructure, deduplicate, or simplify an existing `AGENTS.md` during repository memory initialization or refresh.

The initializer script must not call a model and must not rewrite human-authored project rules. This pass is the agent-owned semantic step for reading the current file and editing it with model judgment.

## Read Order

1. Read `AGENTS.md`.
2. Read `<memory-docs-dir>/README.md`.
3. Read `<memory-docs-dir>/generated/repository-understanding.md` when it exists.
4. Read `<memory-docs-dir>/generated/memory-index.json` when it exists.
5. Read `skills/init-repository-memory/references/code-change-constraints.md` from the plugin source only as comparison material.

## Rewrite Rules

- Keep project-specific facts, safety rules, commands, and repository-specific constraints.
- Keep exactly one `<!-- init-repository-knowledge:start -->` to `<!-- init-repository-knowledge:end -->` block.
- Keep the plugin block focused on repository memory entry rules.
- If existing human-authored sections already cover code-change constraints, do not repeat the bundled constraint text in the plugin block.
- Move long-lived details to the matching memory document under `<memory-docs-dir>/` when the content is too detailed for `AGENTS.md`.
- Preserve stricter project-specific rules over generic plugin rules.
- Do not delete user-authored rules merely because they overlap. Merge them into a shorter project-specific form.
- Do not change application behavior, code, tests, hooks, or memory docs during this pass unless the user explicitly asks.

## Target Shape

Use this order unless the repository already has a stronger local structure:

1. Short title and purpose of `AGENTS.md`.
2. Project-specific identity and directory map.
3. Required memory entry links.
4. Project-specific execution and safety rules.
5. The single generated repository-memory block.

## Validation

- Confirm there is exactly one generated marker pair.
- Confirm duplicated constraint sections were removed or merged.
- Confirm `AGENTS.md` remains a compact entry file and points deeper context to `<memory-docs-dir>/`.
- Report any project-specific rule that could not be merged without changing meaning.
