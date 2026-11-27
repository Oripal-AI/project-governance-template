---
title: "Lint 引入与基线规程"
status: active
version: "1.0"
updated: 2026-11-26
owner: "@governance-owner"
doc_type: convention
summary: "新 lint 规则如何上线：存量清零，或用基线棘轮冻结存量、只拦新增。"
---

# Lint 引入与基线规程

## 1. 目的与范围

规则常常在代码写了一段时间之后才被发现需要。此时新 lint 一上线就报出几百处存量违规，
只有两种坏结局：要么 CI 从此常红（常红的 CI 等于没有门禁，新违规照样进来），要么 lint
不进 CI（等于纸面规则）。本规程给出第三条路：**基线棘轮**。

适用范围：本仓库新增或修改的任何静态检查（自研 lint、ruff/eslint 规则集扩展、类型检查器等）。

## 2. 术语

| 术语 | 定义 |
|---|---|
| 存量 | lint 上线时代码中已有的违规。 |
| 基线 | `lint-baselines/<名称>.json`，按"文件 × 规则"记录存量违规的计数上限。 |
| 棘轮 | 门禁只在某个"文件 × 规则"的计数超过基线时失败；计数只许下降。 |
| 收紧 | 修复违规后重新生成基线，让上限跟着下降。 |

## 3. 规则

### R1. 新 lint 上线时存量清零，或附带基线

- **规则**：新 lint 规则合入时，要么全仓零违规，要么同一 PR 提交基线文件并用
  `scripts/lint_baseline.py check` 包装该 lint 的 make 目标。不允许"先合进来，存量以后再说"。
- **理由**：带着存量上线又不设基线，CI 当天就红，团队很快学会忽略红灯。
- **执行**：评审项 `R-LINT-BASELINE`；基线文件存在性由 `RULE_ENFORCEMENT` 检查。

### R2. 基线只降不升

- **规则**：禁止通过重新生成基线来吸收新违规。只有在修复了违规之后，才运行
  `make lint-baselines-update` 收紧基线。
- **理由**：基线一旦可以上调，棘轮就退化成了"永远通过"。
- **执行**：评审项 `R-GATES`（基线文件受 CODEOWNERS 保护，上调会出现在 diff 中）。

### R3. 基线按计数，不按行号

- **规则**：基线记录每个文件中每条规则的违规**数量**，不记录行号。
- **理由**：按行号记录时，任何无关改动挪动了行，基线都会失效，迫使开发者频繁重生成基线，
  而频繁重生成正是吸收新违规的掩护。

### R4. lint 崩溃不等于干净

- **规则**：lint 命令非零退出但没有解析出任何违规时，按失败处理并打印原始输出。
- **理由**：编译失败、依赖缺失时 lint 什么也不报；如果把"没报违规"当成"干净"，门禁会在
  最需要它的时候静默失效。`lint_baseline.py` 内置此判断。

### R5. lint 的单元测试不断言仓库现状

- **规则**：lint 自身的单元测试用构造的输入验证检测逻辑；"当前主干没有违规"由 lint 目标
  本身在 CI 中检查，不写进单元测试。计数类断言（例如"注册表有 N 项"）应从事实源推导，
  或改为断言下限。
- **理由**：断言仓库现状的单元测试会在任何人新增合法条目时变红，红的原因和 lint 逻辑无关，
  只会让人习惯性忽略测试失败。

## 4. 接入步骤

以一个输出 `<路径>:<行>: <规则ID>: <说明>` 的 lint 为例，Makefile 中写：

```make
lint-foo:
	@python3 scripts/lint_baseline.py check foo --cwd . -- <lint 命令>

lint-baselines-update:
	@python3 scripts/lint_baseline.py update foo --cwd . -- <lint 命令>
```

1. 运行 `make lint-baselines-update` 生成 `lint-baselines/foo.json`，与 Makefile 改动一起提交。
2. 在 `rules.yaml` 登记：`enforcement: {type: baseline, target: lint-foo, baseline: foo}`，
   `status: ratchet`。
3. 确认 `lint-foo` 能从 CI 调用到（`make docs-check` 会检查）。
4. 输出格式不同的 lint，用 `--pattern` 传入含 `path` 与 `rule` 命名组的正则。
5. 存量清零后，把规则改为 `type: lint`、`status: enforced`，去掉包装，删除基线文件。

## 5. 例外与逃生口

- 个别违规确属误报时，优先修 lint；无法修时使用该 lint 的行内豁免（带理由），不要上调基线。

## 6. 与其他文档的关系

- **上位**：[0_01 规则执行政策](0_01_Rule_Enforcement_Policy.zh.md)。
- **配套**：[0_03 CI 与合入门禁政策](0_03_CI_and_Merge_Gate_Policy.zh.md)。

## 7. 变更记录

| 版本 | 日期 | 变更 |
|---|---|---|
| 1.0 | 2026-11-26 | 首版。 |
