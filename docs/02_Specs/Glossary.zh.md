---
title: "术语表"
status: active
version: "1.0"
updated: 2026-11-26
owner: "@governance-owner"
summary: "全仓统一的术语定义与中英译法。"
---

# 术语表

每个术语在全仓只用一种写法和一种译法。新增术语时同时更新中英两版。

## 治理术语

| 中文 | English | 定义 |
|---|---|---|
| 事实源（SoT） | Source of Truth (SoT) | 某个主题唯一有效的文档或数据；其他地方只引用，不复制。 |
| 真相层级 | Truth hierarchy | 文档分层的权威顺序，冲突时上层胜出。 |
| 宪章 | Charter | STD-0_00，规定文档组织方式的最高规范。 |
| 技术栈参考（TSR） | Tech Stack Reference (TSR) | 对上游技术的采用 / 不采用清单。 |
| 架构决策记录（ADR） | Architecture Decision Record (ADR) | 记录一个架构决定及其背景、备选方案与后果。 |
| 登记册 | Registry | 每一条都需要审核的清单。 |
| 纸面规则 | Paper rule | 写在文档里但没有执行机制的规则。 |
| 执行机制 | Enforcement | 在合入前发现违规的手段：lint、基线棘轮、CI 任务、评审清单项。 |
| 基线棘轮 | Baseline ratchet | 冻结存量违规计数、只拦新增、计数只降不升的门禁方式。 |
| 存量 | Backlog | 规则上线时代码中已有的违规。 |
| 门禁 | Gate | 合入前必须通过的检查。 |
| 削弱门禁 | Weakening a gate | 让会失败的改动通过，而问题没有被修复。 |
| 回写 | Write-back | 设计落地后把结论写进规范与实现文档。 |
| 取证 | Evidence | 写下现状断言时当场核实并记录出处。 |
| 判例 | Precedent | 一次具体错误或纠正，连同原因与以后的做法。 |
| 交接记录 | Handoff | 写给下一个接手者的当前状态与下一步。 |

## 项目术语

| 中文 | English | 定义 |
|---|---|---|
| <术语> | <Term> | <定义> |
