# Spec Reconciliation: 代码快照块前置「功能简介 + 存在必要性」讲解规范与门禁（v2.15.0）

- **日期**：2026-12-23
- **关联 Spec**：`docs/superpowers/specs/2026-12-23-snapshot-code-intro-and-rationale-design.md`
- **关联 Plan**：`docs/superpowers/plans/2026-12-23-snapshot-code-intro-and-rationale.md`
- **惯用法审查凭证**：`docs/superpowers/evidence/2026-12-23-snapshot-code-intro-and-rationale-idiom-review.md`

## 四象限对账摘要

1. **已实现且与 Spec 一致**：
   - `skills/project-technical-mentor/scripts/symbol_provenance.py` 新增 `verify_snapshot_block_intros()`，校验每个非略读、非续段、非纯 `import` 代码围栏上方均具备显式 `功能简介` 与 `存在必要性` 标注，且不误豁免缩进的类方法。
   - `verify_lesson.py` 与 `verify_feature.py` 均接入 `missing_block_intros` 并纳入失败判定。
   - `SKILL.md`、`references/source-grounding-and-commits.md`、`references/feature-track.md`、`references/manifest-and-incremental.md`、`CHANGELOG.md`（`[v2.15.0]`）、根 `README.md` 与 `tests/test_skill_structure.py` 全部同步更新至 `"2.15.0"`。
2. **代码有但 Spec 未列（良性增强）**：
   - 正则收紧为显式结构化标签匹配（`\*\*功能简介\*\*|功能简介\s*[：:]`），并在续段判定中显式排除以 `def`/`async def`/`class`/`@`/`function` 开头的缩进类方法，消除假阴性。
3. **Spec 有但未实现 / 冲突**：无。
4. **文档版本交叉复核**：所有规范、模板测试与 `CHANGELOG.md` 版本水位统一对齐 `"2.15.0"`，零残留旧版本冲突。
