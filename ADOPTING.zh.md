# 采用本模板

[English](ADOPTING.md) | **中文**

## A. 新项目（约一小时）

1. **复制模板**到新仓库（GitHub 上用 "Use this template"，或直接复制文件）。
   项目已有 Makefile 时，把本 Makefile 的目标并入其中（保持目标名不变，`rules.yaml` 和 CI 引用这些名字）。
2. **配置 `governance.yaml`**：填写 `project`；选择 `languages.primary`（作者先写的语言）；
   需要时调整 `standard_series` 和篇幅预算。改编号段、状态或分层都属于修订宪章，
   同一提交更新 STD-0_00 的中英两版。
3. **指定负责人**：替换 `.github/CODEOWNERS` 和文档 frontmatter 中的 `@governance-owner`
   （`grep -rl governance-owner .`）。
4. **创建 `CLAUDE.md`**：把 `templates/CLAUDE.zh.md` 或 `templates/CLAUDE.en.md` 复制到根目录并填写。
   控制在 200 行以内，用文档 ID 引用标准。
5. **接入 CI**：保留 `.github/workflows/governance.yml`，或在项目已有 CI 中加入 `make check`。
   不要用 `needs:` 把它和其他任务串起来。
6. **开启主干分支保护**：要求 PR、要求所有 CI 任务通过、禁止绕过（STD-0_03 §4.4）。
7. **运行 `make check`**：第一个功能提交之前必须是绿的。
8. **删除模板自身的文件**：`README.md`、`README.zh.md`、`ADOPTING*.md`、`RATIONALE*.md`
   （团队需要背景材料的话，可以另存 RATIONALE）。
9. **第一批文档**：主技术栈的 TSR（`make new-doc KIND=standard SLUG=<Stack>_TSR SERIES=4 DOC_TYPE=tsr`），
   以及随服务建设逐个补上的模块契约（`make new-doc KIND=impl SLUG=<Module>`）。

## B. 第一周

- 按 STD-0_02 加入项目自己的 lint（格式化、类型检查、自研规则）：存量清零，或附带基线。
  每条登记到 `rules.yaml`。
- 在 `docs/02_Specs/Glossary.*.md` 中补充项目术语。
- 把最初的真实架构决定记录为 ADR。

## C. 已有项目（逐步迁移）

1. 把 `governance.yaml`、`rules.yaml`、`tools/`、`scripts/`、`templates/` 和 `docs/01_Standards/`
   中的标准复制进项目。
2. 避免批量改名：把 `languages.unsuffixed_primary` 设为 `true`，现有的 `<名称>.md` 即视为主语言
   文件；不属于文档的路径（资产包、想保留的目录 README）列入 `ignore`，并逐项写明理由。
3. 把现有状态映射到封闭词表，例如：

   | 现有状态 | 改为 |
   |---|---|
   | APPROVED、FINAL、AUTHORITATIVE、LIVE、LOCKED、BASELINE（规范 / 基线） | `active` |
   | FROZEN、APPROVED（尚未实现的设计） | `frozen` |
   | IMPLEMENTED（设计） | `implemented` + `folded_into` |
   | DRAFT、PROPOSED | `draft` |
   | SUPERSEDED、DEPRECATED | 移入 `90_Archive/`，填写 `superseded_by` / `former_id` |

4. **用棘轮冻结存量**，不必一次改完——docs-lint 的输出格式本身就兼容棘轮脚本：

   ```make
   docs-lint:
   	@python3 scripts/lint_baseline.py check docs-lint -- uv run --project tools python tools/docs_lint.py
   ```

   先用 `update` 运行一次同样的命令生成 `lint-baselines/docs-lint.json`，在 `rules.yaml` 中把
   这组规则登记为 `type: baseline`，然后逐步清理；清零后改回普通的 `docs-lint`。
5. 先处理编号重复（DOC_NUMBER_COLLISION）：同一标准的平行版本合并为一个文件，历史留在 git 里。
   移动和重新编号用 `make move-doc`，所有引用会一并改写。
