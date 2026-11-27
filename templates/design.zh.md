---
title: "{{TITLE}}"
status: draft
version: "0.1"
updated: {{DATE}}
owner: "{{OWNER}}"
summary: "要解决什么问题、打算怎么解决。"
# 落地后改 status: implemented，并列出已回写的规范/实现文档 ID：
# folded_into: [STD-1_03, Example_Module]
---

# {{TITLE}}

<!-- 生命周期：draft → review（敌意评审）→ frozen（定稿，可开工）→ implemented（已落地且已回写规范）。
     设计文档永远不是生效规范：落地后必须把结论回写到 01_Standards / 02_Specs / 03_Implementation，
     并在 folded_into 里列出这些文档；docs-lint 会检查。 -->

## 1. 背景与问题

- 现状（附取证：代码位置、数据、日志），以及为什么现在要解决。

## 2. 目标与非目标

- **目标**：可验证的结果。
- **非目标**：明确不做的事。

## 3. 方案

- 方案描述；涉及的模块、接口、数据变化。

## 4. 备选方案

| 方案 | 为什么没选 |
|---|---|
| A | |

## 5. 风险与开放问题

- 风险及缓解；需要谁裁决的问题（标注负责人）。

## 6. 评审记录

| 日期 | 评审人 | 结论 | 主要问题 |
|---|---|---|---|
| | | 通过 / 需修改 / 否决 | |

## 7. 落地与回写

- 实现位置（分支/提交）。
- 已回写的文档（同步填进 frontmatter 的 folded_into）。
