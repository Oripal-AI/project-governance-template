# Adopting the template

**English** | [中文](ADOPTING.zh.md)

## A. New project (about an hour)

1. **Copy the template** into the new repository (GitHub "Use this template", or copy the files).
   If the project already has a Makefile, move the targets from this Makefile into it (keep the
   names — `rules.yaml` and CI refer to them).
2. **Configure `governance.yaml`**: set `project`; choose `languages.primary` (the language authors
   write first); adjust `standard_series` and size budgets if needed. Any change to series, statuses
   or layers is a charter amendment — update both language versions of STD-0_00 in the same commit.
3. **Name the owners**: replace `@governance-owner` in `.github/CODEOWNERS` and in document
   frontmatter (`grep -rl governance-owner .`).
4. **Create `CLAUDE.md`**: copy `templates/CLAUDE.zh.md` or `templates/CLAUDE.en.md` to the root
   and fill it in. Keep it under 200 lines; cite standards by id.
5. **Wire CI**: keep `.github/workflows/governance.yml`, or add `make check` to the project's
   existing CI. Do not chain it to other jobs with `needs:`.
6. **Turn on branch protection** for main: require a PR, require every CI job to pass, no bypass
   (STD-0_03 §4.4).
7. **Run `make check`** — it must be green before the first feature commit.
8. **Remove the template's own files**: `README.md`, `README.zh.md`, `ADOPTING*.md`, `RATIONALE*.md`
   (keep RATIONALE somewhere if the team wants the background).
9. **First documents**: a TSR for the main stack (`make new-doc KIND=standard SLUG=<Stack>_TSR
   SERIES=4 DOC_TYPE=tsr`), and one module contract per service as it gets built
   (`make new-doc KIND=impl SLUG=<Module>`).

## B. First week

- Add the project's own lints (formatters, type checkers, in-house rules) following STD-0_02: zero
  backlog, or a baseline. Register each in `rules.yaml`.
- Fill in the project terms in `docs/02_Specs/Glossary.*.md`.
- Record the first real architecture decisions as ADRs.

## C. Existing project (gradual migration)

1. Copy `governance.yaml`, `rules.yaml`, `tools/`, `scripts/`, `templates/` and the standards in
   `docs/01_Standards/` into the project.
2. Avoid mass renames: set `languages.unsuffixed_primary: true` so existing `<name>.md` files count
   as the primary language, and list non-document paths (asset bundles, directory READMEs you want
   to keep) under `ignore`, each with a reason.
3. Map existing statuses onto the closed vocabulary, for example:

   | Existing | Becomes |
   |---|---|
   | APPROVED, FINAL, AUTHORITATIVE, LIVE, LOCKED, BASELINE (standards / specs) | `active` |
   | FROZEN, APPROVED (designs not yet built) | `frozen` |
   | IMPLEMENTED (designs) | `implemented` + `folded_into` |
   | DRAFT, PROPOSED | `draft` |
   | SUPERSEDED, DEPRECATED | move to `90_Archive/`, set `superseded_by` / `former_id` |

4. **Ratchet the backlog** instead of fixing everything at once — docs-lint output already uses the
   ratchet's format:

   ```make
   docs-lint:
   	@python3 scripts/lint_baseline.py check docs-lint -- uv run --project tools python tools/docs_lint.py
   ```

   Run the same command with `update` once to write `lint-baselines/docs-lint.json`, register the
   rule group as `type: baseline`, and burn the backlog down; switch back to plain `docs-lint` at
   zero.
5. Deduplicate numbers first (DOC_NUMBER_COLLISION): parallel versions of one standard collapse into
   one file, history stays in git. Move and renumber with `make move-doc` so every reference follows.
