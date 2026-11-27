---
title: "Glossary"
status: active
version: "1.0"
updated: 2026-11-26
owner: "@governance-owner"
summary: "Repository-wide term definitions and their Chinese / English forms."
---

# Glossary

Each term has exactly one spelling and one translation across the repository. Add new terms to both
language versions at once.

## Governance terms

| 中文 | English | Definition |
|---|---|---|
| 事实源（SoT） | Source of Truth (SoT) | The one valid document or data for a topic; everything else cites it instead of copying. |
| 真相层级 | Truth hierarchy | The authority order of documentation layers; the higher layer wins on conflict. |
| 宪章 | Charter | STD-0_00, the top standard on how documents are organised. |
| 技术栈参考（TSR） | Tech Stack Reference (TSR) | The adopt / not-adopt list for an upstream stack. |
| 架构决策记录（ADR） | Architecture Decision Record (ADR) | One architecture decision with its context, alternatives and consequences. |
| 登记册 | Registry | A list whose every entry is reviewed. |
| 纸面规则 | Paper rule | A rule written down with no enforcement. |
| 执行机制 | Enforcement | What catches a violation before merge: lint, baseline ratchet, CI job, review checklist item. |
| 基线棘轮 | Baseline ratchet | A gate that freezes backlog counts, blocks only new violations, and lets counts only fall. |
| 存量 | Backlog | Violations already in the code when a rule lands. |
| 门禁 | Gate | A check that must pass before merge. |
| 削弱门禁 | Weakening a gate | Making a failing change pass without fixing the problem. |
| 回写 | Write-back | Writing a landed design's conclusions into the specs and implementation docs. |
| 取证 | Evidence | Verifying a status claim when writing it, and recording the source. |
| 判例 | Precedent | One concrete mistake or correction, with its cause and the practice going forward. |
| 交接记录 | Handoff | Current state and next steps, written for whoever picks the work up. |

## Project terms

| 中文 | English | Definition |
|---|---|---|
| <术语> | <Term> | <definition> |
