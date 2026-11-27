# Governance tooling entry points. CI runs `make check`.
# 治理工具入口。CI 运行 `make check`。

PY := uv run --project tools python

.PHONY: check docs-lint docs-index docs-check new-doc test-tools lint-tools lint-baselines-update

## Everything CI runs. / CI 运行的全部检查。
check: docs-check test-tools lint-tools

## Charter rules (frontmatter, naming, status, numbering, bilingual pairs, size, lifecycle, links).
docs-lint:
	@$(PY) tools/docs_lint.py

## Regenerate docs/INDEX.*.md and docs/RULES.*.md. Commit the result.
## 重新生成索引与规则执行矩阵，并提交。
docs-index:
	@$(PY) tools/docs_index.py
	@$(PY) tools/rules_check.py

## docs-lint + generated files fresh + every rule enforced or planned.
docs-check: docs-lint
	@$(PY) tools/docs_index.py --check
	@$(PY) tools/rules_check.py --check

## Scaffold a document: make new-doc KIND=standard SLUG=Api_Versioning SERIES=2 [DOC_TYPE=spec]
##   KIND ∈ standard adr spec impl impl-appendix runbook design worklog handoff; BOTH=1 adds the
##   secondary language for optional-bilingual layers.
new-doc:
	@test -n "$(KIND)" -a -n "$(SLUG)" || { echo "usage: make new-doc KIND=<kind> SLUG=<Slug> [SERIES=n] [DOC_TYPE=t] [OWNER=@x] [BOTH=1]"; exit 2; }
	@$(PY) tools/new_doc.py $(KIND) $(SLUG) $(if $(SERIES),--series $(SERIES)) $(if $(DOC_TYPE),--doc-type $(DOC_TYPE)) $(if $(OWNER),--owner $(OWNER)) $(if $(BOTH),--both)

test-tools:
	@cd tools && uv run pytest -q

lint-tools:
	@cd tools && uv run ruff check . ../scripts

## Ratchet baselines for legacy lint debt (see STD-0_02). Add one line per ratcheted lint:
##   @python3 scripts/lint_baseline.py update <name> --cwd <dir> -- <lint command>
## and wrap the lint's own target with `lint_baseline.py check` using the same arguments.
lint-baselines-update:
	@echo "no ratcheted lints configured yet (see docs/01_Standards/0_02_*)"
