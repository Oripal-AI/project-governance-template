---
title: "CI and Merge Gate Policy"
status: active
version: "1.0"
updated: 2026-11-26
owner: "@governance-owner"
doc_type: spec
summary: "Main stays green; gates may be strengthened, never weakened; one red check never hides another's result."
---

# CI and Merge Gate Policy

## 1. Purpose and scope

A gate is worth exactly as much as its effect at merge time. A CI that stays red is every rule
failing at once: nobody can tell whether a new red is a new problem or an old one, so all red gets
ignored. This policy sets the structure of CI and how red is handled.

Scope: every CI workflow in this repository, the branch protection settings, and any change that
affects check results.

## 2. Terms

| Term | Definition |
|---|---|
| Gate | A check that must pass before merge. |
| Required check | A CI job marked required in branch protection; merge is blocked until it passes. |
| Weakening a gate | Making a change that would fail pass, without fixing the underlying problem. |

## 3. Rules

### R1. Merge requires every required check to pass

- **Rule**: main has branch protection, every CI job is a required check, and nobody (admins
  included) bypasses it. The governance entry point is `make check`.
- **Why**: checks that are not enforced get hollowed out one "just this once" at a time.
- **Enforcement**: `CI_REQUIRED_CHECKS` (`make check` runs in CI; branch protection setup in §4.4).

### R2. Checks are not chained with `needs:`

- **Rule**: test jobs do not depend on lint jobs; every job runs independently and gates on its own.
- **Why**: chained with `needs:`, a red lint shows the tests as skipped and the team sees no test
  results at all; test regressions pile up silently until the lint is fixed.
- **Enforcement**: review item `R-GATES`.

### R3. Gates are never weakened

- **Rule**: each of the following weakens a gate and needs the governance owner's approval:
  - removing a check, or taking it out of the required checks;
  - adding `continue-on-error` or `|| true` to a job or step;
  - adding a `needs:` from a test job to a lint job;
  - raising a baseline (see [0_02](0_02_Lint_Adoption_and_Baseline_Procedure.en.md));
  - narrowing a lint's scan scope to dodge violations.
- **Why**: each of these turns CI green while the problem remains — now hidden.
- **Enforcement**: review item `R-GATES`; the workflow and baseline directories are
  CODEOWNERS-protected.

### R4. The governance tools are tested

- **Rule**: the governance tools under `tools/` have unit tests, and the tests run in CI.
- **Why**: a bug in a gate tool makes the gate fail silently or cry wolf; either destroys trust in
  the gate.
- **Enforcement**: `TOOLS_TESTED` (`make test-tools`).

## 4. Implementation guidance

### 4.1 When main turns red

1. Handle it the same day: fix it, or revert the commit that broke it. No feature merges while
   main is red.
2. If it cannot be fixed the same day, record the cause, owner and expected time in `00_Worklog`.
3. "Main is already red" is never a reason to merge another red PR.

### 4.2 Flaky tests

- Quarantine a flaky test first (skip it with an issue link, an owner and a due date), then fix it;
  do not rerun until lucky, and do not switch off the whole test job.

### 4.3 Dependency vulnerability scanning

- Vulnerability databases update daily, so new findings appear without any code change. Making the
  scan a merge gate turns main red with no change at all, which contradicts §4.1.
- Recommended: run the scan on a schedule and publish a report; open a ticket with a deadline for
  each new high-severity finding; keep known findings in a baseline and block only new ones.

### 4.4 Branch protection setup

- GitHub: Settings → Branches → add a rule for main: require a PR, require status checks to pass
  (select every CI job), require the branch to be up to date, do not allow bypassing (admins
  included).
- When a CI job is added, add it to the required checks.

## 5. Relationship to other documents

- **Above**: [0_01 Rule Enforcement Policy](0_01_Rule_Enforcement_Policy.en.md).
- **Companion**: [0_02 Lint Adoption and Baseline Procedure](0_02_Lint_Adoption_and_Baseline_Procedure.en.md).

## 6. Change log

| Version | Date | Change |
|---|---|---|
| 1.0 | 2026-11-26 | First version. |
