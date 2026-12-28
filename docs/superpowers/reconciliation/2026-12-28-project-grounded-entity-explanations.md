# Spec Reconciliation: 技术实体「本项目问题绑定」与快照防裸报门禁（v2.16.0）

- **日期**：2026-12-28
- **关联 Spec**：`docs/superpowers/specs/2026-12-28-project-grounded-entity-explanations-design.md`
- **关联 Plan**：`docs/superpowers/plans/2026-12-28-project-grounded-entity-explanations.md`
- **惯用法审查凭证**：`docs/superpowers/evidence/2026-12-28-project-grounded-entity-explanations-idiom-review.md`

## 四象限对账摘要

1. **已实现且与 Spec 一致**：
   - `scripts/symbol_provenance.py` 新增 `verify_entity_project_grounding()` 与 `verify_snapshot_entity_mentions()`；
   - `verify_lesson.py` 与 `verify_feature.py` 均接入 `missing_entity_project_grounding` 与 `bare_entity_mentions` 并纳入失败判定；
   - `templates/lesson-guide.md`、`templates/feature-guide.md`、`SKILL.md`、`references/source-grounding-and-commits.md`、`references/feature-track.md`、`references/manifest-and-incremental.md`、`CHANGELOG.md`（`[v2.16.0]`）、根 `README.md` 与 `tests/test_skill_structure.py` 全部同步升级至 `"2.16.0"`。
2. **代码有但 Spec 未列**：无。
3. **Spec 有但未实现 / 冲突**：无（`references/teaching-style.md` 无需额外改动，其已引用模板第 3 节规范，结构测试全绿）。
4. **文档版本交叉复核**：所有规范、结构测试与 `CHANGELOG.md` 版本水位统一对齐 `"2.16.0"`，零残留冲突。
