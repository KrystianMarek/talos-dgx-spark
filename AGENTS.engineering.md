# AGENTS.engineering.md

Engineering conventions for **`talos-dgx-spark`** (profile: `python`).
Complements [`AGENTS.md`](./AGENTS.md) (wiki, `bd`, git rules) so engineering
rules upgrade cleanly via `.template-manifest.json`.

## Verification (`factory-gate`)

- **Toolchain:** [`mise`](https://mise.jdx.dev/) (`mise.toml`) pins runtime versions.
- **Pre-PR (`R1`):** `factory-gate verify --project-root . --tier R1 --intent <ticket-id>`
- **Falsifiability probe:** `factory-gate probe --project-root .`
- **High-risk (`R2`+, fail-closed on host):** `./ci/verify-isolated.sh R2 <ticket-id>`
- **Polyglot workspaces:** From the monorepo root, pass `--target all` or `--target <pkg>` to `factory-gate verify`, `factory-gate probe`, and `./ci/verify-isolated.sh`.
- **Contract:** JSON Policy Decision Record on `stdout`, progress on `stderr`, exit `0` (accepted) / `1` (rejected) / `2` (blocked). Evidence lives in `.factory-gate/evidence/` (gitignored).

## `gate.toml` Quick Reference

Inspect `gate.toml` directly (no need to read `factory-gate` internals):

- **`[project]`:** `name`, `lang`, `version`, `lockfile`, `artifact`, `threat_model` (`THREAT_MODEL.md`).
- **`[contract]`:** `schema` (`schemas/cli-contract.schema.json`) and `expect_json` keys checked against `[commands].contract_tests` JSON stdout.
- **`[commands]`:** Stage argv lists (`build`, `smoke_tests`, `lint_tests`, `static_analysis`, `unit_tests`, `contract_tests`, `coverage_tests`, `lockfile_check`, etc.). Keep strict lint, type-check, and `lockfile_check` intact; vacuous 0-test runs fail closed across Python, TS, Go, and Rust.
- **`[probe]`:** `file`, `old`, `new`, `test_command` (must fail when `old` -> `new` in an isolated temp copy).

## Code Guardrails

- **Zero suppressions (`factory-gate` enforced):** Never add `# type: ignore`, `# noqa`, `@ts-ignore`, `@ts-expect-error`, `biome-ignore`, `//nolint`, `#[allow(`, or `#![allow(` in source or test trees. Fix the type/lint issue (e.g., test frozen dataclasses with `setattr(obj, "field", val)` inside `pytest.raises(FrozenInstanceError)`).
- **Hypothesis `@given`:** Use `with tempfile.TemporaryDirectory() as tmp:` inside the test instead of pytest's `tmp_path` fixture.
- **Starter cleanup (`factory-gate` enforced):** Replace all starter code, tests, `schemas/`, `gate.toml` (`[contract]`, `[probe]`), and `TODO:` placeholders in `README.md` / `doc/overview.md` so no `TODO:`, `summarize_values`, `parseValues`, `ParseValues`, or `parse_values` remain. Update [`THREAT_MODEL.md`](./THREAT_MODEL.md) when adding trust boundaries or parsers.

## Safe Template Upgrades

Template-owned hashes live in `.template-manifest.json`. Upgrades update unchanged template files (`UPGRADE_SAFE`) and preserve `LOCALLY_MODIFIED` and scaffold files (`README.md`, `doc/overview.md`, `src/`, `tests/`). When both local and upstream changed, `upgrade` reports `UPGRADE_CONFLICT` and writes `<file>.upstream`; merge upstream changes, delete `<file>.upstream`, and run `upgrade --ack-conflicts`.
