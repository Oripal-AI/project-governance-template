---
title: "Adopt the documentation and rule governance template"
status: active
version: "1.0"
updated: 2026-11-26
owner: "@governance-owner"
summary: "This project adopts the document layers, rule registry and CI gates defined by project-governance-template."
---

# ADR-0001: Adopt the documentation and rule governance template

## Context

- Without documentation governance early on, standards, designs and logs mix: one topic grows
  several versions, status words get invented ad hoc, and hand-written indexes go stale quickly.
- Rules that live only in documents decay; by the time anyone notices, the backlog is too large to
  clear in one go, CI stays red for long stretches and the gates mean nothing.
- Reasons and evidence: `RATIONALE.md` in the template repository.

## Decision

- Adopt the [Documentation Governance Charter](../0_00_Documentation_Governance_Charter.en.md) and
  its companion standards (0_01 to 0_04), configured in `governance.yaml`, with rules registered in
  `rules.yaml`.
- It applies to every document, CI workflow and agent entry file in this repository.

## Alternatives considered

| Option | Pros | Cons | Why not chosen |
|---|---|---|---|
| No governance, rely on discipline | Zero setup cost | Known failure mode with a high price | Exactly what we want to avoid |
| Write standards, no tooling | Quick to write | The standards become paper rules themselves | Contradicts "every rule has enforcement" |
| A generic docs-site tool | Mature ecosystem | No rule registry, baseline ratchet or bilingual consistency | Can be layered on top, not a replacement |

## Consequences

- **Positive**: every document's location, status and authority are visible; what is enforced is
  queryable; new lints no longer turn CI permanently red.
- **Negative / cost**: every standard is written in two languages; document changes require
  `make docs-index`; frontmatter has a learning curve.
- **Follow-ups**: complete the checklist in `ADOPTING.md` (branch protection, CODEOWNERS accounts,
  CLAUDE.md).

## Enforcement

- Charter and companion standards: STD-0_00, STD-0_01, STD-0_02, STD-0_03, STD-0_04.
- Enforcing rules are in `rules.yaml`; the CI entry point is `make check`.
