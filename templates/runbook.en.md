---
title: "{{TITLE}}"
status: draft
version: "0.1"
updated: {{DATE}}
owner: "{{OWNER}}"
summary: "When to use it, what to do, how to roll back."
---

# {{TITLE}}

<!-- A runbook is written for someone paged at 3 a.m.: every step is copy-pasteable and comes with
     a verification command and its expected output. -->

## 1. When to use

- The symptom / alert this runbook answers, and when not to use it.

## 2. Pre-checks

- [ ] Confirm access and environment (command + expected output).
- [ ] Confirm a rollback point exists (backup, image tag).

## 3. Steps

1. Step (command). **Verify**: command + expected output.

## 4. Rollback

1. Rollback step (command). **Verify**: command + expected output.

## 5. After-checks

- [ ] Service healthy, data consistent, alerts cleared.
- [ ] Add a record to 00_Worklog (time, operator, outcome).

## 6. Escalation

- Who to contact when stuck, and how.
