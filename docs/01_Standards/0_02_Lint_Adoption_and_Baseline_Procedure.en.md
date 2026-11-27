---
title: "Lint Adoption and Baseline Procedure"
status: active
version: "1.0"
updated: 2026-11-26
owner: "@governance-owner"
doc_type: convention
summary: "How a new lint rule lands: zero backlog, or a baseline ratchet that freezes the backlog and blocks only new violations."
---

# Lint Adoption and Baseline Procedure

## 1. Purpose and scope

Rules are often discovered after the code has been growing for a while. A new lint then reports
hundreds of existing violations on day one, and there are only two bad outcomes: CI stays red from
then on (a permanently red CI gates nothing — new violations keep landing), or the lint stays out
of CI (a paper rule). This procedure is the third way: the **baseline ratchet**.

Scope: any static check added or changed in this repository (in-house lints, ruff/eslint rule-set
extensions, type checkers, …).

## 2. Terms

| Term | Definition |
|---|---|
| Backlog | Violations already in the code when the lint lands. |
| Baseline | `lint-baselines/<name>.json`: per-file, per-rule ceilings on backlog violation counts. |
| Ratchet | The gate fails only when a (file, rule) count rises above its baseline; counts may only fall. |
| Tighten | Regenerate the baseline after fixing violations so the ceilings follow the debt down. |

## 3. Rules

### R1. A new lint lands with zero backlog or a baseline

- **Rule**: when a new lint rule merges, either the whole tree has zero violations, or the same PR
  commits a baseline file and wraps the lint's make target with `scripts/lint_baseline.py check`.
  "Merge now, deal with the backlog later" is not allowed.
- **Why**: landing with a backlog and no baseline turns CI red the same day, and the team quickly
  learns to ignore red.
- **Enforcement**: review item `R-LINT-BASELINE`; baseline-file existence is checked by
  `RULE_ENFORCEMENT`.

### R2. Baselines only go down

- **Rule**: never regenerate a baseline to absorb new violations. Run `make lint-baselines-update`
  only after fixing violations, to tighten the ceilings.
- **Why**: once a baseline can be raised, the ratchet degrades into "always passes".
- **Enforcement**: review item `R-GATES` (baseline files are CODEOWNERS-protected; a raise shows up
  in the diff).

### R3. Baselines count, they do not pin lines

- **Rule**: a baseline records the **number** of violations per rule per file, not line numbers.
- **Why**: line-pinned baselines break whenever an unrelated edit shifts lines, forcing frequent
  regeneration — and frequent regeneration is exactly the cover new violations hide under.

### R4. A crashed lint is not a clean lint

- **Rule**: when a lint command exits non-zero without any parsable violation, treat it as a
  failure and print the raw output.
- **Why**: when compilation fails or a dependency is missing, the lint reports nothing; reading
  "nothing reported" as "clean" makes the gate fail silently exactly when it matters.
  `lint_baseline.py` has this check built in.

### R5. Lint unit tests do not assert repository state

- **Rule**: a lint's own unit tests exercise detection logic on constructed input; "main has no
  violations" is checked by the lint target itself in CI, not inside unit tests. Count assertions
  (e.g. "the registry has N entries") are derived from the source of truth, or become lower bounds.
- **Why**: a unit test that asserts repository state turns red whenever someone adds a legitimate
  entry — red for reasons unrelated to the lint's logic — and teaches people to ignore test failures.

## 4. Wiring steps

For a lint that prints `<path>:<line>: <RULE_ID>: <message>`, the Makefile gets:

```make
lint-foo:
	@python3 scripts/lint_baseline.py check foo --cwd . -- <lint command>

lint-baselines-update:
	@python3 scripts/lint_baseline.py update foo --cwd . -- <lint command>
```

1. Run `make lint-baselines-update` to write `lint-baselines/foo.json`; commit it with the Makefile
   change.
2. Register it in `rules.yaml`: `enforcement: {type: baseline, target: lint-foo, baseline: foo}`,
   `status: ratchet`.
3. Make sure `lint-foo` is reachable from CI (`make docs-check` checks this).
4. For a lint with another output format, pass `--pattern` with a regex defining the named groups
   `path` and `rule`.
5. Once the backlog reaches zero, switch the rule to `type: lint`, `status: enforced`, remove the
   wrapper and delete the baseline file.

## 5. Exceptions and escape hatches

- When a specific violation is a false positive, fix the lint first; if that is impossible, use the
  lint's inline exception (with a reason). Never raise the baseline.

## 6. Relationship to other documents

- **Above**: [0_01 Rule Enforcement Policy](0_01_Rule_Enforcement_Policy.en.md).
- **Companion**: [0_03 CI and Merge Gate Policy](0_03_CI_and_Merge_Gate_Policy.en.md).

## 7. Change log

| Version | Date | Change |
|---|---|---|
| 1.0 | 2026-11-26 | First version. |
