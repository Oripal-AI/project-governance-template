---
title: "{{TITLE}}"
status: draft
version: "0.1"
updated: {{DATE}}
owner: "{{OWNER}}"
summary: "一句话写清楚做了什么决定。"
---

# {{ID}}: {{TITLE}}

<!-- 状态：draft = 提议中，review = 评审中，active = 已接受。
     被新 ADR 取代时：改 status 为 superseded、填 superseded_by、移入 docs/90_Archive，
     并在 frontmatter 加 former_id: {{ID}}。ADR 编号永不复用。 -->

## 背景

- 需要做决定的问题是什么；不做决定会怎样。
- 相关事实与约束（附出处）。

## 决定

- 我们决定……（一句话）。
- 决定的边界：适用于什么，不适用于什么。

## 备选方案

| 方案 | 优点 | 缺点 | 为什么没选 |
|---|---|---|---|
| A | | | |

## 后果

- **正面**：
- **负面 / 代价**：
- **需要跟进的事**：

## 执行

- 本决定落到哪些规范（文档 ID），以及 `rules.yaml` 中哪些规则执行它。
