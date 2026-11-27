---
title: "Agent Collaboration Conventions"
status: active
version: "1.0"
updated: 2026-11-26
owner: "@governance-owner"
doc_type: convention
summary: "Entry file, evidence discipline, handoff and memory conventions for AI agents as contributors."
---

# Agent Collaboration Conventions

## 1. Purpose and scope

AI coding agents (such as Claude Code) are regular contributors to this project. Every agent
session starts from zero; its understanding of the project comes entirely from the entry file, the
documents and its memory. When those go stale or wrong, the agent works confidently from a false
premise. These conventions set what agents read, what they write, and how what they write stays
trustworthy.

Scope: the root `CLAUDE.md` (or another agent's equivalent entry file), documents and handoffs
produced by agents, and agents' persistent memory.

## 2. Terms

| Term | Definition |
|---|---|
| Entry file | The file an agent loads automatically every session; here, `CLAUDE.md`. |
| Memory | Facts and lessons an agent keeps across sessions, stored outside the repository (e.g. `~/.claude/projects/<project>/memory/`). |
| Precedent | One concrete mistake or correction, with its cause and the practice going forward, written as a reusable lesson. |
| Evidence | Checking code, data or command output at the moment a status claim is written, and recording the source. |

## 3. Rules

### R1. The entry file is an index, not a copy of the standards

- **Rule**: `CLAUDE.md` stays within `agent_entry.max_lines` in `governance.yaml` (default 200)
  and holds only the project overview, common commands, a summary of hard constraints and the
  document ids of the standards. The rules themselves live in the standards; `CLAUDE.md` cites them
  by id, and every cited id must exist.
- **Why**: rules copied into the entry file evolve separately from the standards and end up as two
  contradicting versions; a long entry file gets skimmed by agents and humans alike.
- **Enforcement**: `DOC_AGENT_ENTRY` (`make docs-lint`).

### R2. Status claims are verified when written

- **Rule**: any claim about the current state of the system written into a document, handoff or
  memory ("X is live", "Y is not implemented", "Z is on by default") is verified at the moment of
  writing, with its source recorded (file path and line, command and output, commit). If you
  cannot cite a source, do not write the claim. Negative claims ("X is not implemented") require
  reading the implementation, not just comments or docstrings.
- **Why**: an unverified claim, once written down, is cited as fact by later sessions, layer upon
  layer; negative claims are especially dangerous because comments lag behind code.
- **Enforcement**: review item `R-EVIDENCE`.

### R3. Handoffs carry only what the code cannot tell

- **Rule**: before a session ends, leave a handoff (template `templates/handoff.*.md`): current
  state (with how it was verified), work in flight, pending decisions, next steps, where the
  evidence is. Do not restate code structure or git history.
- **Why**: the next session can read the code itself; what it cannot read is why work stopped
  here and who is waiting on which decision.
- **Enforcement**: review item `R-EVIDENCE`.

## 4. Implementation guidance

### 4.1 Entry file structure

Copy `templates/CLAUDE.en.md` (or the Chinese `templates/CLAUDE.zh.md`) to `CLAUDE.md` at the
repository root. Recommended structure: project overview → common commands → tech stack → coding
convention summary (each with a standard id) → key architecture decisions (with ADR ids) → index of
core standards → development principles.

### 4.2 Memory conventions

Memory lives outside the repository and CI cannot check it, so these are conventions:

- **One memory, one fact**, with a short description so relevance can be judged at recall time;
  an index file points at each memory, one line each.
- **Types**: `user` (who the collaborator is, preferences), `feedback` (corrections or confirmed
  practices from the collaborator), `project` (ongoing work and constraints — always convert
  relative dates to absolute ones), `reference` (pointers to external resources).
- **Feedback and project memories say why and how to apply**, so edge cases can be judged instead
  of followed mechanically.
- **Precedents**: a mistake becomes a precedent recording the symptom, root cause and practice
  going forward; when the same kind of mistake recurs, extend the existing precedent instead of
  opening a new one.
- **Do not memorise what the repository already holds** (code structure, git history, standard
  contents) — only what the code cannot show.
- **Verify before use**: a memory reflects the time it was written; when it names a file, function
  or flag, confirm it still exists before relying on it.

### 4.3 Documents written by agents

- Documents written by agents follow the charter like any other: frontmatter, naming, bilingual
  pairs and size budgets all apply; run `make docs-check` before committing.
- Standards and specs (01, 02) drafted by an agent stay `draft` until the owner confirms them as
  `active`.

### 4.4 Concurrent sessions

- When several agent sessions run in parallel, each works in its own git worktree and branch, and
  never switches branches, merges or stashes in a shared dirty working tree. Merges happen in a
  separate temporary worktree.

## 5. Relationship to other documents

- **Above**: [Documentation Governance Charter](0_00_Documentation_Governance_Charter.en.md),
  [0_01 Rule Enforcement Policy](0_01_Rule_Enforcement_Policy.en.md).

## 6. Change log

| Version | Date | Change |
|---|---|---|
| 1.0 | 2026-11-26 | First version. |
