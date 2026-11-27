# project-governance-template

**English** | [中文](README.zh.md)

A starter kit for documentation and rule governance: where documents live, what state they are in,
which one wins — and machines that enforce all of it. Bilingual (Chinese / English) by design.

It packages the governance model of a multi-service production project, with the failures found
in that project fixed in the template ([RATIONALE.md](RATIONALE.md) maps each choice to the failure it
prevents).

## What is inside

```
governance.yaml        layers, closed status vocabulary, numbering series, size budgets, languages
rules.yaml             rule registry: every rule names its enforcement (no paper rules)
docs/
  01_Standards/        the charter (0_00) and its companion standards (0_01–0_04), ADR/
  02_Specs/            domain baseline (ships with the bilingual glossary)
  03_Implementation/   module contracts (300-line must-read summary + optional appendix)
  04_Operations/       runbooks
  05_Design/           proposals: draft → review → frozen → implemented (folded back into specs)
  00_Worklog/          process records and handoffs
  90_Archive/          superseded / deprecated / rejected documents
  INDEX.*.md RULES.*.md  generated — never edited by hand
templates/             10 document templates × 2 languages, plus CLAUDE.md skeletons
tools/                 docs_lint, docs_index, rules_check, new_doc, move_doc (+ tests)
scripts/lint_baseline.py  baseline ratchet for adopting a lint with an existing backlog
.github/               CI workflow, PR checklist, CODEOWNERS
```

## The standards

| ID | Document | One line |
|---|---|---|
| STD-0_00 | [Documentation Governance Charter](docs/01_Standards/0_00_Documentation_Governance_Charter.en.md) | Layers, truth hierarchy, closed statuses, numbering, bilingual pairs, size budgets |
| STD-0_01 | [Rule Enforcement Policy](docs/01_Standards/0_01_Rule_Enforcement_Policy.en.md) | Every rule registers lint / baseline / CI / review enforcement, or a dated plan |
| STD-0_02 | [Lint Adoption and Baseline Procedure](docs/01_Standards/0_02_Lint_Adoption_and_Baseline_Procedure.en.md) | New lints land with zero backlog or a ratchet that only blocks new violations |
| STD-0_03 | [CI and Merge Gate Policy](docs/01_Standards/0_03_CI_and_Merge_Gate_Policy.en.md) | Main stays green; gates are never weakened; no `needs:` chains hiding results |
| STD-0_04 | [Agent Collaboration Conventions](docs/01_Standards/0_04_Agent_Collaboration_Conventions.en.md) | CLAUDE.md as an index, evidence discipline, handoffs, memory |

## Commands

Requires [uv](https://docs.astral.sh/uv/) and make.

```bash
make check                                   # everything CI runs
make docs-index                              # regenerate INDEX / RULES after editing docs
make new-doc KIND=standard SLUG=Api_Versioning SERIES=2
make new-doc KIND=adr SLUG=Use_Postgres
make new-doc KIND=design SLUG=Search_Rewrite [BOTH=1]
make move-doc FROM=docs/01_Standards/0_06_Foo.md TO=docs/90_Archive/0_06_Foo.md   # rewrites references
```

## Adopting it

Follow [ADOPTING.md](ADOPTING.md) — a new project takes about an hour; an existing project can
migrate gradually by ratcheting its docs-lint backlog.
