# Why the template looks like this

**English** | [中文](RATIONALE.zh.md)

The template distils the governance of a multi-service production platform built with heavy
AI-agent involvement. A review checked how its standards held up in practice. Some mechanisms
worked well and are kept; others failed in specific, measurable ways, and each failure became a
rule or a tool here.

## Kept because they worked

| Mechanism | What it did |
|---|---|
| Layered docs with a truth hierarchy | Settled most "which document wins" questions without discussion |
| Numbered standards series + doc types (TSR / Model / Spec) | Made dozens of standards navigable by area |
| TSRs with explicit not-adopt lists | Stopped agents and newcomers from reintroducing deliberately rejected upstream APIs |
| Rules as in-house lints with reasoned escape hatches | Dozens of lint targets turned conventions into checks |
| CODEOWNERS-guarded registries (allow-lists, permission matrices) | Every perimeter change got a reviewer |
| An agent entry file; memory with precedents | Gave stateless sessions a reliable starting context |

## Failures, and what the template does about each

| Observed in the review | Template response |
|---|---|
| CI had not passed for months; every recent run had failed | STD-0_03: main stays green, red is fixed or reverted the same day |
| Test jobs had `needs:` on lint jobs, so a red lint showed every test as *skipped* | STD-0_03 R2: no `needs:` chains; the template workflow has none |
| About a third of the lint targets were red; a single rule carried a backlog of around a thousand violations | STD-0_02: new lints land with zero backlog or a baseline ratchet; `scripts/lint_baseline.py` |
| Strict type checking was in the coding rules, but nothing ran it; a manual run found hundreds of errors | STD-0_01: no paper rules; `rules_check` fails on unenforced rules and on lint targets CI never reaches |
| The status vocabulary drifted (APPROVED, FROZEN, ACTIVE, AUTHORITATIVE, LIVE, LOCKED, emoji…); many designs marked APPROVED contradicted the project's own placement rule | Closed status list per layer in `governance.yaml`; `DOC_STATUS` |
| Several standard numbers were used twice; one protocol spec existed as three parallel files (original, "frozen", next version) | One standard = one file, versions in git; `DOC_NUMBER_COLLISION`, numbers never reused |
| The hand-written standards index miscounted the core standards and linked a superseded spec as the source of truth; it had gone months without an update | Indexes generated from frontmatter; CI fails when stale |
| Some module specs ran past six thousand lines while the rules said "read the module spec before developing" | Size budgets; 300-line contract summary + appendix |
| Hundreds of worklogs and design documents with no promotion or retention rule | Design write-back (`folded_into`), worklog retention and monthly roll-up |
| Lint unit tests asserted repository state ("main is clean", "the registry has N entries") and broke whenever someone added a legitimate entry | STD-0_02 R5: lint tests use constructed input only |
| A PII lint matched raw substrings, so an identifier like `ErrClassNotFound` ("cla**ssN**ot…") was flagged as reading a social security number | STD-0_03 R4: governance tools are tested; this template's tools ship with their own test suite, run in CI |
| The dependency vulnerability scan was a merge gate; the database changes daily, so main went red with no code change | STD-0_03 §4.3: scan on a schedule, baseline known findings |
| A CI job installed a workspace package with plain `pip`, which cannot resolve workspace-only dependencies — and nobody noticed because the job was always skipped | All of the above: independent jobs make breakage visible |

None of these were caused by a lack of rules. The project wrote good rules quickly; what it lacked
was the loop that keeps rules enforced. The template is mostly that loop.
