<!-- 中英任选其一填写。Fill in either language. -->

## 改了什么 / What changed

## 为什么 / Why

## 验证 / Verification

<!-- 命令与输出，让评审能复核。Commands and output, so reviewers can re-check. -->

## 评审清单 / Review checklist

<!-- 每项的规则见 docs/RULES.*.md。Each item maps to a rule in docs/RULES.*.md. -->

- [ ] [R-DOC-SYNC] 行为或数据实体变化已同步到对应规范/实现文档（同一 PR）。Behaviour or data-entity changes are reflected in the matching spec / implementation doc in this PR.
- [ ] [R-GATES] 没有削弱任何门禁：未删检查、未加 `continue-on-error`、测试任务未加对 lint 的 `needs:`、未调高基线上限。No gate is weakened: no check removed, no `continue-on-error`, no `needs:` from tests to lint, no baseline ceiling raised.
- [ ] [R-LINT-BASELINE] 新增 lint 规则时，存量已清零或附带了基线文件。A new lint rule lands with zero backlog or a committed baseline.
- [ ] [R-EVIDENCE] 文档、交接记录中的现状断言都附了取证位置。Status claims in docs and handoffs cite where they were verified.
