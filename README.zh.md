# project-governance-template

[English](README.md) | **中文**

文档与规则治理的起步模板：文档放在哪、处于什么状态、谁说了算，以及让机器执行这一切的工具。
从设计上就是中英双语。

它提炼自一个多服务生产项目的治理方式，并把在该项目中发现的失效模式在模板里修掉了
（[RATIONALE.zh.md](RATIONALE.zh.md) 逐条说明每个设计取舍对应哪种失效）。

## 仓库内容

```
governance.yaml        分层、封闭状态词表、编号段、篇幅预算、语言
rules.yaml             规则登记表：每条规则写明执行机制（不允许纸面规则）
docs/
  01_Standards/        宪章（0_00）及配套标准（0_01–0_04），ADR/
  02_Specs/            领域基线（自带双语术语表）
  03_Implementation/   模块契约（300 行必读摘要 + 可选附录）
  04_Operations/       Runbook
  05_Design/           设计：draft → review → frozen → implemented（回写规范）
  00_Worklog/          过程记录与交接
  90_Archive/          被取代 / 废止 / 未采纳的文档
  INDEX.*.md RULES.*.md  工具生成，禁止手改
templates/             10 类文档模板 × 2 种语言，外加 CLAUDE.md 骨架
tools/                 docs_lint、docs_index、rules_check、new_doc、move_doc（含测试）
scripts/lint_baseline.py  基线棘轮：带存量引入 lint 时使用
.github/               CI 工作流、PR 评审清单、CODEOWNERS
```

## 标准

| ID | 文档 | 一句话 |
|---|---|---|
| STD-0_00 | [文档治理宪章](docs/01_Standards/0_00_Documentation_Governance_Charter.zh.md) | 分层、真相层级、封闭状态、编号、双语配对、篇幅预算 |
| STD-0_01 | [规则执行政策](docs/01_Standards/0_01_Rule_Enforcement_Policy.zh.md) | 每条规则登记 lint / 基线 / CI / 评审 执行方式，或带期限的计划 |
| STD-0_02 | [Lint 引入与基线规程](docs/01_Standards/0_02_Lint_Adoption_and_Baseline_Procedure.zh.md) | 新 lint 存量清零，或用棘轮只拦新增 |
| STD-0_03 | [CI 与合入门禁政策](docs/01_Standards/0_03_CI_and_Merge_Gate_Policy.zh.md) | 主干保持绿色；门禁不得削弱；不用 `needs:` 串联掩盖结果 |
| STD-0_04 | [Agent 协作约定](docs/01_Standards/0_04_Agent_Collaboration_Conventions.zh.md) | CLAUDE.md 作索引、取证纪律、交接、记忆 |

## 命令

需要 [uv](https://docs.astral.sh/uv/) 和 make。

```bash
make check                                   # CI 运行的全部检查
make docs-index                              # 改文档后重新生成 INDEX / RULES
make new-doc KIND=standard SLUG=Api_Versioning SERIES=2
make new-doc KIND=adr SLUG=Use_Postgres
make new-doc KIND=design SLUG=Search_Rewrite [BOTH=1]
make move-doc FROM=docs/01_Standards/0_06_Foo.md TO=docs/90_Archive/0_06_Foo.md   # 同时改写引用
```

## 如何采用

按 [ADOPTING.zh.md](ADOPTING.zh.md) 操作：新项目约一小时；已有项目可以用基线棘轮
冻结 docs-lint 的存量，逐步迁移。
