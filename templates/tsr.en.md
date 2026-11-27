---
title: "{{TITLE}}"
status: draft
version: "0.1"
updated: {{DATE}}
owner: "{{OWNER}}"
doc_type: tsr
summary: "Adopt / not-adopt constraints for one upstream tech stack."
---

# {{TITLE}}

<!-- A TSR (Tech Stack Reference) records upstream facts and this project's choices. Its core
     value is the not-adopt list: upstream APIs that are officially valid but deliberately unused
     here, with the reason. -->

## 1. Scope and version pins

| Package | Version constraint | Note |
|---|---|---|
| example-lib | `>=1.2,<2.0` | Why this range. |

## 2. Adopted

- The APIs / patterns this project uses, with the recommended form (minimal example).

## 3. Not adopted

<!-- Upstream APIs that are valid but deliberately unused. Name the replacement so newcomers and
     agents stop reintroducing them. -->

| Upstream API | Replacement | Why |
|---|---|---|
| `example.api()` | in-house `xxx` | Reason. |

## 4. Known traps

- Easy-to-get-wrong spots, each with one wrong form and one right form.

## 5. Upgrade policy

- When upgrades are evaluated, which checks must pass first, who approves.

## 6. Change log

| Version | Date | Change |
|---|---|---|
| 0.1 | {{DATE}} | First draft. |
