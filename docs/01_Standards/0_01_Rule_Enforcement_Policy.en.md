---
title: "Rule Enforcement Policy"
status: active
version: "1.0"
updated: 2026-11-26
owner: "@governance-owner"
doc_type: spec
summary: "No paper rules: every rule registers its enforcement mechanism, or is registered as a plan with a deadline."
---

# Rule Enforcement Policy

## 1. Purpose and scope

A rule that lives only in a document, with nothing checking it, is forgotten within weeks; months
later the code holds hundreds of violations, and enforcing it has become too expensive for anyone
to pay. This policy requires **every rule to have an enforcement mechanism from the day it is
written**.

Scope: every rule stated in this repository's standards (`01_Standards`), and every hard
constraint `CLAUDE.md` asks developers or agents to follow.

## 2. Terms

| Term | Definition |
|---|---|
| Rule | A constraint whose violation can be decided. "Code should be elegant" is not a rule; "never import axios directly" is. |
| Enforcement | What catches a violation before merge: a lint, a baseline ratchet, a CI job or a PR review checklist item. |
| Paper rule | A rule written down with no enforcement. This policy forbids paper rules. |
| Rule registry | [`rules.yaml`](../../rules.yaml) at the repository root — the machine-readable SoT for what is enforced. |

## 3. Rules

### R1. Every rule is registered in rules.yaml

- **Rule**: when a standard gains a rule, the same PR registers it in `rules.yaml`: id, titles in
  both languages, source (`<document id> §<section>`), enforcement, status.
- **Why**: the registry is the one answer to "which rules do we actually enforce"; the
  [rule enforcement matrix](../RULES.en.md) is generated from it.
- **Enforcement**: `RULE_ENFORCEMENT` (`make docs-check`).

### R2. Four enforcement types

| Type | When | `target` |
|---|---|---|
| `lint` | Decidable by static analysis; zero backlog | make target |
| `baseline` | Statically decidable but with an existing backlog; freeze it and block new violations per [0_02](0_02_Lint_Adoption_and_Baseline_Procedure.en.md) | make target (plus the `baseline` file name) |
| `ci` | Decidable only by running something (tests, generated-file freshness, builds) | make target |
| `review` | Not decidable automatically; needs human judgement | PR template checklist id |

Preference order: if it can be a `lint`, it is not a `review`. Checklist items are the weakest
enforcement and are reserved for rules no machine can decide; each new item lengthens the PR
template and dilutes reviewer attention.

- **Enforcement**: `RULE_ENFORCEMENT`.

### R3. Machine-enforced rules actually run in CI

- **Rule**: for `lint`, `baseline` and `ci` rules, the make target is reachable, directly or
  transitively, from some CI workflow.
- **Why**: a lint nobody runs is no different from a paper rule. A tool checks this, instead of
  relying on authors remembering to wire the target into CI.
- **Enforcement**: `RULE_ENFORCEMENT` (`tools/rules_check.py` parses Makefile prerequisites and
  the `make` calls in workflows).

### R4. Rules not yet enforceable are registered as plans

- **Rule**: a rule that must be written down before it can be enforced is registered with
  `status: planned`, an `owner` and a `due` date. Once past due, `make docs-check` fails; the
  owner then either implements enforcement, re-plans it (with a reason), or drops the rule.
- **Why**: room to set a rule first, without letting it hang forever.
- **Enforcement**: `RULE_ENFORCEMENT`.

### R5. Rule ids match tool output

- **Rule**: the rule id a lint prints on a violation is exactly the `id` in `rules.yaml`, in the
  form `<path>:<line>: <RULE_ID>: <message>`.
- **Why**: a developer can go from an error straight to the rule's source; the baseline ratchet
  counts by this id.
- **Enforcement**: `RULE_ENFORCEMENT` (the registered id is the id the tool uses).

## 4. Exceptions and escape hatches

- **Inline exceptions**: where a tool supports an inline marker, the form is
  `<tool>:allow <rule> <reason>` with a non-empty reason. An exception without a reason is a
  violation.
- **List exceptions** (allow-lists, permission matrices): use a registry (`doc_type: registry`);
  the machine-readable file is CODEOWNERS-protected and every entry records its source and reviewer.
- Exceptions should be countable; a rule whose exceptions keep growing needs to be revisited.

## 5. Relationship to other documents

- **Above**: [Documentation Governance Charter](0_00_Documentation_Governance_Charter.en.md).
- **Companions**: [0_02 Lint Adoption and Baseline Procedure](0_02_Lint_Adoption_and_Baseline_Procedure.en.md),
  [0_03 CI and Merge Gate Policy](0_03_CI_and_Merge_Gate_Policy.en.md).

## 6. Change log

| Version | Date | Change |
|---|---|---|
| 1.0 | 2026-11-26 | First version. |
