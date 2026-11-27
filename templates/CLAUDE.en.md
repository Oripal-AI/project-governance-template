# <Project name> — CLAUDE.md

<!-- This file is the entry an agent loads every session: an index and a summary only. Rules live in
     the standards and are cited by document id. Limit: agent_entry.max_lines in governance.yaml
     (default 200), checked by make docs-lint. After copying it to CLAUDE.md at the repository root,
     remove every angle-bracket placeholder and this comment. -->

## Project overview

<One paragraph: what this project is, who uses it, what it is made of.>

## Common commands

```bash
make check          # everything CI runs (docs governance + rule registry + tool tests)
make docs-index     # regenerate the index and rule matrix after editing docs
make new-doc KIND=<kind> SLUG=<Slug>   # scaffold a document (auto-numbered, both languages)
<the project's own build / test / run commands>
```

## Tech stack

| Layer | Technology |
|---|---|
| <layer> | <technology and version> |

## Documents and rules

- Where documents live, their names and states: charter STD-0_00; index in `docs/INDEX.en.md`.
- Every rule is registered in `rules.yaml` with its enforcement (STD-0_01); matrix in
  `docs/RULES.en.md`.
- A new lint lands with zero backlog or a baseline (STD-0_02). CI gates are never weakened (STD-0_03).
- Agents verify status claims when writing them and cite the source (STD-0_04).

## Coding conventions (summary — details in each standard)

- <one-line convention> (STD-x_xx)
- <one-line convention> (STD-x_xx)

## Key architecture decisions

- <one-line decision> (ADR-xxxx)

## Development principles

1. <e.g. once a design lands, write it back into the specs and mark the design implemented.>
2. <e.g. behaviour or data-entity changes update the implementation doc in the same PR.>
