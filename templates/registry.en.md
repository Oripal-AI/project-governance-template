---
title: "{{TITLE}}"
status: draft
version: "0.1"
updated: {{DATE}}
owner: "{{OWNER}}"
doc_type: registry
summary: "A list whose every entry is reviewed (allow-lists, red-line lexicons, permission matrices)."
---

# {{TITLE}}

<!-- A registry is for lists where every entry needs a reviewer. If a machine-readable copy
     exists (YAML etc.), this document states the discipline and the file is the data SoT; both
     change in the same commit, guarded by CODEOWNERS. -->

## 1. Purpose

- What this list constrains, and what a missing or wrong entry would cause.

## 2. Registration discipline

- Every entry records: **source** (which decision / incident), **reason**, **reviewer**, **date**.
- Machine-readable file: `<path/to/registry.yaml>` (CODEOWNERS-protected).
- Removing an entry also records a reason.

## 3. Entries

| Entry | Source | Reason | Reviewer | Date |
|---|---|---|---|---|
| Example | Decision or incident id | Reason | @reviewer | {{DATE}} |

## 4. Change log

| Version | Date | Change |
|---|---|---|
| 0.1 | {{DATE}} | First draft. |
