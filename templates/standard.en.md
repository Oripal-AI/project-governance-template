---
title: "{{TITLE}}"
status: draft
version: "0.1"
updated: {{DATE}}
owner: "{{OWNER}}"
doc_type: {{DOC_TYPE}}
summary: "One sentence on what this document governs."
---

# {{TITLE}}

<!-- This document is the sole source of truth (SoT) for one governed object. Write rules and
     constraints only — no implementation detail, no exploratory design. Size budget lives in
     governance.yaml; move reference material to an appendix or a lower layer when over. -->

## 1. Purpose and scope

- **Governed object**: what this document has the final say on.
- **Out of scope**: things easily mistaken as belonging here, and where their SoT lives.

## 2. Terms

| Term | Definition |
|---|---|
| Example term | One-line definition; project-wide terms belong in the glossary — reference them here. |

## 3. Rules

<!-- Every rule must be registered in rules.yaml with its enforcement (lint / baseline / CI /
     review checklist), or registered as planned with an owner and a due date. A rule with no
     enforcement does not belong here. -->

### R1. Rule name

- **Rule**: stated so it can be decided ("does this code/document violate it?").
- **Why**: the reason — ideally a real incident or precedent.
- **Enforcement**: the rule id in `rules.yaml`.

## 4. Exceptions and escape hatches

- The allowed form of an exception (for example an inline marker with a reason) and who approves.
- Every exception states its reason; an exception without one is a violation.

## 5. Relationship to other documents

- **Above**: the documents this one defers to.
- **Below**: documents that cite this one; on conflict this one wins.

## 6. Change log

| Version | Date | Change |
|---|---|---|
| 0.1 | {{DATE}} | First draft. |
