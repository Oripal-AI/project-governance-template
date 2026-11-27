---
title: "{{TITLE}}"
status: draft
version: "0.1"
updated: {{DATE}}
owner: "{{OWNER}}"
summary: "Must-read contract summary for the module."
---

# {{TITLE}} module contract

<!-- 03_Implementation describes only behaviour that is implemented and running. Test: delete this
     paragraph — does the code still run? This is the contract summary every developer (and agent)
     reads before touching the module; budget 300 lines. Full interface lists, schemas and config
     go to the appendix: make new-doc KIND=impl-appendix SLUG=<Module>. -->

## 1. Responsibility and boundary

- **Owns**: the entities / capabilities this module is the sole owner of.
- **Does not own**: things often assumed to live here that belong elsewhere (point to the owner).

## 2. External contract

| Interface | Kind | Callers | Note |
|---|---|---|---|
| `Example` | RPC / HTTP / event | who calls it | One line. |

## 3. Data ownership

- Tables / stores this module owns exclusively; other modules reach them only through the
  interfaces above.

## 4. Dependencies

- What this module calls; how it degrades when a dependency is down (state fail-open or
  fail-closed explicitly).

## 5. Invariants and prohibitions

- Constraints no change may break (each ideally backed by a test or a lint).

## 6. Operations notes

- Key metrics, alerts, common failures and their runbooks.

## 7. Appendix

- Reference appendix (if any): `{{ID}}_Appendix`.
