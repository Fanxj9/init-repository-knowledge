# Evidence model and incremental ontology

Use this contract when a repository needs durable traceability beyond a file map. It is a small executable ontology: identities, object types, relation meanings, allowed states and validation constraints. It is not an automatically inferred inventory of every business object.

## Why not model the entire domain first?

Model the complete **core traceability chain** first: requirement/source → claim → scenario/service → code revision → change → verification → observed deployment. Instantiate what is actually known. Unknown production state is a valid result. Model deeper business entities when repeated tasks demonstrate a need; an empty “complete” taxonomy can give false authority to unverified names and relationships.

Extend the model when at least one real task needs stable cross-system entity identity, typed attributes/units, relation constraints, or historical validity queries that the core cannot express. Before extending, write that query and its expected result; define entity IDs, relationship direction/cardinality, source authority, lifecycle and migration. Evaluate against representative examples and ambiguous/negative cases. A graph database is a storage/query choice, not a prerequisite for an ontology. Vector retrieval, symbolic navigation, and the evidence model can coexist.

## Storage and ownership

- Original source documents/code remain at controlled locations. Avoid copying raw private evidence into a shared or public repo.
- `<docs-dir>/knowledge/catalog.json`: canonical typed metadata, stable IDs and source snapshots.
- `<docs-dir>/knowledge/scenarios/<id>.md`: complete business explanation, linked from the catalog's `doc` field (repository-relative).
- `<docs-dir>/changes/`: existing human-reviewable change/verification ledger; reference catalog IDs, do not duplicate the catalog.
- `.repository-memory-local/bindings.json`: ignored/untracked local paths, connections and scoped account references. See [persistent-context.md](persistent-context.md).
- `generated/memory-index.json`: routes source paths to memory docs and points to the optional catalog. It does not copy that catalog.

The base initializer leaves an existing catalog untouched. Enable it with `manage_knowledge.py init`; maintain scenario/service/claim metadata through normal reviewed file edits. `manage_knowledge.py capture` adds source snapshots deterministically. No project hooks, generated runtime scripts, vector database, YAML parser or community Obsidian plugin is required. Existing Wiki/frontmatter may remain; avoid maintaining identical facts in both frontmatter and JSON.

## Catalog contract (schema_version 1)

The top-level object has exactly `generated_by: "init-repository-knowledge"`, `schema_version: 1`, and arrays `sources`, `services`, `scenarios`, `claims`. IDs are unique across all four arrays and match `[a-z][a-z0-9._-]{0,95}`. All fields below are required; use `[]` or `null` where permitted. Unknown/extra fields fail validation so accidental schema drift cannot silently change meaning.

| Object | Fields and constraints |
| --- | --- |
| Source | `id`, `kind` (`file`/`git`), `role` (`code`/`spec`/`runtime`/`test`/`observation`), `scope` (`current`/`historical`), `environment` (ID; `all` for an environment-independent contract), `location`, `snapshot`, `captured_at` (ISO timestamp with timezone). |
| Service | `id`, `name`, `code_sources` (source IDs with role `code`), `connections` (one record per environment). |
| Connection | `environment`, `binding` (local connection ID), `deployment`. No endpoint or username in the portable catalog. |
| Deployment | `status` (`unknown`/`not-deployed`/`observed`), `artifact` (string or null), `evidence` (source IDs), `observed_at` (timestamp or null). Both `observed` and `not-deployed` require `runtime` evidence from the target environment. Only `observed` takes a known artifact and observation timestamp. Set both fields to `null` for the other states. |
| Scenario | `id`, `name`, `domain`, `summary`, `doc`, `aliases` (strings), `services` (IDs), `depends_on` (direct scenario IDs), `owner` (role/team or `unassigned`). Navigation edges do not by themselves prove runtime calls. |
| Claim | `id`, `subject` (scenario/service ID), `statement`, `kind` (`design`/`implementation`/`runtime`), `environment`, `status` (`unknown`/`inferred`/`verified`/`conflicted`/`retired`), `data_kind` (`real`/`simulated`/`mixed`/`historical`/`unknown`/`not-applicable`), `evidence`, `checked_at` (YYYY-MM-DD or null), `review_after` (date or null), `supersedes` (claim IDs). |
| Claim evidence | `source` (source ID), `locator` (nonempty exact location: symbol/range, sheet and cell, document heading/table, screenshot annotation or log timestamp). |

Use `not-deployed` only when the cited observation confirms absence in that environment. Observations apply at the time of the check. With no such evidence, report `unknown` even if a previous handoff says the service is absent. During authorized maintenance, preserve the earlier assertion in the change record and correct the catalog to `unknown` before capturing new evidence. Read-only queries leave the catalog intact.

`verified` requires evidence and a non-future check date; runtime claims require runtime evidence in their environment. An overdue review blocks reuse. `supersedes` points to retired claims for the same subject. Sources and claims keep separate identities: one source may support many claims, but a source hash does not certify any claim's meaning. Mixed real/simulated data must be split into field/row claims when the distinction affects a decision; never promote the whole dataset from one colored row.

### Source snapshots

`location` has exactly one field: `{"path":"references/spec.md"}` for a non-private repository-relative file, or `{"binding":"backend-code"}` resolved through local `paths`. No absolute paths, `..`, symlinks or Windows reparse points in repository locations. External sources need an explicit local binding. Git sources must bind a repository root; register each repository and submodule separately.

File snapshots contain a byte-level SHA-256. Git snapshots contain full `commit`, `branch` (or `detached`), `dirty` and `worktree_sha256`. The fingerprint includes staged and unstaged binary diffs and untracked file content; it excludes ignored files, the selected memory docs directory, generated AGENTS/state and private memory/lock files. External Git bindings exclude `docs` by default. This is **local source state**, not a built artifact, reproducible build attestation, running container or submodule-content fingerprint. Explicitly capture build inputs, generated artifacts, ignored configuration and submodule repos as separate sources when needed.

Capture never contacts servers or reads credential stores. Examples use synthetic identifiers:

```bash
python <skill-dir>/scripts/manage_knowledge.py --root <knowledge-root> init
python <skill-dir>/scripts/manage_knowledge.py --root <knowledge-root> capture --id backend-v1 --kind git --role code --environment local --binding backend-code
python <skill-dir>/scripts/manage_knowledge.py --root <knowledge-root> capture --id spec-v1 --kind file --role spec --environment all --path references/spec.md
python <skill-dir>/scripts/manage_knowledge.py --root <knowledge-root> check
```

Repeated capture of an identical ID/evidence is a no-op. Different evidence under the same ID is rejected. After reviewing a change, capture a new ID, mark old snapshots historical, revise/retire affected claims and record the reasoning. Deleted/unavailable sources remain explicit gaps; do not create replacement content to silence validation. A historical locator may require the recorded Git revision or controlled archived document; it is not a current-source check.

## Scene content and semantic review

A scene explains a coherent behavior, not just one directory. Include purpose/non-goals, entrypoints, real API/event/job call chain, feature/config controls, contracts and units, persistence, reverse callers, rejection/error/retry behavior, verification and recovery, evidence IDs, owner and unresolved questions. Only include topics that affect this scene. Treat a user statement as intent/firsthand testimony; code proves implementation at a revision; a runtime observation proves that environment at that time. Do not flatten conflicting source authority into one score.

Use two searches: business language/aliases, then confirmed code identifiers. Trace forward implementation and reverse consumers/registrations, including asynchronous and strategy branches. A source appearing in an inventory is not evidence that the agent read it. Record the actual inspected locator and conclusion. Source drift reports affected subjects and reverse dependencies; this is bounded by the declared graph and cannot detect all missing edges. Periodically re-enumerate entrypoints during an explicitly requested full review.

## Consumption, RAG export and acceptance

`query_repository_memory.py --task <text>` prints compact scene routes, claim states, environment/data provenance and source locations; it checks selected current source snapshots and fails on drift. Read each selected scene fully. Expand only relevant direct dependencies, with a visited set and a stop condition. Alias matching supports Chinese and exact Latin IDs; it is deterministic routing, not vector search or a full semantic search engine. Missing matches are coverage gaps.

`validate_repository_memory.py` validates metadata when the catalog exists. `--check-sources` additionally checks current evidence; it fails if provenance is not configured. `manage_knowledge.py check --structure-only` supports offline clones, but does not certify freshness. No validator proves semantic truth, source permissions, or that a screenshot still describes production.

For an RAG export, preserve claim/source IDs, environment, data kind, status, timestamps and locators. Check all current source fingerprints before export, write deterministic output only when content changes, and invalidate affected answers after source drift. Measure routing accuracy, citation resolution, abstention on unknown/conflicting facts, and task behavior separately. Do not use one aggregate score or synthetic model stubs to claim production effectiveness.

Record changes with the installed script, for example:

```bash
python <skill-dir>/scripts/record_repository_change.py --root <project-root> --summary "Validate device units" --reason "Contract clarified" --before "Units were ambiguous" --after "Units checked at ingress" --evidence spec-v1 --claim units-v1 --scenario ingestion --environment local --verification "unit tests: 8 passed" --verification-status passed --path src/ingest.py
```

The ledger records its pre-record local source snapshot. Git supplies the final change commit afterwards; do not invent a self-referential “final commit” inside the commit being written. Command text without an outcome remains `not-run`. Use `--path` to isolate this task's changes in a worktree containing unrelated edits.
