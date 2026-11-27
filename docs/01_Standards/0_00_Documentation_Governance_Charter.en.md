---
title: "Documentation Governance Charter"
status: active
version: "1.1"
updated: 2026-11-26
owner: "@governance-owner"
doc_type: spec
summary: "Where documents live, what they are called, what state they are in, which one wins — and how machines enforce all of it."
---

# Documentation Governance Charter

This charter is the single source of truth for how this project's documents are organised. Its
machine-readable companion is [`governance.yaml`](../../governance.yaml) at the repository root;
how each rule is enforced is listed in the [rule enforcement matrix](../RULES.en.md). If either
disagrees with this document, this document wins and they are fixed in the same commit.

## 1. Purpose and scope

Documentation governance solves three problems:

1. **Findable**: for any topic, the one current document can be located quickly.
2. **Trustworthy**: a document's status, version and authority are visible at a glance; stale
   content cannot pass itself off as the current rule.
3. **Not left to memory**: every rule is enforced by a tool or an explicit review item, not by
   authors remembering it.

The charter covers everything under `docs/`. Code comments, commit messages and `CLAUDE.md` are
outside it, but when they cite a document they use the document ids defined here.

## 2. Layers and truth hierarchy

| Directory | Layer | What goes here | What does not | Authority |
|---|---|---|---|---|
| `01_Standards/` | Governance standards | System-level specs, TSRs, conventions, registries; the `ADR/` subdirectory holds architecture decisions | Module implementation detail, exploratory design | 1 (highest) |
| `02_Specs/` | Domain baseline | Settled domain models and concept definitions | Drafts (→ 05), implementation detail (→ 03) | 2 |
| `03_Implementation/` | Implementation contracts | The **implemented** contract of each module | Plans, future work, concept definitions | 3 |
| `04_Operations/` | Operations | Runbooks, deployment and incident procedures | Design discussion | 3 |
| `05_Design/` | Exploratory design | Proposals, research, review drafts | Rules in force | 4 |
| `00_Worklog/` | Process records | Worklogs, handoffs, audit trails | Any conclusion others must rely on | 5 |
| `90_Archive/` | Archive | Superseded, deprecated and rejected documents; rolled-up old logs | Current documents | Not citable |

### 2.1 Placement test

- Does it state **rules that must be followed**? → `01_Standards`.
- Does it define **what a domain concept is**, and is it settled? → `02_Specs`.
- Delete the paragraph — **does the code still run**? If yes, it does not belong in
  `03_Implementation`.
- Does it describe **what we intend to do**? → `05_Design`, however mature it looks.
- Does it record **what was done**? → `00_Worklog`.

### 2.2 Resolving conflicts

When documents disagree on a topic, the one with the smaller authority number wins. Lower layers
cite higher layers instead of copying them; when a copy is found, delete it and cite instead. Two
files in the same layer that both look like the main document are a violation: one is ruled
current, the others are archived or reduced to citations.

## 3. Status and lifecycle

Status comes only from the closed vocabulary below (identical to `statuses` in `governance.yaml`),
and each layer allows only part of it:

| Status | Meaning | Allowed in |
|---|---|---|
| `draft` | Draft | 01, 02, 03, 04, 05 |
| `review` | In review | 01, 02, 05 |
| `active` | In force | 01, 02, 03, 04 |
| `frozen` | Design locked; build may start | 05 |
| `implemented` | Design landed and folded back into the specs | 05 |
| `superseded` | Replaced by another document | 90 |
| `deprecated` | Retired with no replacement | 90 |
| `rejected` | Design not adopted | 90 |
| `record` | Process record | 00, 90 |

Statuses outside this table (for example `APPROVED`, `FINAL`, `LIVE`, `LOCKED`, emoji) are not
allowed. Put nuance in the body text instead of inventing a status.

### 3.1 Lifecycle flows

- Standards and specs (01, 02): `draft` → `review` → `active`.
- Implementation and operations (03, 04): `draft` → `active`.
- Designs (05): `draft` → `review` → `frozen` → `implemented`; a design that is not adopted becomes
  `rejected` and moves to 90.
- One standard is one file. A new version edits the same file and bumps `version`; history stays
  in git. Parallel files such as `_V2`, `_Frozen` or `_v1.1` are **forbidden**.

### 3.2 Superseding and archiving

When one document replaces another:

1. The new document lists the old id in its frontmatter `supersedes`.
2. The old document becomes `superseded`, fills `superseded_by`, and adds `former_id` (its
   original id).
3. The old document moves to `90_Archive/`.

`docs-lint` checks that these references resolve and that superseded documents do not stay in the
current directories.

### 3.3 Design write-back

A design is never a rule in force. Once a design lands, its conclusions are written back into the
matching documents in `01_Standards`, `02_Specs`, `03_Implementation` or `04_Operations`; the
design then becomes `implemented` and lists the updated document ids in `folded_into`. When code
changes behaviour or a data entity, the same PR updates the matching spec and implementation
documents (review item `R-DOC-SYNC`).

## 4. Naming and numbering

Every document is `<name>.<lang>.md`, where `<lang>` comes from `languages` in `governance.yaml`.
The two language files of one document share exactly the same `<name>`. The `<Slug>` part starts
with a capital letter and uses only letters, digits and underscores.

An existing repository may set `languages.unsuffixed_primary: true`: `<name>.md` is then the
primary-language file and only translations carry a suffix (`<name>.en.md`), avoiding mass renames.
Paths under `docs/` that genuinely are not documents (asset bundles, for example) are excluded with
`ignore`, each entry with its reason in a comment.

### 4.1 Numbered standards

Documents in `01_Standards/` are named `<series>_<two-digit number>_<Slug>`; the document id is
`STD-<series>_<number>`. Series are registered in `standard_series` in `governance.yaml`:

| Series | Scope |
|---|---|
| 0 | Foundation & governance |
| 1 | Domain model & business rules |
| 2 | Interfaces, communication & auth |
| 3 | Frontend |
| 4 | Build, deploy & operations baseline |
| 5 | Security & compliance |

Numbered standards declare a `doc_type`: `spec` (sole SoT for a governed object), `tsr` (adopt /
not-adopt list for an upstream stack), `model` (top-level concept model), `convention`
(cross-module coding constraints) or `registry` (a list whose every entry is reviewed).

### 4.2 ADRs

Files in `01_Standards/ADR/` are named `ADR-<four-digit number>_<Slug>`; the id is `ADR-<number>`.
One ADR records one decision.

### 4.3 Dated and slug names

- `05_Design/` and `00_Worklog/`: `YYYY-MM-DD_<Slug>`, dated on creation.
- `02_Specs/`, `03_Implementation/`, `04_Operations/`: `<Slug>`.
- Reference appendices in `03_Implementation/`: `<Slug>_Appendix`, with `appendix_of: <Slug>` in
  the frontmatter.

### 4.4 Numbers are never reused

One number maps to one document. Once a document is archived, its number (kept in `former_id`) is
never assigned again. Create documents with `make new-doc`; it picks the next free number.

## 5. Frontmatter

Every document starts with YAML frontmatter:

| Field | Required | Note |
|---|---|---|
| `title` | yes | Document title (each language file in its own language) |
| `status` | yes | See §3 |
| `version` | yes | `major.minor` or `major.minor.patch`, always quoted (e.g. `"1.10"`) |
| `updated` | yes | Date of the last substantive change, `YYYY-MM-DD` |
| `owner` | yes | Owner account |
| `doc_type` | numbered standards | See §4.1 |
| `summary` | no | One-line summary |
| `supersedes` / `superseded_by` / `former_id` | when superseding | See §3.2 |
| `folded_into` | when `implemented` | See §3.3 |
| `appendix_of` | appendices | See §4.3 |
| `size_exception` | no | Reason for exceeding the size budget, see §7 |

Documents link to each other with relative paths; `docs-lint` checks every relative link points at
an existing file.

## 6. Bilingual documents

- The **primary language** (`languages.primary` in `governance.yaml`) is written first; the
  **translation** follows it.
- `01_Standards`, `02_Specs`, `03_Implementation` and `04_Operations` are bilingual layers: every
  document has both language files. `05_Design` and `00_Worklog` may be primary-language only.
- A translation's `status` and `version` match the original, and its heading structure (number and
  order of headings at each level) aligns one-to-one. When the original bumps its version and the
  translation does not, `docs-lint` reports `DOC_TRANSLATION_STALE` — so original and translation
  change in the same PR.
- A translation never exists without its original.
- Term translations are recorded in the [glossary](../02_Specs/Glossary.en.md); each term has
  exactly one translation across the repository.

## 7. Size budgets

Per-layer limits (body lines, frontmatter excluded) are configured in `governance.yaml`. Defaults:
standards 600, ADRs 300, domain baseline 800, implementation contracts 300 (appendices 1500),
operations 500, designs 1000, worklogs 400.

When over budget, split first: implementation documents move full listings into an appendix,
standards move reference material into lower layers. When a split is genuinely impossible, set
`size_exception: <reason>` in the frontmatter; the exception appears in the document index and is
open to review.

## 8. Process records and archiving

- Worklogs and handoffs are process records, not sources of truth. Conclusions with lasting value
  are distilled into a standard or an ADR.
- Records past retention (`worklog_retention_days`, default 90) are rolled up into one monthly
  archive file in `90_Archive/` and the originals deleted (git keeps the full text). `docs-lint`
  warns on overdue records.

## 9. Index and generated files

- `docs/INDEX.<lang>.md` (document index) and `docs/RULES.<lang>.md` (rule enforcement matrix) are
  generated from frontmatter and `rules.yaml`; **never edit them by hand**.
- After changing documents, run `make docs-index` and commit the output; `make docs-check` in CI
  fails when a generated file is stale.

## 10. Amending this charter

An amendment changes, in one PR: `governance.yaml`, both language versions of this document, and
the affected tools and tests; it bumps `version` and is approved by the governance owner listed in
CODEOWNERS. Adding a series, a status or a layer is an amendment.

## 11. Change log

| Version | Date | Change |
|---|---|---|
| 1.0 | 2026-11-26 | First version. |
| 1.1 | 2026-11-26 | §4 adds `unsuffixed_primary` and `ignore` so existing repositories can adopt without renames. |
